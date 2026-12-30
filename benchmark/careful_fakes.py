"""
How careful does a fake have to be to get through?

    python benchmark/careful_fakes.py real_table.csv [more.csv ...]

Takes real tables and copies each one four ways, from lazy to careful. Every copy keeps the real values, so
no single number ever looks odd. Only the ties between columns change.

1. one column at a time    every column is shuffled on its own
2. one group at a time     shuffled inside each diagnosis, so sick people still get sick people's numbers
3. pair by pair            a Gaussian copula: every pair of columns keeps the strength of its link
4. learned from the table  decision trees learn each column from the ones before it, then invent new people

3 and 4 are how real software makes synthetic patients.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ghost_patients import inspect, verdict

ACCUSES = {"Looks generated", "Doesn't add up medically", "Some columns look generated", "Look closer", "Padded with invented rows"}


def lazy(t, rng):
    return t.apply(lambda c: c.sample(frac=1, random_state=int(rng.integers(1e9))).to_numpy())


def grouped(t, rng):
    small = [c for c in t if t[c].nunique() == 2]
    g = small[-1] if small else t.columns[-1]
    out = t.copy()
    for _, rows in t.groupby(g, dropna=False).groups.items():
        for c in t:
            if c != g:
                out.loc[rows, c] = rng.permutation(t.loc[rows, c].to_numpy())
    return out


def copula(t, rng):
    codes = t.apply(lambda c: c if pd.api.types.is_numeric_dtype(c) else c.astype("category").cat.codes)
    u = codes.apply(lambda c: stats.norm.ppf((c.rank(method="first") - .5) / len(c)))
    z = rng.multivariate_normal(np.zeros(t.shape[1]), np.corrcoef(u.to_numpy().T), len(t), method="eigh")
    out = {}
    for j, c in enumerate(t):
        order = codes[c].argsort(kind="stable").to_numpy()
        out[c] = t[c].to_numpy()[order][np.argsort(np.argsort(z[:, j]))]
    return pd.DataFrame(out)


def trees(t, rng):
    codes = t.apply(lambda c: c.fillna(c.median()) if pd.api.types.is_numeric_dtype(c) else c.astype("category").cat.codes)
    made, out = pd.DataFrame(index=range(len(t))), {}
    for j, c in enumerate(t):
        if j == 0:
            pick = rng.integers(0, len(t), len(t))
        else:
            real = codes.iloc[:, :j]
            model = (DecisionTreeClassifier if t[c].nunique() <= 10 else DecisionTreeRegressor)(min_samples_leaf=5, random_state=0).fit(real, codes[c])
            leaf, new = model.apply(real), model.apply(made)
            homes = {k: np.flatnonzero(leaf == k) for k in np.unique(leaf)}
            pick = np.array([rng.choice(homes[k]) for k in new])
        made[c], out[c] = codes[c].to_numpy()[pick], t[c].to_numpy()[pick]
    return pd.DataFrame(out)


if __name__ == "__main__":
    ways = {"the real table": lambda t, r: t, "1 one column at a time": lazy, "2 one group at a time": grouped, "3 pair by pair": copula, "4 learned from the table": trees}
    caught = dict.fromkeys(ways, 0)
    for path in sys.argv[1:]:
        t = pd.read_csv(path, sep=None, engine="python")
        t = t[[c for c in t if t[c].nunique() > 1 and t[c].isna().mean() < .3][:24]]
        t = t.dropna().sample(min(3000, len(t.dropna())), random_state=1).reset_index(drop=True)
        print(f"\n{Path(path).name}: {len(t):,} people, {t.shape[1]} columns")
        for name, make in ways.items():
            v = verdict(inspect(make(t, np.random.default_rng(4))), len(t))
            caught[name] += v in ACCUSES
            print(f"   {name:28} {v}")
    print("\nAccused, out of", len(sys.argv) - 1)
    for name, k in caught.items():
        print(f"   {name:28} {k}")

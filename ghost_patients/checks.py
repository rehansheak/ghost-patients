"""Signs that a table of people was generated, not measured.

Every check reads one table on its own. None needs a codebook or a trusted copy
to compare with. Each returns a share between 0 and 1 and a sentence that says
what was seen, so a reader can go and look at the columns named.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy import stats

MAX_ROWS = 2000      # tests see at most this many rows, so a huge file is not judged more harshly
MAX_COLUMNS = 25
SURPRISE = -9        # a blended row must be this unlikely by luck (one in a billion)
MIN_ROWS = 300       # below this the tests cannot tell chance from pattern
DEEP_ROWS = 10_000   # looking inside groups splits the table up, so that check reads more rows
DEEP_MIN = 500       # and needs more rows to start with
IN_GROUP = 100       # smallest group worth looking inside


@dataclass
class Finding:
    check: str
    share: float                       # how much of the table shows the sign
    counted: int                       # how many columns or pairs were looked at
    flagged: bool
    text: str
    columns: list[str] = field(default_factory=list)


def prepare(table: pd.DataFrame, seed: int = 0, rows: int = MAX_ROWS) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split a table into measured columns and category columns; drop IDs, dates, names and constants."""
    if len(table) > rows:
        table = table.sample(rows, random_state=seed)
    measured, groups = {}, {}
    for name in table.columns:
        col = table[name].replace([np.inf, -np.inf], np.nan)
        filled = col.dropna()
        distinct = filled.nunique()
        if len(filled) < 0.5 * len(table) or distinct < 2:
            continue
        number = pd.to_numeric(filled, errors="coerce") if filled.dtype != bool else None
        if number is not None and number.notna().mean() > 0.99:
            if distinct <= 12:
                groups[str(name)] = col
                continue
            whole = np.allclose(number.dropna() % 1, 0)
            if whole and distinct > 0.95 * len(filled):
                continue                                             # a row number or a patient ID
            measured[str(name)] = pd.to_numeric(col, errors="coerce")
        elif distinct <= 12:
            groups[str(name)] = col
    keep = list(measured)[:MAX_COLUMNS], list(groups)[:MAX_COLUMNS]
    return pd.DataFrame({k: measured[k] for k in keep[0]}), pd.DataFrame({k: groups[k] for k in keep[1]})


def _codes(col: pd.Series) -> np.ndarray:
    """Five equal-count bins for a measurement, plain codes for a category. Missing is -1."""
    if col.dtype.kind == "f" and col.nunique() > 12:
        return pd.qcut(col, 5, labels=False, duplicates="drop").fillna(-1).astype(int).to_numpy()
    return pd.factorize(col)[0]


def linked_pairs(measured: pd.DataFrame, groups: pd.DataFrame) -> tuple[float, int]:
    """Share of column pairs that are related beyond chance (1% false discovery rate)."""
    codes = [_codes(measured[c].astype(float)) for c in measured] + [_codes(groups[c]) for c in groups]
    p = []
    for i in range(len(codes)):
        for j in range(i):
            ok = (codes[i] >= 0) & (codes[j] >= 0)
            if ok.sum() < 200:
                continue
            grid = np.zeros((codes[i].max() + 1, codes[j].max() + 1))
            np.add.at(grid, (codes[i][ok], codes[j][ok]), 1)
            grid = grid[grid.sum(1) >= 10][:, grid.sum(0) >= 10]
            if min(grid.shape) < 2 or not (grid.sum(0).all() and grid.sum(1).all()):
                continue
            p.append(stats.chi2_contingency(grid, correction=False)[1])
    if not p:
        return float("nan"), 0
    p = np.sort(p)
    below = np.nonzero(p <= 0.01 * np.arange(1, len(p) + 1) / len(p))[0]
    return (below[-1] + 1) / len(p) if len(below) else 0.0, len(p)


def flat_measurements(measured: pd.DataFrame, seed: int = 0) -> list[str]:
    """Measurements spread evenly from lowest to highest, as a random number generator does."""
    rng = np.random.default_rng(seed)
    flat = []
    for name in measured:
        x = measured[name].dropna().to_numpy(float)
        if len(x) < 200 or np.unique(x).size < 20:
            continue
        step = np.min(np.diff(np.unique(x)))
        if (x.max() - x.min()) / step < 5000:                        # rounded values: spread each over its own step
            x = x + rng.uniform(0, step, len(x))
        if stats.kstest(x, "uniform", args=(x.min(), x.max() - x.min())).pvalue > 0.01:
            flat.append(name)
    return flat


def even_groups(groups: pd.DataFrame) -> list[str]:
    """Categories with equal numbers of people in each."""
    even = []
    for name in groups:
        counts = groups[name].value_counts()
        if counts.sum() >= 200 and stats.chisquare(counts).pvalue > 0.01:
            even.append(name)
    return even


def _evenness(x: np.ndarray, rng) -> float | None:
    """How likely values this evenly spread are, if every value between the ends were equally likely."""
    values, counts = np.unique(x, return_counts=True)
    if len(values) < 4:
        return None
    if len(values) <= 40 and len(x) / len(values) >= 8:
        return stats.chisquare(counts).pvalue
    step = np.min(np.diff(values))
    if (values[-1] - values[0]) / step < 5000:
        x = x + rng.uniform(0, step, len(x))
    return stats.kstest(x, "uniform", args=(x.min(), x.max() - x.min())).pvalue


def _tied(a: np.ndarray, b: np.ndarray, group: np.ndarray, inside: list[int]) -> float | None:
    """Are two columns still related once you only compare people in the same group? Small means yes."""
    total, freedom = 0.0, 0
    for g in inside:
        ok = (group == g) & (a >= 0) & (b >= 0)
        if ok.sum() < IN_GROUP:
            continue
        grid = np.zeros((a.max() + 1, b.max() + 1))
        np.add.at(grid, (a[ok], b[ok]), 1)
        grid = grid[grid.sum(1) >= 10][:, grid.sum(0) >= 10]
        if min(grid.shape) < 2:
            continue
        expected = np.outer(grid.sum(1), grid.sum(0)) / grid.sum()
        if expected.min() <= 0:
            continue
        total += ((grid - expected) ** 2 / expected).sum()
        freedom += (grid.shape[0] - 1) * (grid.shape[1] - 1)
    return stats.chi2.sf(total, freedom) if freedom else None


def random_columns(table: pd.DataFrame, seed: int = 0) -> tuple[list[str], str | None]:
    """Measurements that behave like a random number generator, even inside groups.

    Somebody can give sick people higher numbers and still draw every number at random. The table as a
    whole then looks linked. So this holds one category still and asks two things of each measurement:
    is it spread evenly over its values, and is it unrelated to every other column? A real body
    measurement is almost never both. Returns the columns and the category that was held still.
    """
    if len(table) < DEEP_MIN:
        return [], None
    measured, groups = prepare(table, seed, DEEP_ROWS)
    if measured.shape[1] < 2:
        return [], None
    rng, n = np.random.default_rng(seed), len(measured)
    codes = {("m", c): _codes(measured[c].astype(float)) for c in measured} | {("g", c): _codes(groups[c]) for c in groups}
    best: tuple[list[str], str | None] = ([], None)
    for held in [None, *groups]:
        group = np.zeros(n, int) if held is None else codes["g", held]
        inside = [g for g in np.unique(group[group >= 0]) if (group == g).sum() >= IN_GROUP]
        if sum((group == g).sum() for g in inside) < .8 * n or (held is not None and len(inside) < 2):
            continue
        found = []
        for name in measured:
            x = measured[name].to_numpy(float)
            if np.unique(x[~np.isnan(x)]).size < 8:
                continue
            parts = [x[(group == g) & ~np.isnan(x)] for g in inside]
            even = [_evenness(part, rng) if len(part) >= IN_GROUP else None for part in parts]
            if None in even or min(even) * len(even) < .001:
                continue
            ties = [_tied(codes["m", name], other, group, inside) for key, other in codes.items()
                    if key not in {("m", name), ("g", held)}]
            ties = [p for p in ties if p is not None]
            if len(ties) >= 2 and min(ties) * len(ties) >= .01:
                found.append(name)
        if len(found) > len(best[0]):
            best = (found, held)
    return best


def _named(table: pd.DataFrame, pattern: str) -> pd.Series | None:
    for name in table.columns:
        if re.search(pattern, str(name), re.I):
            x = pd.to_numeric(table[name], errors="coerce")
            if x.notna().mean() > .5:
                return x
    return None


def impossible(table: pd.DataFrame) -> list[tuple[int, int, str]]:
    """Things a body cannot do: (people, people with both numbers, what is wrong)."""
    out = []
    high = _named(table, r"systolic|sys_?bp|\bsbp|^ap_hi$")
    low = _named(table, r"diastolic|dia_?bp|\bdbp|^ap_lo$")
    if high is not None and low is not None:
        both = high.notna() & low.notna()
        out.append((int((low[both] >= high[both]).sum()), int(both.sum()),
                    "have a lower blood pressure number as high as the upper one, or higher"))
    height, weight, bmi = _named(table, r"^height"), _named(table, r"^weight"), _named(table, r"^bmi$")
    if height is not None and weight is not None and bmi is not None and 1 < height.median() < 250:
        metres = height / 100 if height.median() > 3 else height
        both = metres.gt(0) & weight.notna() & bmi.notna()
        off = (weight / metres ** 2 - bmi).abs()[both] > 2
        out.append((int(off.sum()), int(both.sum()), "have a BMI that does not match their height and weight"))
    return out


# What a column measures, by its usual names, its LOINC code or its NHANES code.
MEASURES = {
    "upper blood pressure": r"systolic|sys_?bp|\bsbp|^ap_hi$|^sys$|8480-6",
    "lower blood pressure": r"diastolic|dia_?bp|\bdbp|^ap_lo$|^dia$|8462-4",
    "height": r"^height|8302-2|bmxht$", "weight": r"^weight|29463-7|bmxwt$",
    "BMI": r"^bmi$|bmxbmi|39156-5|body.?mass", "waist": r"^waist(?!.?(to|hip|height))|bmxwaist",
    "total cholesterol": r"^(total.?)?chol(es(terol)?)?(.?total)?$|totchol|lbxtc$|2093-3",
    "LDL": r"^ldl|cholesterol.?ldl|ldl.?chol|18262-6|lbdldl$", "HDL": r"^hdl|cholesterol.?hdl|hdl.?chol|2085-9|lbdhdd$",
    "triglycerides": r"^triglycer|^trig$|2571-8|lbxtr$", "blood sugar": r"glucose|blood.?sugar|2339-0|lbxglu$",
    "HbA1c": r"a1c|glycohemo|4548-4|lbxgh$", "AST": r"^s?ast$|aspartate|\bsgot|lbxsassi|1920-8", "ALT": r"^s?alt$|alanine|alamine|\bsgpt|lbxsatsi|1742-6",
    "hemoglobin": r"^ha?emoglobin(_|$| )|^hgb$|^hb$|^hemo$|\b718-7|lbxhgb", "hematocrit": r"^ha?ematocrit|^hct$|^pcv$|4544-3|lbxhct",
    "red cells": r"^rbc$|^rc$|^red.?(blood.?)?cells?|789-8|lbxrbcsi", "cell size (MCV)": r"^mcv$|mean corpuscular volume|787-2|lbxmcvsi",
    "creatinine": r"^(serum.?)?creatinine|^sc$|2160-0|lbxscr$", "urea": r"^bun|blood.?urea|^bu$|urea.?nitrogen|3094-0|lbxsbu$",
}

# Links a real body can't help having, with the weakest rank correlation that still counts. Each limit is half of
# the weakest link found in any group (sex, age, diabetes, obesity) of 10,739 adults in the US survey NHANES,
# 2015 to 2018. benchmark/links.py works them out.
LINKS = [("upper blood pressure", "lower blood pressure", .15), ("height", "weight", .17), ("weight", "BMI", .33), ("waist", "BMI", .33),
         ("waist", "weight", .38), ("total cholesterol", "LDL", .45), ("triglycerides", "HDL", -.22), ("blood sugar", "HbA1c", .16),
         ("AST", "ALT", .35), ("hemoglobin", "hematocrit", .47), ("hemoglobin", "red cells", .28), ("creatinine", "urea", .16)]


SIZES = {"height": 250, "weight": 700}     # centimeters or inches, kilograms or pounds


def recognize(table: pd.DataFrame) -> dict[str, pd.Series]:
    """The columns whose meaning is clear from their name."""
    out, taken = {}, set()
    for what, pattern in MEASURES.items():
        for name in table.columns:
            if name not in taken and re.search(pattern, str(name).strip(), re.I):
                x = pd.to_numeric(table[name], errors="coerce")
                x = x.where(x > 0)
                if what in SIZES and x.quantile(.95) > SIZES[what]:
                    continue        # surveys also have a column called weight: how many people each person stands for
                if x.notna().sum() >= MIN_ROWS and x.nunique() >= 10:
                    out[what] = x
                    taken.add(name)
                    break
    return out


def body_links(table: pd.DataFrame) -> list[tuple[str, float, int, bool]]:
    """
    (which link, its strength here, people, broken?) for every known link this table can be checked for.

    A made-up table can have plenty of links and still have the wrong ones. This asks for specific ones:
    red blood is red because of hemoglobin, so hematocrit has to follow it. A link only counts as broken
    when it is too weak even after allowing for luck.
    """
    x, out = recognize(table), []
    pairs = [(f"{a} and {b}", x[a], x[b], limit) for a, b, limit in LINKS if a in x and b in x]
    if {"total cholesterol", "LDL", "HDL", "triglycerides"} <= set(x):
        pairs.append(("LDL and the formula it comes from", x["LDL"], x["total cholesterol"] - x["HDL"] - x["triglycerides"] / 5, .5))
    if {"cell size (MCV)", "hematocrit", "red cells"} <= set(x):
        pairs.append(("MCV and the formula it comes from", x["cell size (MCV)"], x["hematocrit"] / x["red cells"], .5))
    for name, a, b, limit in pairs:
        both = a.notna() & b.notna()
        n = int(both.sum())
        if n < MIN_ROWS:
            continue
        r = float(a[both].rank().corr(b[both].rank()))
        out.append((name, r, n, abs(limit) - r * np.sign(limit) > 2.6 / np.sqrt(n)))
    return out


def repeated_rows(table: pd.DataFrame) -> tuple[float, int]:
    """Share of rows that copy an earlier row once ID columns are set aside, and how many columns were compared."""
    keep = [c for c in table.columns if table[c].nunique(dropna=False) <= 0.95 * len(table)]
    return (float(table[keep].duplicated().mean()) if keep else 0.0), len(keep)


def endless_decimals(measured: pd.DataFrame) -> list[str]:
    """Measurements stored with more digits than any clinic instrument gives."""
    long = []
    for name in measured:
        x = measured[name].dropna().to_numpy(float)
        if len(x) and np.mean(np.abs(x - np.round(x, 5)) > 1e-9) > 0.9:
            long.append(name)
    return long


def _places(x: np.ndarray) -> int:
    """Decimals that a column is stored with (13 stands for 'as many as the computer keeps')."""
    for k in range(13):
        if np.mean(np.abs(x - np.round(x, k)) <= 4 * np.spacing(np.abs(x)) + 1e-14) > 0.995:
            return k
    return 13


def _numbers(table: pd.DataFrame) -> pd.DataFrame:
    """Numeric columns, without IDs and without columns that repeat another one on a different scale."""
    out = {}
    for name in table.columns:
        if table[name].dtype == bool:
            continue
        x = pd.to_numeric(table[name], errors="coerce").replace([np.inf, -np.inf], np.nan)
        whole = np.allclose(x.dropna() % 1, 0)
        if x.notna().mean() < 0.95 or x.nunique() < 3 or (whole and x.nunique() > 0.95 * x.notna().sum()):
            continue
        out[str(name)] = x
    nums = pd.DataFrame(out).dropna()
    if nums.shape[1] < 2:
        return nums
    close = np.maximum(nums.corr().abs(), nums.rank().corr().abs()).to_numpy()
    keep: list[int] = []
    for j in range(nums.shape[1]):
        if all(close[j, k] < 0.98 for k in keep):
            keep.append(j)
    return nums.iloc[:, keep].drop_duplicates()


def blended_rows(table: pd.DataFrame, look: int = 200, pool: int = 10_000, seed: int = 0):
    """Share of rows that sit exactly on the straight line between two other rows.

    SMOTE, a common way to pad a small group, invents a row by picking two real ones and stopping
    part of the way between them. Every column then stops at the same fraction, which chance
    does not do once numbers have several decimals. Returns (share, columns used, example), where the
    example is (row, one parent, other parent, how far along), counting rows from 1 below the header.
    """
    nums = _numbers(table.sample(pool, random_state=seed) if len(table) > pool else table)
    if nums.shape[1] < 4 or len(nums) < 200:
        return float("nan"), nums.shape[1], None
    raw = nums.to_numpy(float)
    spread = raw.std(0)
    z = raw / spread
    # Only the invented row was rounded; its parents are exact. Whole-number columns are often chopped, not rounded.
    places = [_places(raw[:, j]) for j in range(raw.shape[1])]
    slack = np.array([0.5 * 10.0 ** -k for k in places]) / spread + 1e-13
    above = np.where(np.array(places) == 0, 2 * slack, slack)
    p, q = np.argsort([-nums[c].nunique() for c in nums])[:2]
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(z), min(look, len(z)), replace=False)
    where = {label: k + 1 for k, label in enumerate(table.index)}
    hits, example = 0, None
    for r in pick:
        d = z - z[r]
        idx = np.nonzero((np.abs(d[:, p]) > slack[p]) & (np.abs(d[:, q]) > slack[q]))[0]
        # Seen from the row, its two parents lie in exactly opposite directions. Match angles in two columns first.
        angle = np.arctan2(d[idx, q], d[idx, p])
        order = np.argsort(angle)
        idx, angle = idx[order], angle[order]
        tol = (above[p] + above[q]) / np.hypot(d[idx, p], d[idx, q]) + 1e-12
        first = np.nonzero(angle <= 0)[0]
        lo = np.searchsorted(angle, angle[first] + np.pi - tol[first])
        hi = np.searchsorted(angle, angle[first] + np.pi + tol[first])
        n = hi - lo
        if n.sum() == 0 or n.sum() > 200_000:                        # too coarse to tell parents from neighbours
            continue
        a = idx[np.repeat(first, n)]
        b = idx[np.concatenate([np.arange(s, e) for s, e in zip(lo, hi) if e > s])]
        da, db = d[a], d[b]
        gap = db - da
        moved = (np.abs(da) > slack) & (np.abs(db) > slack) & (np.abs(gap) > 1e-9)
        with np.errstate(divide="ignore", invalid="ignore"):
            e1, e2 = (-slack - da) / gap, (above - da) / gap
            moving = np.abs(gap) > 1e-9
            low = np.where(moving, np.minimum(e1, e2), -np.inf).max(1)
            high = np.where(moving, np.maximum(e1, e2), np.inf).min(1)
            luck = np.log10(np.where(moved, np.minimum(1, (slack + above) / np.abs(gap)), 1.0))
        fits = (low <= high) & (high > 0.02) & (low < 0.98) & (moving | (np.abs(da) <= above)).all(1)
        for k in np.nonzero(fits)[0]:
            # columns that moved by the same amount (one date stored twice) count once
            steps = np.round(gap[k] * spread, 6)
            _, once = np.unique(np.where(moved[k], steps, np.nan), return_index=True)
            once = [j for j in once if moved[k][j]]
            if len(once) < 4:
                continue
            odds = luck[k][once]
            if odds.sum() - odds.min() + 2 * np.log10(len(z)) < SURPRISE:
                hits += 1
                if example is None:
                    example = (where[nums.index[r]], where[nums.index[a[k]]], where[nums.index[b[k]]],
                               float((max(low[k], 0) + min(high[k], 1)) / 2))
                break
    return hits / len(pick), nums.shape[1], example

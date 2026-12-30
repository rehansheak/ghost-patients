"""
Where the limits in checks.LINKS come from.

    python benchmark/links.py path/to/nhanes_cardiometabolic_clean.csv

The file is from github.com/Mariiagrm/NHANES_Estudio_Estadistico_Salud (US survey NHANES, 2015-2016 and
2017-2018, adults). For every link this prints the rank correlation in everybody and in the group where
it is weakest. The limit is half of that weakest value.
"""
import sys

import pandas as pd

PAIRS = [("sbp", "dbp"), ("height", "weight"), ("weight", "bmi"), ("waist", "bmi"), ("waist", "weight"), ("total_chol", "ldl"),
         ("triglycerides", "hdl"), ("glucose_serum", "hba1c"), ("glucose_fasting", "hba1c"), ("ast", "alt"), ("hemoglobin", "hematocrit"),
         ("hemoglobin", "rbc"), ("creatinine", "bun")]

t = pd.read_csv(sys.argv[1])
groups = {"everybody": t.index >= 0, "under 40": t.age < 40, "40 to 60": t.age.between(40, 60), "over 60": t.age > 60, "over 75": t.age > 75, "BMI over 35": t.bmi > 35}
groups |= {f"sex {s}": t.sex == s for s in t.sex.dropna().unique()} | {f"diabetes {d}": t.diabetes_dx == d for d in t.diabetes_dx.dropna().unique()}
for a, b in PAIRS:
    r = {}
    for name, who in groups.items():
        d = t.loc[who, [a, b]].dropna()
        if len(d) > 150:
            r[name] = d.corr("spearman").iloc[0, 1]
    weakest = min(r, key=lambda k: abs(r[k]))
    print(f"{a:16} {b:12} everybody {r['everybody']:5.2f}   weakest {r[weakest]:5.2f} ({weakest})   limit {r[weakest] / 2:5.2f}")

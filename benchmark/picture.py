"""Draw the picture at the top of the README: python benchmark/picture.py framingham.csv alzheimers_disease_data.csv"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

real, made = pd.read_csv(sys.argv[1]), pd.read_csv(sys.argv[2])
real = real.rename(columns={"age": "Age", "sysBP": "BP"})[["Age", "BP"]].dropna().sample(1500, random_state=1)
made = made.rename(columns={"age": "Age", "SystolicBP": "BP"})[["Age", "BP"]].dropna().sample(1500, random_state=1)
rng = np.random.default_rng(0)
plt.rcParams["font.family"] = "DejaVu Sans"
fig, axes = plt.subplots(1, 2, figsize=(12, 5.6), facecolor="#f6f9f8")
for ax, t, name, note in ((axes[0], real, "Real people", "Framingham, Massachusetts"),
                          (axes[1], made, "Made up, one column at a time", "a Kaggle Alzheimer's table that says it is synthetic")):
    ax.set_facecolor("#f6f9f8")
    ax.scatter(t.Age + rng.uniform(-.45, .45, len(t)), t.BP, s=9, color="#17211f", alpha=.35, linewidths=0)
    bins = pd.cut(t.Age, 7)
    mid = t.groupby(bins, observed=True).agg(x=("Age", "mean"), y=("BP", "mean"))
    ax.plot(mid.x, mid.y, color="#a8142c", lw=4, solid_capstyle="round")
    ax.set_title(name, loc="left", fontsize=17, fontweight="bold", color="#17211f", pad=26)
    ax.text(0, 1.025, note, transform=ax.transAxes, fontsize=11.5, color="#4b5b57")
    ax.set_xlabel("Age", fontsize=12, color="#17211f")
    ax.set_ylim(80, 230)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(colors="#4b5b57")
    print(name, len(t), "correlation", round(t.Age.corr(t.BP), 2))
axes[0].set_ylabel("Upper blood pressure number", fontsize=12, color="#17211f")
fig.tight_layout(w_pad=4)
fig.savefig(Path(__file__).with_name("real_and_made_up.png"), dpi=110)

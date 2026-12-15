"""Figure: how wide the measured success rate can be, by number of trials."""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "font.size": 15})
BLUE, MUTED, GRID, TEXT = "#257de0", "#666666", "#e5e5e5", "#191919"
r = json.load(open(sys.argv[1]))["n_trials"]
ks = [k for k in r if k != "true"]
fig, ax = plt.subplots(figsize=(12, 5), dpi=150)
true = 100 * r["true"]
ax.axhline(true, color=MUTED, lw=1.5, ls="--")
ax.text(3.5, true - 1.2, f"本当の成功率 {true:.0f}%", ha="center", va="top", color=MUTED, fontsize=14)
for i, k in enumerate(ks):
    lo, hi = 100 * r[k]["lo"], 100 * r[k]["hi"]
    ax.plot([i, i], [lo, hi], color=BLUE, lw=10, solid_capstyle="round")
    ax.text(i + 0.12, hi, f"{hi:.0f}%", va="center", fontsize=14, color=TEXT)
    ax.text(i + 0.12, lo, f"{lo:.0f}%", va="center", fontsize=14, color=TEXT)
ax.set_xticks(range(len(ks))); ax.set_xticklabels([f"{k} 回" for k in ks])
ax.set_xlim(-0.5, len(ks) - 0.3); ax.set_ylim(60, 104)
ax.set_ylabel("測った成功率（95% はこの範囲）"); ax.set_xlabel("試した回数")
ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(sys.argv[2])

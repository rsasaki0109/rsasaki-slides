"""Figure: how much each "harmless" parameter change moved the error, on KITTI 05 and 07.

usage: plot.py ops_kitti05.txt ops_kitti07.txt out.png

The txt files keep APE to 3 decimals, so a change can print 1 point off the slide
(07, voxel 1.1 m: +14% here, +15% from the full-precision errors in plot_figures.py).
"""
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "font.size": 15})
BLUE, ORANGE, MUTED, GRID, TEXT = "#257de0", "#f47230", "#666666", "#e5e5e5", "#191919"


def read(p):
    return {m.group(1): float(m.group(2)) for m in re.finditer(r"^(\S+) \d+s .*?APE rmse\s+([\d.]+)", open(p).read(), re.M)}


a, b = read(sys.argv[1]), read(sys.argv[2])
names = ["voxel0.9", "voxel1.1", "corr0.45", "corr0.55", "minrange1.5", "iter50"]
labels = ["点を間引く箱\n1.0→0.9 m", "点を間引く箱\n1.0→1.1 m", "対応を探す距離\n0.5→0.45 m", "対応を探す距離\n0.5→0.55 m",
          "近い点を捨てる\n1.0→1.5 m", "反復の上限\n100→50 回"]
da = [100 * (a[n] / a["repeat0"] - 1) for n in names]
db = [100 * (b[n] / b["repeat0"] - 1) for n in names]
fig, ax = plt.subplots(figsize=(12, 5.2), dpi=150)
x = np.arange(len(names)); w = 0.36
for xs, v, col, lab in [(x - w / 2, da, BLUE, f"KITTI 05（2.2 km、元 {a['repeat0']:.2f} m）"),
                        (x + w / 2, db, ORANGE, f"KITTI 07（0.7 km、元 {b['repeat0']:.2f} m）")]:
    ax.bar(xs, v, w * 0.92, color=col, label=lab)
    for xi, vi in zip(xs, v):
        ax.text(xi, vi + (0.6 if vi >= 0 else -0.6), f"{vi:+.0f}%", ha="center", va="bottom" if vi >= 0 else "top",
                fontsize=12, color=TEXT)
ax.axhline(0, color=TEXT, lw=1)
ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=12)
ax.set_ylabel("位置の誤差の変化（＋は悪化）"); ax.set_ylim(-12, 20)
ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
ax.legend(loc="upper right", frameon=False, fontsize=13)
fig.tight_layout(); fig.savefig(sys.argv[3])

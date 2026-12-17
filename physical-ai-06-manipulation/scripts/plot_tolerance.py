"""Chart: grasp success vs how far off-centre the gripper is, by the gap between finger and object.

usage: plot_tolerance.py exp_result.json out.png
"""
import collections
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
T = json.load(open(sys.argv[1]))["trials"]
g = collections.defaultdict(list)
for t in T:
    if t["kind"] == "tolerance":
        cb = 0 if t["clearance"] < 0.01 else 1 if t["clearance"] < 0.02 else 2
        g[(cb, t["offset"])].append(t["success"])
series = [(0, "すき間 1 cm 未満", "#f47230"), (1, "すき間 1〜2 cm", "#00b894"), (2, "すき間 2 cm 以上", "#257de0")]
fig, ax = plt.subplots(figsize=(8, 4.4), dpi=200)
for cb, label, c in series:
    offs = sorted(o for (b, o) in g if b == cb)
    y = [100 * np.mean(g[(cb, o)]) for o in offs]
    x = [o * 1000 for o in offs]
    ax.plot(x, y, color=c, lw=2, marker="o", ms=6, markeredgecolor="white", markeredgewidth=1.5, label=label)
ax.set_xlabel("掴む位置のずれ (mm)", color="#666666")
ax.set_ylabel("持ち上げられた割合 (%)", color="#666666")
ax.set_ylim(-3, 103); ax.set_xlim(-1, 41)
ax.set_xticks(range(0, 41, 5))
ax.grid(color="#e5e5e5", lw=0.8)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color("#e5e5e5")
ax.tick_params(colors="#666666")
ax.legend(frameon=False, loc="upper right", fontsize=10)
fig.tight_layout()
fig.savefig(sys.argv[2])

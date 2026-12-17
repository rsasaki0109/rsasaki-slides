"""Chart: how often each controller fell (out of 20 runs of 20 s) under each condition.

usage: plot_falls.py eval_result.json out.png
"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
R = json.load(open(sys.argv[1]))["results"]
conds = list(dict.fromkeys(r["cond"] for r in R))
ctrls = [("hand", "人が設計した\n歩き方"), ("rl_flat", "学習\n（平地だけで練習）"), ("rl_random", "学習\n（色々な条件で練習）")]
F = np.zeros((len(conds), 3)); S = np.full((len(conds), 3), np.nan)
for i, c in enumerate(conds):
    for j, (k, _) in enumerate(ctrls):
        rs = [r for r in R if r["cond"] == c and r["controller"] == k]
        F[i, j] = 100 * np.mean([r["fell"] for r in rs])
        ok = [r["speed"] for r in rs if not r["fell"]]
        S[i, j] = np.mean(ok) if ok else np.nan
cmap = LinearSegmentedColormap.from_list("falls", ["#ffffff", "#fcd9c6", "#f47230", "#a8400f"])
F, S = F.T, S.T                                   # rows: controllers, columns: conditions
fig, ax = plt.subplots(figsize=(13, 3.9), dpi=200)
ax.imshow(F, cmap=cmap, vmin=0, vmax=100, aspect="auto")
for i in range(3):
    for j in range(len(conds)):
        txt = f"{F[i, j]:.0f}%" + ("" if np.isnan(S[i, j]) else f"\n{S[i, j]:.2f}")
        ax.text(j, i, txt, ha="center", va="center", fontsize=10, color="white" if F[i, j] > 60 else "#191919")
ax.set_yticks(range(3)); ax.set_yticklabels([l for _, l in ctrls], fontsize=10.5, color="#191919")
ax.set_xticks(range(len(conds)))
ax.set_xticklabels([c.replace(" (", "\n(").replace(" ", "\n", 1) + (" ※" if j >= 9 else "") for j, c in enumerate(conds)], fontsize=10, color="#191919")
ax.xaxis.tick_top()
ax.axvline(8.5, color="#191919", lw=1.2)
ax.set_xticks(np.arange(-0.5, len(conds)), minor=True); ax.set_yticks(np.arange(-0.5, 3), minor=True)
ax.grid(which="minor", color="#e5e5e5", lw=1)
ax.tick_params(which="both", length=0)
for s in ax.spines.values():
    s.set_visible(False)
fig.tight_layout()
fig.savefig(sys.argv[2])

"""Chart: every controller under every condition: fell / hardly moved / walked (speed).

usage: plot_falls.py out.png eval0.json eval1.json eval2.json
One result file per training; the hand-designed gait is the same in every file and is drawn once.
"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.patches import Patch

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
FILES = [json.load(open(f))["results"] for f in sys.argv[2:]]
conds = list(dict.fromkeys(r["cond"] for r in FILES[0]))
rows = [("hand", 0, "人の設計")] + [("rl_flat", i, f"平地だけ  {i + 1} 回目") for i in range(len(FILES))] \
    + [("rl_random", i, f"色々な条件  {i + 1} 回目") for i in range(len(FILES))]
FELL, STOOD, WALK = "#f47230", "#f8e0a0", "#ffffff"
fig, ax = plt.subplots(figsize=(13, 5.0), dpi=200)
for i, (c, s, _) in enumerate(rows):
    for j, k in enumerate(conds):
        rs = [r for r in FILES[s] if r["controller"] == c and r["cond"] == k]
        fell = sum(r["fell"] for r in rs)
        ok = [r["speed"] for r in rs if not r["fell"]]
        sp = np.mean(ok) if ok else np.nan
        if fell >= len(rs) / 2:
            col, txt, tc = FELL, f"転倒 {fell}", "#191919"
        else:
            col, txt, tc = (WALK if sp >= 0.1 else STOOD), f"{np.trunc(sp * 100) / 100 if 0.095 <= sp < 0.1 else sp:.2f}".replace("-0.00", "0.00") + (f"\n転倒 {fell}" if fell else ""), "#191919"
        ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, color=col))
        ax.text(j, i, txt, ha="center", va="center", fontsize=11.5, color=tc)
ax.set_xlim(-0.5, len(conds) - 0.5); ax.set_ylim(len(rows) - 0.5, -0.5)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([l for _, _, l in rows], fontsize=12.5, color="#191919")
ax.set_xticks(range(len(conds)))
ax.set_xticklabels([c.replace(" (", "\n(").replace(" ", "\n", 1) + (" ※" if j >= 9 else "") for j, c in enumerate(conds)], fontsize=11, color="#191919")
ax.xaxis.tick_top()
ax.set_xticks(np.arange(-0.5, len(conds)), minor=True); ax.set_yticks(np.arange(-0.5, len(rows)), minor=True)
ax.grid(which="minor", color="#dddddd", lw=1)
ax.axvline(8.5, color="#191919", lw=1.4)
for y in (0.5, 0.5 + len(FILES)):
    ax.axhline(y, color="#191919", lw=1.4)
ax.tick_params(which="both", length=0)
for s in ax.spines.values():
    s.set_visible(False)
ax.legend(handles=[Patch(color=FELL, label="20 回の半分以上転ぶ"), Patch(color=STOOD, label="ほとんど進まない（秒速 0.1 m 未満）"),
                   Patch(facecolor=WALK, edgecolor="#bbbbbb", label="歩く（数字は秒速 m）")],
          loc="upper center", bbox_to_anchor=(0.45, -0.01), ncol=3, frameon=False, fontsize=12.5)
fig.tight_layout(); fig.savefig(sys.argv[1])

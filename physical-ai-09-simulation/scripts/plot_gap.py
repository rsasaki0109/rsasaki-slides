"""Chart: each controller under each simulator change: fell / stood still / walked (speed).

usage: plot_gap.py sim_gap_result.json [wide_result.json] out.png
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
R = []
for f in sys.argv[1:-1]:
    R += json.load(open(f))
out = sys.argv[-1]
changes = list(dict.fromkeys(r["change"] for r in R))
names = {"hand": "人が設計した\n歩き方", "rl_flat": "学習\n（平地だけ）", "rl_random": "学習\n（色々な条件）",
         "rl_wide": "学習（色々な条件\n＋シミュレータの設定）"}
ctrls = [c for c in names if any(r["controller"] == c for r in R)]
FELL, STOOD, WALK = "#f47230", "#f8e0a0", "#ffffff"
fig, ax = plt.subplots(figsize=(13, 1.0 + 0.85 * len(ctrls)), dpi=200)
for i, c in enumerate(ctrls):
    for j, ch in enumerate(changes):
        rs = [r for r in R if r["controller"] == c and r["change"] == ch]
        fell = sum(r["fell"] for r in rs)
        ok = [r["speed"] for r in rs if not r["fell"]]
        sp = np.mean(ok) if ok else np.nan
        if fell >= len(rs) / 2:
            col, txt, tc = FELL, f"転倒\n{fell}/{len(rs)}", "white"
        elif sp < 0.1:
            col, txt, tc = STOOD, f"進まない\n{sp:.2f}", "#191919"
        else:
            col, txt, tc = WALK, f"{sp:.2f}" + (f"\n転倒 {fell}" if fell else ""), "#191919"
        ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, color=col))
        ax.text(j, i, txt, ha="center", va="center", fontsize=10.5, color=tc)
ax.set_xlim(-0.5, len(changes) - 0.5); ax.set_ylim(len(ctrls) - 0.5, -0.5)
ax.set_yticks(range(len(ctrls))); ax.set_yticklabels([names[c] for c in ctrls], fontsize=10.5, color="#191919")
ax.set_xticks(range(len(changes)))
ax.set_xticklabels([c.replace("モーターが柔らかい (kp 半分)", "モーターが\n柔らかい").replace(" (", "\n(").replace(" ", "\n", 1) for c in changes], fontsize=10, color="#191919")
ax.xaxis.tick_top()
ax.set_xticks(np.arange(-0.5, len(changes)), minor=True); ax.set_yticks(np.arange(-0.5, len(ctrls)), minor=True)
ax.grid(which="minor", color="#e5e5e5", lw=1)
ax.tick_params(which="both", length=0)
for s in ax.spines.values():
    s.set_visible(False)
ax.legend(handles=[Patch(color=FELL, label="半分以上転ぶ"), Patch(color=STOOD, label="転ばないが進まない（秒速 0.1 m 未満）"),
                   Patch(facecolor=WALK, edgecolor="#e5e5e5", label="歩く（数字は秒速 m）")],
          loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=3, frameon=False, fontsize=10.5)
fig.tight_layout()
fig.savefig(out)

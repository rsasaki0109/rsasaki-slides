"""Chart: each controller under each simulator change: fell / stood still / walked (speed).

usage: [ONLY=rl_random,rl_wide] plot_gap.py <result json of training 1> [training 2] [training 3] ... out.png
  one row per controller and file: hand / flat 1-3 / random 1-3 / wide 1-3
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.patches import Patch

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
R, rows = [], []          # rows: (label, controller, file index)
out = sys.argv[-1]
names = {"hand": "人が設計した歩き方", "rl_flat": "学習（平地だけ）", "rl_random": "学習（色々な条件）",
         "rl_wide": "続けて設定も練習"}
files = [json.load(open(f)) for f in sys.argv[1:-1]]
changes = list(dict.fromkeys(r["change"] for r in files[0]))
for c in os.environ.get("ONLY", ",".join(names)).split(","):
    ks = [k for k, f in enumerate(files) if any(r["controller"] == c for r in f)]
    for n, k in enumerate(ks):
        rows.append((names[c] + (f" {n + 1} 回目" if len(ks) > 1 else ""), c, k))
FELL, STOOD, WALK = "#f47230", "#f8e0a0", "#ffffff"
fig, ax = plt.subplots(figsize=(13, 1.0 + 0.62 * len(rows)), dpi=200)
for i, (_, c, k) in enumerate(rows):
    for j, ch in enumerate(changes):
        rs = [r for r in files[k] if r["controller"] == c and r["change"] == ch]
        assert len(rs) == 20
        fell = sum(r["fell"] for r in rs)
        ok = [r["speed"] for r in rs if not r["fell"]]
        sp = np.mean(ok) if ok else np.nan
        if fell >= len(rs) / 2:
            col, txt, tc = FELL, f"転倒 {fell}/{len(rs)}", "white"
        else:
            col, tc = (STOOD if sp < 0.1 else WALK), "#191919"
            txt = f"{abs(sp) if abs(sp) < 0.005 else sp:.2f}" + (f"\n転倒 {fell}/{len(rs)}" if fell else "")
        ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, color=col))
        ax.text(j, i, txt, ha="center", va="center", fontsize=12, color=tc)
ax.set_xlim(-0.5, len(changes) - 0.5); ax.set_ylim(len(rows) - 0.5, -0.5)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows], fontsize=12.5, color="#191919")
ax.set_xticks(range(len(changes)))
ax.set_xticklabels([c.replace("モーターが柔らかい (kp 半分)", "モーターが\n柔らかい").replace("にノイズ", "\nにノイズ").replace(" (", "\n(").replace(" ", "\n", 1) for c in changes], fontsize=11.5, color="#191919")
ax.xaxis.tick_top()
ax.set_xticks(np.arange(-0.5, len(changes)), minor=True); ax.set_yticks(np.arange(-0.5, len(rows)), minor=True)
ax.grid(which="minor", color="#e5e5e5", lw=1)
ax.tick_params(which="both", length=0)
for s in ax.spines.values():
    s.set_visible(False)
ax.legend(handles=[Patch(color=FELL, label="半分以上転ぶ"), Patch(color=STOOD, label="進まない（秒速 0.1 m 未満）"),
                   Patch(facecolor=WALK, edgecolor="#e5e5e5", label="歩く（数字は秒速 m）")],
          loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=3, frameon=False, fontsize=12)
fig.tight_layout()
fig.savefig(out)

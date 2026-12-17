"""Chart of sim.json: worst-5% lateral error vs actuator dead time, one line per controller.

usage: plot.py sim.json speed out.png
"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
d = json.load(open(sys.argv[1]))
speed = float(sys.argv[2])
series = [("pid", "PID", "#6a4ce2"), ("pp", "Pure Pursuit", "#f47230"),
          ("mpc_blind", "MPC（遅れを知らない）", "#00b894"), ("mpc_aware", "MPC（遅れを知っている）", "#257de0")]
LOST_Y = 6.0  # row where runs that lost the path are drawn
fig, ax = plt.subplots(figsize=(8, 4.6), dpi=200)
ax.axhspan(0.9, 4.0, color="#f2a600", alpha=0.10, lw=0)
ax.axhline(0.9, color="#f2a600", lw=1.2, ls="--")
ax.text(0.315, 0.8, "狭い 1 割の地点の余裕 0.9 m", fontsize=9, color="#666666", va="top", ha="right")
ax.axhline(4.0, color="#e5e5e5", lw=0.8)
ax.text(0.103, 0.0115, "← この遅れで調整", fontsize=9, color="#666666", va="bottom", ha="left")
offsets = {"pid": -0.009, "pp": -0.003, "mpc_blind": 0.003, "mpc_aware": 0.009}
for key, label, c in series:
    rows = sorted((r for r in d["results"] if r["controller"] == key and r["speed"] == speed), key=lambda r: r["delay"])
    ok = [r for r in rows if not r["lost"] and r["p95"] < 4.0]
    bad = [r for r in rows if r not in ok]
    ax.plot([r["delay"] for r in ok], [r["p95"] for r in ok], color=c, lw=2, marker="o", ms=6, label=label,
            markeredgecolor="white", markeredgewidth=1.5)
    ax.scatter([r["delay"] + offsets[key] for r in bad], [LOST_Y] * len(bad), marker="x", s=60, color=c, lw=2.2, zorder=3)
ax.set_yscale("log")
ax.set_ylim(0.01, 9)
ax.set_yticks([0.01, 0.1, 0.9, LOST_Y]); ax.set_yticklabels(["1 cm", "10 cm", "0.9 m", "道を外れた"])
ax.minorticks_off()
ax.set_xticks([0, 0.1, 0.2, 0.3]); ax.set_xticklabels(["0", "0.1", "0.2", "0.3"])
ax.set_xlim(-0.02, 0.33)
ax.set_xlabel("ハンドルが動き出すまでの遅れ (秒)", color="#666666")
ax.set_ylabel("横ずれ（悪いほう 5%）", color="#666666")
ax.grid(color="#e5e5e5", lw=0.8)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color("#e5e5e5")
ax.tick_params(colors="#666666")
ax.legend(frameon=False, loc="center left", bbox_to_anchor=(0.0, 0.42), fontsize=10)
fig.tight_layout()
fig.savefig(sys.argv[3])

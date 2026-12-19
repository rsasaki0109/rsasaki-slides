"""Figures for #9 experiment 3 (real vs simulated laser in #8's particle filter).

  pf_scans.png        one localization scan, real vs simulated, on the map (same pose); median ranges
  pf_real_vs_sim.png  found out of 20 runs per particle count (#8 pf_result.json vs pf_sim_result.json)

The scans are built by #8's pf.py itself (its set-up part, run with and without SCAN_SOURCE=sim).

usage: plot_scans.py <raw dir used by pf.py> <poses_05.txt>
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
HERE = os.path.dirname(os.path.abspath(__file__))
PF = os.path.join(HERE, "..", "..", "physical-ai-08-classical-ml", "scripts", "pf.py")
OUT = os.path.join(HERE, "..", "img")
INK, MUTED, GRID = "#222222", "#666666", "#e6e6e6"
C1, C2 = "#257de0", "#f47230"
raw, poses = sys.argv[1:3]


def setup(sim):
    if sim:
        os.environ["SCAN_SOURCE"] = "sim"
    else:
        os.environ.pop("SCAN_SOURCE", None)
    src = open(PF).read()
    ns = {"__name__": "setup"}
    old = sys.argv
    sys.argv = ["pf.py", raw, poses, "/dev/null"]
    exec(compile(src[:src.index("N_RUNS = int(")], PF, "exec"), ns)
    sys.argv = old
    return ns


R, S = setup(False), setup(True)
loc = R["loc_frames"]
med_r = np.median(np.concatenate([np.linalg.norm(R["scans"][k], axis=1) for k in loc]))
med_s = np.median(np.concatenate([np.linalg.norm(S["scans"][k], axis=1) for k in loc]))
print("median range real %.1f m, sim %.1f m" % (med_r, med_s))

k = loc[20]
pose = R["pose2d"](k)
lo, RES, occ = R["lo"], R["RES"], R["occ"]
oi, oj = np.nonzero(occ)
mp = lo + (np.c_[oi, oj] + 0.5) * RES
near = np.hypot(*(mp - pose[:2]).T) < 34
fig, axs = plt.subplots(1, 2, figsize=(10, 5.0), dpi=200)
for ax, ns, col, title in [(axs[0], R, C1, "本物の LiDAR"), (axs[1], S, C2, "シミュレータで作った LiDAR")]:
    w = R["to_world"](ns["scans"][k], pose)
    d = np.linalg.norm(ns["scans"][k], axis=1)
    ax.scatter(mp[near, 0], mp[near, 1], s=0.4, color="#c4c4c4", lw=0)
    ax.scatter(w[:, 0], w[:, 1], s=2.5, color=col, lw=0, zorder=3)
    ax.plot(pose[0], pose[1], "^", ms=11, color=INK, zorder=4)
    ax.set_title(f"{title}\nこのスキャンの距離の真ん中 {np.median(d):.1f} m", fontsize=18, color=INK)
    ax.set_xlim(pose[0] - 32, pose[0] + 32); ax.set_ylim(pose[1] - 32, pose[1] + 32)
    ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#dddddd")
    ax.plot([pose[0] + 18, pose[0] + 28], [pose[1] - 29, pose[1] - 29], color=INK, lw=2)
    ax.text(pose[0] + 23, pose[1] - 28, "10 m", ha="center", va="bottom", fontsize=15, color=INK)
fig.text(0.5, 0.01, "灰色：地図　▲：車の位置　同じ場所・同じ時刻",
         ha="center", fontsize=16, color=MUTED)
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.savefig(os.path.join(OUT, "pf_scans.png"), bbox_inches="tight"); plt.close(fig)

real = json.load(open(os.path.join(HERE, "..", "..", "physical-ai-08-classical-ml", "scripts", "pf_result.json")))["res"]
sim = json.load(open(os.path.join(HERE, "pf_sim_result.json")))["res"]
sizes = ["300", "1000", "3000", "10000", "30000"]
lab = {"300": "300", "1000": "1000", "3000": "3000", "10000": "1 万", "30000": "3 万"}
fig, ax = plt.subplots(figsize=(8, 3.9), dpi=200)
x = np.arange(len(sizes)); w = 0.38
for off, res, col, name in [(-w / 2, real, C1, "本物の LiDAR"), (w / 2, sim, C2, "シミュレータの LiDAR")]:
    v = [res[s]["n_ok"] for s in sizes]
    ax.bar(x + off, v, w * 0.92, color=col, label=name)
    for xi, vi in zip(x + off, v):
        ax.text(xi, vi + 0.4, str(vi), ha="center", fontsize=14, color=INK)
ax.set_xticks(x); ax.set_xticklabels([lab[s] for s in sizes], fontsize=14, color=INK)
ax.set_ylim(0, 22); ax.set_yticks([0, 5, 10, 15, 20])
ax.set_xlabel("粒の数", fontsize=14, color=MUTED); ax.set_ylabel("見つけた回数（20 回中）", fontsize=14, color=MUTED)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color("#bbbbbb")
ax.tick_params(colors=MUTED, labelsize=13)
ax.legend(loc="upper left", fontsize=13, frameon=False)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "pf_real_vs_sim.png"), bbox_inches="tight"); plt.close(fig)
print("ok")

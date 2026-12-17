"""Figures for deck #5 from real simulation runs.
traces.npz comes from record_traces.py (same simulator and tuned settings as sim_result.json);
the actuator step response uses the steering model constants of sim.py.

usage: plot_figures.py traces.npz <img dir>
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

import sim

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
INK, MUTED, GRID = "#222222", "#666666", "#e6e6e6"
C1, C2, C3, C4, BASE = "#257de0", "#f47230", "#00a383", "#8e5bd6", "#9a9a9a"
D = np.load(sys.argv[1])
OUT = sys.argv[2].rstrip("/") + "/"
X, Y, PSI, S = D["ref_x"], D["ref_y"], D["ref_psi"], D["ref_s"]


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=MUTED, labelsize=13)


def car_xy(name):
    a = D[name]
    i = a[:, 0].astype(int); e = a[:, 1]
    return X[i] - np.sin(PSI[i]) * e, Y[i] + np.cos(PSI[i]) * e, S[i], e


# ------------------------------------------------ 1. the route: tuning and test sections
ZOOM = (-75, 25, -18, 52)   # the corner around 1800 m used in the trajectory figure
fig, ax = plt.subplots(figsize=(6.4, 5.6), dpi=200)
k = int(800 / 0.5)
ax.plot(X[k:], Y[k:], color=C1, lw=6, solid_capstyle="round")
ax.plot(X[:k + 1], Y[:k + 1], color=BASE, lw=2.5, solid_capstyle="round")   # drawn on top: some streets are driven twice
ax.plot(X[0], Y[0], "o", color=INK, ms=10, mec="white", mew=2, zorder=5)
ax.annotate("スタート", (X[0], Y[0]), xytext=(12, -6), textcoords="offset points", fontsize=14, color=INK)
ax.text(120, 250, "調整：最初の 800 m", fontsize=15, color=MUTED, ha="center")
ax.text(-125, 190, "評価：残りの 1.4 km", fontsize=15, color=C1, ha="center")
x0, x1, y0, y1 = ZOOM
ax.plot([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], color=INK, lw=1, ls=(0, (3, 3)))
ax.text(x0, y1 + 4, "後で拡大する角", fontsize=12, color=INK, ha="left", va="bottom")
ax.plot([100, 200], [-45, -45], color=INK, lw=3)
ax.text(150, -40, "100 m", fontsize=13, color=INK, ha="center", va="bottom")
ax.set_aspect("equal"); ax.axis("off")
fig.tight_layout(); fig.savefig(OUT + "route.png", bbox_inches="tight"); plt.close(fig)

# ------------------------------------------------ 2. step response of the steering
t = np.arange(-0.1, 0.8, sim.DT_SIM)
cmd = np.where(t >= 0, 0.1, 0.0)
fig, ax = plt.subplots(figsize=(7, 4.4), dpi=200)
ax.step(t, cmd, where="post", color=INK, lw=2, ls=(0, (4, 3)))
ax.text(0.78, 0.103, "命令", fontsize=14, color=INK, ha="right", va="bottom")
ax.text(0.42, 0.02, "数字＝動き始めるまでの遅れ（秒）", fontsize=13, color=MUTED, ha="left")
for dly, c in ((0.0, BASE), (0.1, C1), (0.2, C2), (0.3, C4)):
    n = int(round(dly / sim.DT_SIM))
    delta, out = 0.0, []
    for kk in range(len(t)):
        cm = cmd[kk - n] if kk - n >= 0 else 0.0
        target = delta + (cm - delta) * (1 - np.exp(-sim.DT_SIM / sim.TAU))
        delta = np.clip(target, delta - sim.RATE * sim.DT_SIM, delta + sim.RATE * sim.DT_SIM)
        out.append(delta)
    ax.plot(t, out, color=c, lw=2.5)
    j = int(np.argmax(np.array(out) > 0.05))
    ax.text(t[j] + 0.012, 0.05, ("0" if dly == 0 else f"{dly:.1f}"), fontsize=15, color=c, va="center", ha="left",
            bbox=dict(fc="white", ec="none", pad=1))
ax.set_xlim(-0.1, 0.8); ax.set_ylim(-0.005, 0.12)
ax.set_xlabel("命令してからの時間 [秒]", fontsize=14, color=MUTED)
ax.set_ylabel("タイヤの向き [rad]", fontsize=14, color=MUTED)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
fig.tight_layout(); fig.savefig(OUT + "steer_step.png", bbox_inches="tight"); plt.close(fig)

# ------------------------------------------------ 3. where the car went, delay 0.2 s, one corner
runs = [("pid_0.2", "PID", C4), ("pp_0.2", "Pure Pursuit", C2),
        ("mpcblind_0.2", "MPC（遅れを知らない）", C3), ("mpcaware_0.2", "MPC（遅れを知っている）", C1)]
fig, axs = plt.subplots(1, 4, figsize=(12, 3.9), dpi=200)
for ax, (name, lab, c) in zip(axs, runs):
    cx, cy, cs, e = car_xy(name)
    sel = (cs > 1700) & (cs < 1920)
    m = (S > 1690) & (S < 1930)
    ax.plot(X[m], Y[m], color="#d9d9d9", lw=9, solid_capstyle="butt", zorder=1)
    ax.plot(cx[sel], cy[sel], color=c, lw=2.2, zorder=2)
    if name == "pp_0.2":
        ax.plot(cx[-1], cy[-1], "x", color=c, ms=14, mew=3, zorder=3)
        ax.text(cx[-1] + 4, cy[-1] + 4, "道を外れた", fontsize=15, color=INK, ha="left")
    big = np.abs(e[sel]).max()
    if name == "pp_0.2":
        big = None
    ax.set_title(lab, fontsize=17, color=INK)
    ax.text(0.5, -0.04, "横に 10 m 外れて打ち切り" if big is None else "最大 %s" % (f"{big:.1f} m" if big >= 1 else f"{big * 100:.0f} cm"), transform=ax.transAxes,
            fontsize=17, color=INK, ha="center", va="top")
    ax.set_xlim(ZOOM[0], ZOOM[1]); ax.set_ylim(ZOOM[2], ZOOM[3]); ax.set_aspect("equal"); ax.axis("off")
axs[0].plot([-70, -50], [-12, -12], color=INK, lw=2.5)
axs[0].text(-60, -10, "20 m", fontsize=12, color=INK, ha="center", va="bottom")
axs[0].annotate("", (-40, 25), xytext=(-65, 22), arrowprops=dict(arrowstyle="->", color=MUTED, lw=1.5))
axs[0].text(-52, 28, "進む向き", fontsize=12, color=MUTED, ha="center")
fig.tight_layout(w_pad=0.5); fig.savefig(OUT + "corner_paths.png", bbox_inches="tight"); plt.close(fig)

# ------------------------------------------------ 4. pure pursuit look-ahead, delay 0.2 s, lateral error along the corner
fig, ax = plt.subplots(figsize=(7.6, 3.5), dpi=200)
LAB = {"pp_0.2": (1822, 3.4), "pp9_0.2": (1853, 0.7), "pp14_0.2": (1862, -1.25)}
for name, lab, c in (("pp_0.2", "約 5 m 先", C2), ("pp9_0.2", "約 9 m 先", C1), ("pp14_0.2", "約 14 m 先", C4)):
    _, _, cs, e = car_xy(name)
    j = np.where((cs > 1760) & (cs < 1890))[0]
    out = np.where(np.abs(e[j]) > 3.5)[0]
    if len(out):                      # stop the line where the car leaves the plot; it later loses the path
        j = j[:out[0] + 1]
        ax.plot(cs[j[-1]], np.clip(e[j[-1]], -3.8, 3.8), "x", color=c, ms=12, mew=3)
        ax.text(cs[j[-1]] + 3, np.clip(e[j[-1]], -3.8, 3.8), "この後、道を外れた", fontsize=16, color=c, va="center")
    ax.plot(cs[j], e[j], color=c, lw=2.3)
    ax.text(*LAB[name], lab, fontsize=17, color=c, va="center")
ax.axhline(0, color=INK, lw=0.8)
ax.set_ylim(-4, 4); ax.set_xlim(1760, 1890)
ax.set_xlabel("スタートからの距離 [m]（1800 m 付近の左カーブ）", fontsize=15, color=MUTED)
ax.set_ylabel("道からの横ずれ [m]", fontsize=15, color=MUTED)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax); ax.tick_params(labelsize=15)
fig.tight_layout(); fig.savefig(OUT + "lookahead.png", bbox_inches="tight"); plt.close(fig)
print("ok")

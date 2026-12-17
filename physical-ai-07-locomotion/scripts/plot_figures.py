"""Figures for deck #7 from rollouts.npz (record_rollouts.py: single episodes, seed 7000, same
settings as evaluate.py).

usage: plot_figures.py rollouts.npz <img dir>
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
INK, MUTED, GRID = "#222222", "#666666", "#e6e6e6"
C1, C2, C3, C4, BASE = "#257de0", "#f47230", "#00a383", "#8e5bd6", "#9a9a9a"
D = np.load(sys.argv[1])
OUT = sys.argv[2].rstrip("/") + "/"
CTRL = [("hand", "人が設計した歩き方", C1), ("rl_flat", "学習（平地だけで練習）", C2), ("rl_random", "学習（色々な条件で練習）", C3)]


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=MUTED, labelsize=14)


# ------------------------------------------------ 1. filmstrip on 6 cm bumps
fig, axs = plt.subplots(3, 3, figsize=(11, 6.0), dpi=200)
for row, (c, lab, col) in enumerate(CTRL):
    ks = sorted(int(k.split("|")[2]) for k in D.files if k.startswith(f"frame|{c}|"))
    rows = D[f"{c}|でこぼこ 6 cm"]
    fell = rows[-1, 0] < 19.99
    for j, k in enumerate(ks):
        a = axs[row, j]
        a.imshow(D[f"frame|{c}|{k}"][45:345, 40:440]); a.set_xticks([]); a.set_yticks([])
        for s in a.spines.values():
            s.set_visible(False)
        t = min(k, len(rows)) * 0.02
        last = j == len(ks) - 1
        txt = f"{t:.1f} 秒" + ("：転倒" if last and fell else "：歩けた" if last else "")
        a.text(0.03, 0.95, txt, transform=a.transAxes, fontsize=19, color=C2 if last and fell else INK, va="top",
               bbox=dict(fc="white", ec="none", alpha=0.8, pad=2))
    axs[row, 0].set_ylabel(lab.replace("（", "\n（"), fontsize=20, color=col, rotation=0, ha="right", va="center", labelpad=8)
fig.subplots_adjust(left=0.2, right=1, top=1, bottom=0, wspace=0.02, hspace=0.04)
fig.savefig(OUT + "bumps_filmstrip.png", bbox_inches="tight"); plt.close(fig)

# ------------------------------------------------ 2. body tilt with a 0.04 s actuator delay
fig, ax = plt.subplots(figsize=(7.6, 4.2), dpi=200)
r0 = D["rl_flat|平地"]
ax.plot(r0[:, 0], r0[:, 3], color=C2, lw=1.4, alpha=0.35, label="学習（平地だけ）：遅れなし")
for c, lab, col in CTRL:
    r = D[f"{c}|遅れ 0.04 秒"]
    ax.plot(r[:, 0], r[:, 3], color=col, lw=1.8, label={"hand": "人の設計", "rl_flat": "学習（平地だけ）", "rl_random": "学習（色々な条件）"}[c] + "：遅れ 0.04 秒")
    if r[-1, 0] < 19.99:
        ax.plot(r[-1, 0], min(r[-1, 3], 68), "x", color=col, ms=13, mew=3)
        ax.text(r[-1, 0] + 0.3, min(r[-1, 3], 68), "転倒", fontsize=15, color=col, va="center")
h, l = ax.get_legend_handles_labels()
ax.legend(h[1:] + h[:1], l[1:] + l[:1], loc="upper left", bbox_to_anchor=(0.0, 1.0), fontsize=13, frameon=False, handlelength=1.5, ncol=1)
ax.set_xlim(0, 20); ax.set_ylim(0, 98); ax.set_yticks([0, 20, 40, 60])
ax.set_xticks([0, 5, 10, 15, 20])
ax.set_xlabel("時間 [秒]", fontsize=14, color=MUTED); ax.set_ylabel("体の傾き [度]", fontsize=14, color=MUTED)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
fig.tight_layout(); fig.savefig(OUT + "delay_tilt.png", bbox_inches="tight"); plt.close(fig)

# ------------------------------------------------ 3. distance walked: flat and 8 deg uphill
fig, axs = plt.subplots(1, 2, figsize=(8, 3.9), dpi=200, sharey=True)
for ax, cond, title in zip(axs, ("平地", "上り坂 8°"), ("平地", "上り坂 8 度")):
    ax.plot([0, 20], [0, 6], color=BASE, lw=1.3, ls=(0, (4, 3)))
    for c, lab, col in CTRL:
        r = D[f"{c}|{cond}"]
        ax.plot(r[:, 0], r[:, 1], color=col, lw=2.6)
        if r[-1, 0] < 19.99:
            ax.plot(r[-1, 0], r[-1, 1], "x", color=col, ms=12, mew=3)
    ax.set_title(title, fontsize=16, color=INK)
    ax.set_xlim(0, 20.5); ax.set_ylim(-1.5, 7.5); ax.set_xticks([0, 5, 10, 15, 20])
    ax.set_xlabel("時間 [秒]", fontsize=16, color=MUTED)
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax); ax.tick_params(labelsize=16)
axs[0].set_ylabel("前に進んだ距離 [m]", fontsize=16, color=MUTED)
axs[0].text(19.5, 6.4, "目標 0.3 m/秒", fontsize=15, color=MUTED, ha="right")
for c, lab, col in CTRL:
    r = D[f"{c}|平地"]
    axs[0].text(20.3, r[-1, 1] + {"hand": 0.4, "rl_flat": -0.35, "rl_random": 0}[c], {"hand": "人の設計", "rl_flat": "平地だけ", "rl_random": "色々な条件"}[c], fontsize=16, color=col,
                va="center", ha="left", clip_on=False)
axs[1].text(0.8, 6.6, "人の設計：0.5 秒で転倒", fontsize=16, color=C1)
for c, lab, col in CTRL[1:]:
    r = D[f"{c}|上り坂 8°"]
    axs[1].text(20.3, r[-1, 1], {"rl_flat": "平地だけ", "rl_random": "色々な条件"}[c], fontsize=16, color=col,
                va="center", ha="left", clip_on=False)
fig.tight_layout(w_pad=4.5); fig.savefig(OUT + "distance.png", bbox_inches="tight"); plt.close(fig)

# ------------------------------------------------ 4. which feet touch the ground (flat, 10-12 s)
fig, axs = plt.subplots(3, 1, figsize=(7.6, 4.6), dpi=200, sharex=True)
FEET = ["左前", "右前", "左後", "右後"]
for a, (c, lab, col) in zip(axs, CTRL):
    r = D[f"{c}|平地"]
    sel = (r[:, 0] >= 10) & (r[:, 0] <= 12)
    t = r[sel, 0]
    for i in range(4):
        on = r[sel, 4 + i] > 0.5
        a.fill_between(t, 3 - i - 0.38, 3 - i + 0.38, where=on, step="mid", color=col, lw=0)
    a.set_yticks(range(4)); a.set_yticklabels(FEET[::-1], fontsize=15, color=INK)
    a.set_ylim(-0.6, 3.6); a.set_title(lab, fontsize=16, color=col, loc="left", pad=3)
    for s in ("top", "right", "left"):
        a.spines[s].set_visible(False)
    a.spines["bottom"].set_color("#bbbbbb"); a.tick_params(colors=MUTED, labelsize=14, length=0)
axs[-1].set_xlabel("時間 [秒]（平地、色＝足が地面に着いている）", fontsize=15, color=MUTED)
fig.tight_layout(h_pad=0.6); fig.savefig(OUT + "gait.png", bbox_inches="tight"); plt.close(fig)
print("ok")

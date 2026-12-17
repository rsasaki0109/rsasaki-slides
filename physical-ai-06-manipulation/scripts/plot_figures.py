"""Charts for deck #6 from exp_result.json (experiments.py): perception errors, grip force vs
weight, rule vs learned per shape, and the learning curve.

usage: plot_figures.py exp_result.json <img dir>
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
INK, MUTED, GRID = "#222222", "#666666", "#e6e6e6"
C1, C2, C3, C4, BASE = "#257de0", "#f47230", "#00a383", "#8e5bd6", "#9a9a9a"
D = json.load(open(sys.argv[1]))
OUT = sys.argv[2].rstrip("/") + "/"
T = D["trials"]
SEEN = ("box", "cylinder", "sphere")


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=MUTED, labelsize=13)


# ------------------------------------------------ 1. perception errors (rule-based planner, all 6 shapes)
g = collections.defaultdict(list)
for t in T:
    if t["kind"] == "perception":
        g[tuple(t["cond"])].append(t["success"])
base = 100 * np.mean(g[("none", 0)])
panels = [("取り付けのずれ [cm]", "calib", [0.005, 0.01, 0.02, 0.03], lambda v: f"{v * 100:g}", C1),
          ("距離のばらつき [mm]", "noise", [0.002, 0.005, 0.01, 0.02], lambda v: f"{v * 1000:g}", C2),
          ("距離の倍率", "scale", [-0.1, -0.05, 0.05, 0.1], lambda v: f"{v * 100:+g}%", C4)]
fig, axs = plt.subplots(1, 3, figsize=(8, 3.8), dpi=200, sharey=True)
for ax, (title, key, vals, fmt, c) in zip(axs, panels):
    y = [100 * np.mean(g[(key, v)]) for v in vals]
    x = np.arange(len(vals))
    ax.axhline(base, color=BASE, lw=1.2, ls=(0, (3, 3)))
    ax.bar(x, y, width=0.68, color=c)
    for xi, yi in zip(x, y):
        ax.text(xi, yi + 2, f"{yi:.0f}", ha="center", fontsize=17, color=INK)
    ax.set_xticks(x); ax.set_xticklabels([fmt(v) for v in vals], fontsize=17, color=INK)
    ax.set_title(title, fontsize=16, color=INK)
    ax.set_ylim(0, 110); ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax); ax.tick_params(labelsize=15)
axs[0].set_ylabel("持ち上げられた割合 [%]", fontsize=17, color=MUTED)
axs[2].text(3.45, base + 1.5, f"誤差なし {base:.0f}%", fontsize=17, color=MUTED, ha="right", va="bottom")
fig.tight_layout(w_pad=0.8); fig.savefig(OUT + "perception.png", bbox_inches="tight"); plt.close(fig)

# ------------------------------------------------ 2. friction x grip vs weight: every object, success or not
rng = np.random.default_rng(0)
fig, ax = plt.subplots(figsize=(8, 3.6), dpi=200)
grips = (2.0, 5.0, 15.0)
for row, gf in enumerate(grips):
    P = [t for t in T if t["kind"] == "physics" and t["grip"] == gf]
    r = np.array([t["mu"] * 2 * gf / (t["mass"] * 9.81) for t in P])
    s = np.array([t["success"] for t in P])
    yy = row + rng.uniform(-0.28, 0.28, len(r))
    ax.scatter(r[s], yy[s], s=10, color=C1, alpha=0.7, lw=0)
    ax.scatter(r[~s], yy[~s], s=10, color=C2, alpha=0.9, lw=0)
    pc = 100 * s.mean()
    ax.text(42, row, f"成功 {pc:.0f}%" if abs(pc - round(pc)) < 0.05 or pc < 99 else f"成功 {pc:.1f}%", fontsize=17, color=INK, va="center", ha="left")
ax.axvline(1, color=INK, lw=1.2)
ax.text(0.95, 2.55, "重さと釣り合う", fontsize=17, color=INK, ha="right", va="center")
ax.scatter([], [], s=30, color=C1, label="成功"); ax.scatter([], [], s=30, color=C2, label="失敗")
ax.legend(loc="lower left", bbox_to_anchor=(0.0, 0.98), ncol=2, fontsize=17, frameon=False, handletextpad=0.2)
ax.set_xscale("log"); ax.set_xlim(0.15, 38)
ax.set_xticks([0.2, 0.5, 1, 2, 5, 10, 20]); ax.set_xticklabels(["0.2", "0.5", "1", "2", "5", "10", "20"])
ax.minorticks_off()
ax.set_yticks(range(3)); ax.set_yticklabels([f"握る力 {gf:g} N" for gf in grips], fontsize=17, color=INK)
ax.set_ylim(-0.5, 2.7)
ax.set_xlabel("摩擦 × 握る力 ÷ 重さ（1 個 = 1 点）", fontsize=17, color=MUTED)
ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax); ax.tick_params(axis='x', labelsize=15); ax.tick_params(axis='y', labelsize=16)
fig.tight_layout(); fig.savefig(OUT + "grip.png", bbox_inches="tight"); plt.close(fig)

# ------------------------------------------------ 3. rule vs learned per shape (depth noise 1 cm, 30k training grasps)
L = [r for r in D["learned"] if r["noise"] == 0.01 and r["n_train"] == max(x["n_train"] for x in D["learned"])]
rows = [("box", "箱"), ("cylinder", "円柱"), ("sphere", "球"), ("lshape", "L 字"), ("capsule", "カプセル"), ("ellipsoid", "楕円体")]
fig, ax = plt.subplots(figsize=(7.4, 4.4), dpi=200)
for k, (fam, lab) in enumerate(rows):
    y = len(rows) - 1 - k + (-0.6 if k >= 3 else 0)
    rr = [r for r in L if r["family"] == fam]
    a, b = 100 * np.mean([r["classical"] for r in rr]), 100 * np.mean([r["learned"] for r in rr])
    ax.plot([a, b], [y, y], color="#cccccc", lw=3, zorder=1)
    ax.plot(a, y, "o", ms=12, color=BASE, mec="white", mew=2, zorder=2)
    ax.plot(b, y, "o", ms=12, color=C1, mec="white", mew=2, zorder=3)
    lo, hi = (a, b) if a <= b else (b, a)
    ax.text(lo - 1.5, y, f"{lo:.0f}", ha="right", va="center", fontsize=13, color=BASE if lo == a else C1)
    ax.text(hi + 1.5, y, f"{hi:.0f}", ha="left", va="center", fontsize=13, color=BASE if hi == a else C1)
    ax.text(52, y, lab, ha="left", va="center", fontsize=15, color=INK)
ax.text(52, 5.55, "学習に使った形", fontsize=13, color=MUTED, va="bottom")
ax.text(52, 1.95, "初めて見る形", fontsize=13, color=MUTED, va="bottom")
ax.plot([], [], "o", ms=10, color=BASE, label="ルール"); ax.plot([], [], "o", ms=10, color=C1, label="学習（3 万回）")
ax.legend(loc="upper left", fontsize=13, frameon=False, bbox_to_anchor=(0.30, 1.04), ncol=2)
ax.set_xlim(50, 104); ax.set_ylim(-1.0, 6.2); ax.set_yticks([])
ax.set_xticks([60, 70, 80, 90, 100])
ax.set_xlabel("持ち上げられた割合 [%]（距離のばらつき 1 cm）", fontsize=13, color=MUTED)
ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax); ax.spines["left"].set_visible(False)
fig.tight_layout(); fig.savefig(OUT + "rule_vs_learned.png", bbox_inches="tight"); plt.close(fig)

# ------------------------------------------------ 4. learning curve: unseen shapes, depth noise 1 cm
ns = sorted({r["n_train"] for r in D["learned"]})
fig, ax = plt.subplots(figsize=(6.4, 4.2), dpi=200)
for noise, c, lab in ((0.01, C1, "ばらつき 1 cm"),):
    y = [100 * np.mean([r["learned"] for r in D["learned"] if r["n_train"] == n and r["noise"] == noise and r["family"] not in SEEN]) for n in ns]
    rule = 100 * np.mean([r["classical"] for r in D["learned"] if r["n_train"] == ns[0] and r["noise"] == noise and r["family"] not in SEEN])
    ax.plot(ns, y, "-", color=c, lw=2.5)
    ax.plot(ns, y, "o", color=c, ms=10, mec="white", mew=2)
    for n, v in zip(ns, y):
        ax.text(n, v + 1.4, f"{v:.0f}%", ha="center", fontsize=14, color=INK)
    ax.axhline(rule, color=BASE, lw=1.5, ls=(0, (4, 3)))
    ax.text(ns[-1], rule - 1.2, f"ルール {rule:.0f}%", ha="right", va="top", fontsize=14, color=MUTED)
ax.set_xscale("log"); ax.set_xticks(ns); ax.set_xticklabels([f"{n:,}" for n in ns]); ax.minorticks_off()
ax.set_ylim(75, 100)
ax.set_xlabel("学習に使った把持の回数", fontsize=14, color=MUTED)
ax.set_ylabel("初めて見る形の成功率 [%]", fontsize=14, color=MUTED)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
fig.tight_layout(); fig.savefig(OUT + "learning_curve.png", bbox_inches="tight"); plt.close(fig)
print("ok")

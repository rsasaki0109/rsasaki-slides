"""Figures for #8: kf.png (error over time) and small_data.png (AUC vs training size)."""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "font.size": 15, "axes.edgecolor": "#666666",
                     "axes.labelcolor": "#191919", "xtick.color": "#666666", "ytick.color": "#666666"})
BLUE, ORANGE, AQUA, YELLOW, VIOLET = "#257de0", "#f47230", "#00b894", "#f2a600", "#6a4ce2"
TEXT, MUTED, GRID = "#191919", "#666666", "#e5e5e5"
d = sys.argv[1]

# --- Kalman filter
k = json.load(open(f"{d}/scripts/kf_result.json"))
tr = k["trace"]; t = np.array(tr["t"])
fig, ax = plt.subplots(figsize=(12, 5.6), dpi=150)
for a, b in k["outages"]:
    ax.axvspan(a, b, color="#f0f0f0", zorder=0)
    ax.text((a + b) / 2, 380, "GPS なし", ha="center", va="top", color=MUTED, fontsize=14)
for key, col, lab in [("gps_only", YELLOW, "GPS だけ"), ("dead_reck", VIOLET, "車輪＋ジャイロだけ"),
                      ("ekf5_tuned", BLUE, "カルマンフィルタ（両方）")]:
    e = np.array(tr[key])
    ax.plot(t, np.maximum(e, 0.5), color=col, lw=2, label=lab)
sig = np.array(tr["ekf5_tuned_sigma"])
ax.fill_between(t, 0.5, np.maximum(2.45 * sig, 0.5), color=BLUE, alpha=0.15, lw=0,
                label="カルマンフィルタ自身の「95% この範囲」")
ax.set_yscale("log"); ax.set_ylim(0.5, 450); ax.set_xlim(0, t[-1])
ax.set_yticks([1, 3, 10, 30, 100, 300]); ax.set_yticklabels(["1", "3", "10", "30", "100", "300"])
ax.set_xlabel("時間 [秒]"); ax.set_ylabel("位置の誤差 [m]（対数）")
ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False, fontsize=13, ncol=4, handlelength=1.5)
fig.tight_layout(); fig.savefig(f"{d}/img/kf.png"); plt.close(fig)

# --- small data
r = json.load(open(f"{d}/scripts/small_data_result.json"))
fig, ax = plt.subplots(figsize=(12, 5.2), dpi=150)
spec = [("svm_rbf", BLUE, "SVM（カーネル法）"), ("gp", AQUA, "ガウス過程"), ("logistic", YELLOW, "ロジスティック回帰"),
        ("boosted_trees", ORANGE, "勾配ブースティング木"), ("mlp", VIOLET, "ニューラルネット (MLP)")]
for key, col, lab in spec:
    ns = sorted(int(n) for n in r[key])
    a = [r[key][str(n)]["auc"] for n in ns]
    ax.plot(ns, a, color=col, lw=2, marker="o", ms=7, label=lab)
ax.set_xscale("log"); ax.set_xticks([30, 100, 300, 1000, 3000, 10000, 20000])
ax.set_xticklabels(["30", "100", "300", "1000", "3000", "1万", "2万"])
ax.set_ylim(0.6, 1.0)
ax.set_xlabel("学習に使った把持の試行数"); ax.set_ylabel("良い把持を見分ける力（AUC）")
ax.axvspan(25, 400, color="#f0f0f0", zorder=0)
ax.text(100, 0.985, "少ないデータ", ha="center", va="top", color=MUTED, fontsize=14)
ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
ax.legend(loc="lower right", frameon=False, fontsize=13)
fig.tight_layout(); fig.savefig(f"{d}/img/small_data.png"); plt.close(fig)

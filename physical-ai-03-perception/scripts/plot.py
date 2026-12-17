"""Figures for the deck from evaluate.py output: python plot.py <out_dir> <raw_dir> <img_dir>."""
import json
import sys

import cv2
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
out, raw, img = sys.argv[1:4]
STEREO, MONO = "#257de0", "#f47230"
TEXT, MUTED, GRID = "#191919", "#666666", "#e5e5e5"

# 1. error vs true distance
p = np.load(f"{out}/points.npy")
edges = np.arange(0, 65, 5)
fig, ax = plt.subplots(figsize=(8, 4.6), dpi=200)
for mi, label, color in [(0, "カメラ 2 台（三角測量）", STEREO), (1, "カメラ 1 台（AI）", MONO)]:
    q = p[(p[:, 1] == mi) & (p[:, 3] > 0)]
    xs, ys = [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        s = q[(q[:, 2] >= max(lo, 1)) & (q[:, 2] < hi)]
        xs.append((lo + hi) / 2)
        ys.append(np.median(np.abs(s[:, 3] - s[:, 2])))
    ax.plot(xs, ys, color=color, lw=2, marker="o", ms=5, label=label)
    ax.annotate(label, (xs[-1], ys[-1]), xytext=(6, 0), textcoords="offset points",
                va="center", color=TEXT, fontsize=11)
ax.set_xlabel("本当の距離 (m)", color=MUTED)
ax.set_ylabel("距離の誤差 (m、中央値)", color=MUTED)
ax.set_xlim(0, 78)
ax.set_ylim(0, None)
ax.grid(color=GRID, lw=0.8)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(GRID)
ax.tick_params(colors=MUTED)
ax.legend(frameon=False, loc="upper left", fontsize=11)
fig.tight_layout()
fig.savefig(f"{img}/error_vs_distance.png")

# 2. one frame: image, LiDAR answer, stereo, mono
k = "0000000500"
d = np.load(f"{out}/sample_{k}.npy", allow_pickle=True).item()
left = cv2.cvtColor(cv2.imread(f"{raw}/image_02/{k}.png"), cv2.COLOR_BGR2RGB)
objs = [o for o in json.load(open(f"{out}/objects.json")) if o["frame"] == int(k)]
cmap = plt.get_cmap("turbo_r")
vmax = 50
fig, axes = plt.subplots(4, 1, figsize=(9, 8.2), dpi=200)
gt = d["gt"]
vv, uu = np.nonzero(gt)
panels = [("カメラ画像", None), ("LiDAR（答え）", None), ("カメラ 2 台（三角測量）", d["sgbm"]), ("カメラ 1 台（AI）", d["da_mono"])]
for ax, (title, D) in zip(axes, panels):
    ax.axis("off")
    ax.set_title(title, loc="left", fontsize=12, color=TEXT)
    if title == "カメラ画像":
        ax.imshow(left)
        for o in objs:
            x0, y0, x1, y1 = o["box"]
            ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="white", lw=1.5))
            ax.text(x0, y0 - 4, f"{o['true']:.0f} m", color="white", fontsize=9,
                    bbox=dict(fc="black", ec="none", alpha=0.6, pad=1))
    elif D is None:
        ax.imshow(left * 0 + 30)
        ax.scatter(uu, vv, c=gt[vv, uu], cmap=cmap, vmin=0, vmax=vmax, s=0.3)
    else:
        show = np.ma.masked_where(D <= 0, np.clip(D, 0, vmax))
        ax.imshow(left * 0 + 30)
        ax.imshow(show, cmap=cmap, vmin=0, vmax=vmax)
        for o in objs:
            x0, y0, x1, y1 = o["box"]
            v = o["sgbm" if "2 台" in title else "da_mono"]
            ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="white", lw=1.5))
            ax.text(x0, y0 - 4, f"{v:.0f} m" if v else "穴", color="white", fontsize=9,
                    bbox=dict(fc="black", ec="none", alpha=0.6, pad=1))
sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, vmax))
cb = fig.colorbar(sm, ax=axes, fraction=0.025, pad=0.01)
cb.set_label("距離 (m)")
fig.savefig(f"{img}/frame500.png", bbox_inches="tight")
print("ok")

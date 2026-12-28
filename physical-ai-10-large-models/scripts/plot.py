"""Figures for #10: accuracy by instruction type (accuracy.png) and an example scene (scene.png).

usage: plot.py pick.json vlm.json scenes.npz img_dir measured.json
"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "font.size": 15})
BLUE, ORANGE, AQUA, MUTED, GRID, TEXT = "#257de0", "#f47230", "#00b894", "#666666", "#e5e5e5", "#191919"
pick = json.load(open(sys.argv[1]))["summary"]
rule = {t: v["measured"] for t, v in json.load(open(sys.argv[5]))["summary"].items()}
vlm = json.load(open(sys.argv[2]))["summary"]
types = ["colour", "shape", "colour+shape", "left/right", "near/far", "size"]
labels = ["色", "形", "色＋形", "左右", "遠近", "大きさ"]
fig, ax = plt.subplots(figsize=(12, 5.2), dpi=150)
x = np.arange(len(types)); w = 0.26
series = [("CLIP（切り抜き）", BLUE, [pick[t]["clip"] for t in types]),
          ("対話型モデル（画像全体）", ORANGE, [vlm[t] for t in types]),
          ("古典の計算（深度と画素の色）", AQUA, [rule.get(t, np.nan) for t in types])]
for k, (lab, col, v) in enumerate(series):
    v = 100 * np.array(v, float)
    xs = x + (k - 1) * w
    ax.bar(xs, np.nan_to_num(v), w * 0.92, color=col, label=lab)
    for xi, vi in zip(xs, v):
        ax.text(xi, (0 if np.isnan(vi) else vi) + 1.5, "—" if np.isnan(vi) else f"{vi:.0f}", ha="center", fontsize=12,
                color=MUTED if np.isnan(vi) else TEXT)
ax.axhline(25, color=MUTED, lw=1.2, ls="--", label="当てずっぽう（25%）")
ax.set_xticks(x); ax.set_xticklabels(labels)
ax.set_ylim(0, 108); ax.set_ylabel("正しく選べた割合 [%]")
ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, frameon=False, fontsize=13)
fig.tight_layout(); fig.savefig(f"{sys.argv[4]}/accuracy.png"); plt.close(fig)

# example scene with numbered marks
from PIL import Image, ImageDraw, ImageFont
d = np.load(sys.argv[3])
k = 1
im = Image.fromarray(d["rgb"][k]); dr = ImageDraw.Draw(im)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
for i in range(4):
    ys, xs = np.nonzero(d["mask"][k] == i)
    xx, yy = xs.max() + 4, ys.min() - 4
    dr.rectangle([xx, yy, xx + 20, yy + 26], fill="black")
    dr.text((xx + 4, yy + 1), str(i + 1), fill="white", font=font)
im = im.crop((0, 40, 448, 330))
im.save(f"{sys.argv[4]}/scene.png")
print(json.loads(str(d["scenes"]))[k]["queries"])

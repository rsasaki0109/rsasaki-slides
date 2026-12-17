"""More figures for deck #3 from evaluate.py output and the KITTI frames it used.

  stereo_shift.png   the same road sign in the left / right camera: the pixel shift gives the distance
  blind_band.png     where the 314 detected cars sit in the image; the 23 stereo could not measure
  zoom_ratio.png     estimate / LiDAR answer on the same central pixels: AI on the original image,
                     AI on the 2x zoomed image, stereo

usage: python plot_figures.py <out_dir> <raw_dir> <img_dir>
"""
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
STEREO, MONO, ZOOM, GREY = "#257de0", "#f47230", "#8e5bd6", "#9a9a9a"
INK, MUTED, GRID = "#222222", "#666666", "#e6e6e6"
meta = json.load(open(f"{out}/meta.json"))
f, B = meta["f"], meta["baseline"]


def rgb(path):
    return cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB)


# 1. the same sign in both cameras --------------------------------------------------------
k = "0000000100"
L, R = rgb(f"{raw}/image_02/{k}.png"), rgb(f"{raw}/image_03/{k}.png")
gt = np.load(f"{out}/sample_{k}.npy", allow_pickle=True).item()["gt"]
# pole column = brightest column below the sign, in each image
xl = 1100 + int(np.argmax(L[150:240, 1100:1200].mean(axis=(0, 2))))
xr = 1000 + int(np.argmax(R[150:240, 1000:1200].mean(axis=(0, 2))))
d = xl - xr
g = gt[60:250, xl - 6:xl + 7]; g = g[g > 0]
lidar = float(np.median(g[g < np.percentile(g, 50) + 0.3]))  # the pole, not the hedge behind it
z = f * B / d
print(f"pole x left {xl} right {xr} shift {d} px -> {z:.2f} m, LiDAR {lidar:.2f} m")
X0, X1, Y1 = 960, 1242, 262
fig, axes = plt.subplots(1, 2, figsize=(8, 4.1), dpi=200)
for ax, im, title in zip(axes, (L, R), ("左のカメラ", "右のカメラ（0.54 m 右）")):
    ax.imshow(im[:Y1, X0:X1], extent=(X0, X1, Y1, 0))
    ax.axvline(xl, color="white", lw=2.2, ls=(0, (4, 3)))
    ax.set_title(title, fontsize=15, color=INK, loc="left")
    ax.axis("off")
axes[1].axvline(xr, color=MONO, lw=2.6)
axes[1].annotate("", (xr, 205), (xl, 205), arrowprops=dict(arrowstyle="-|>", color="white", lw=2.2, mutation_scale=18))
axes[1].text((xl + xr) / 2, 228, f"{d} 画素", color="white", fontsize=15, ha="center", va="center",
             bbox=dict(fc="black", ec="none", alpha=0.55, pad=2))
fig.text(0.5, 0.02, f"距離 ＝ 焦点距離 {f:.0f} 画素 × 間隔 {B:.2f} m ÷ ずれ {d} 画素 ＝ {z:.1f} m　（LiDAR の答え {lidar:.1f} m）",
         ha="center", fontsize=14, color=INK)
fig.tight_layout(rect=(0, 0.07, 1, 1), w_pad=0.6)
fig.savefig(f"{img}/stereo_shift.png", bbox_inches="tight")
plt.close(fig)

# 2. where the cars are in the image, and which ones stereo could not measure ----------------
objs = [o for o in json.load(open(f"{out}/objects.json")) if o["label"] in ("car", "truck")]
miss = [o for o in objs if not o["sgbm"]]
print("cars", len(objs), "not measured by stereo", len(miss), "left edge of those boxes <192 px:",
      sum(o["box"][0] < 192 for o in miss))
k = "0000000500"
im = rgb(f"{raw}/image_02/{k}.png")
H, W = im.shape[:2]
fig, ax = plt.subplots(figsize=(6.4, 3.1), dpi=250)
ax.imshow((im * 0.55 + 255 * 0.45).astype(np.uint8))
ax.axvspan(0, 192, color=MONO, alpha=0.18, lw=0)
ax.axvline(192, color=MONO, lw=1.5)
for o in objs:
    x0, y0, x1, y1 = o["box"]
    ok = bool(o["sgbm"])
    ax.plot((x0 + x1) / 2, (y0 + y1) / 2, "o", ms=4.5 if ok else 6.5, color=STEREO if ok else MONO,
            mec="white", mew=0.6, alpha=0.75 if ok else 1.0, zorder=3 if not ok else 2)
ax.text(96, 14, "右の\nカメラに\n写らない\n帯", ha="center", va="top", fontsize=13, color=INK,
        bbox=dict(fc="white", ec="none", alpha=0.8, pad=2))
ax.plot([], [], "o", ms=8, color=STEREO, label=f"測れた車（{len(objs) - len(miss)} 台）")
ax.plot([], [], "o", ms=9, color=MONO, label=f"測れなかった車（{len(miss)} 台）")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=2, fontsize=14, frameon=False, handletextpad=0.2)
ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")
fig.tight_layout()
fig.savefig(f"{img}/blind_band.png", bbox_inches="tight")
plt.close(fig)

# 3. zoom: estimate / answer on the same central pixels -------------------------------------
p = np.load(f"{out}/points.npy", mmap_mode="r")
meth = np.asarray(p[:, 1])
z2 = np.asarray(p[meth == 2])
mask = z2[:, 3] > 0
t = z2[mask, 2]
series = [("AI（元の画像）", np.asarray(p[meth == 1, 3])[mask], MONO, (2.0, 10), "center"),
          ("AI（2 倍に拡大）", z2[mask, 3], ZOOM, (0.42, 10), "center"),
          ("カメラ 2 台", np.asarray(p[meth == 0, 3])[mask], STEREO, (1.12, 28), "left")]
bins = np.exp(np.linspace(np.log(0.25), np.log(4), 121))
fig, ax = plt.subplots(figsize=(6.6, 3.9), dpi=250)
ax.axvspan(0.9, 1.1, color=GREY, alpha=0.15, lw=0)
ax.text(1.0, 1.02, "誤差 10% 以内", transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=14, color=MUTED)
ymax = 0
for label, e, c, xy, ha in series:
    ok = e > 0
    r = e[ok] / t[ok]
    h, _ = np.histogram(r, bins=bins)
    h = h / ok.sum() * 100
    ymax = max(ymax, h.max())
    xc = np.sqrt(bins[:-1] * bins[1:])
    ax.fill_between(xc, h, color=c, alpha=0.18, lw=0)
    ax.plot(xc, h, color=c, lw=2)
    med = float(np.median(r)); w10 = float((np.abs(r - 1) < 0.1).mean())
    ax.text(xy[0], xy[1], f"{label}\n中央値 {med:.2f}\n10% 以内 {w10:.0%}", ha=ha, va="bottom", fontsize=15, color=c)
    print(f"{label}: median ratio {med:.3f}, within 10% {w10:.3f}, n {ok.sum()}")
ax.set_xscale("log")
ticks = [0.25, 0.5, 1, 2, 4]
ax.set_xticks(ticks); ax.set_xticklabels(["0.25", "0.5", "1", "2", "4"]); ax.minorticks_off()
ax.set_xlim(0.25, 4); ax.set_ylim(0, ymax * 1.12)
ax.set_xlabel("推定 ÷ 答え", fontsize=15, color=MUTED)
ax.set_ylabel("画素の割合 [%]", fontsize=15, color=MUTED)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color("#bbbbbb")
ax.tick_params(colors=MUTED, labelsize=14)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig(f"{img}/zoom_ratio.png", bbox_inches="tight")
plt.close(fig)
print("ok")

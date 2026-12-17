"""More figures for deck #4.

  map_build.png    the obstacle map (cells seen in >= 3 scans) around frame 180, with that one scan on top
  yaw5_drift.png   sideways drift vs distance since the last map check: lidar_slam vs 5 deg mounting error
  stale_split.png  share of map cells that changed: across the two passes vs within one pass (stale_result.json)

usage: python plot_figures.py <map.npz> <nscan.npy> <raw_dir with calib_*.txt> <poses_05.txt> <scans.npz> <img_dir>
  scans.npz: first 401 scans of the KITTI 05 rosbag (/kitti/velo), same frames as raw drive 0018
"""
import json
import os
import sys

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import ListedColormap

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
map_npz, nscan_npy, raw, poses_path, scans_npz, img = sys.argv[1:7]
HERE = os.path.dirname(os.path.abspath(__file__))
BLUE, ORANGE, GREEN, PURPLE, GREY = "#257de0", "#f47230", "#00a383", "#8e5bd6", "#9a9a9a"
INK, MUTED, GRID = "#222222", "#666666", "#e6e6e6"


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=MUTED, labelsize=13)


def read(path):
    d = {}
    for line in open(path):
        if ":" in line:
            k, v = line.split(":", 1)
            try:
                d[k] = np.array([float(x) for x in v.split()])
            except ValueError:
                pass
    return d


# 1. the map and one scan ----------------------------------------------------------------
m = np.load(map_npz); occ = np.load(nscan_npy) >= 3
lo, res, route = m["lo"], float(m["res"]), m["route"]
c2c = read(os.path.join(raw, "calib_cam_to_cam.txt")); v2c = read(os.path.join(raw, "calib_velo_to_cam.txt"))
R0 = np.eye(4); R0[:3, :3] = c2c["R_rect_00"].reshape(3, 3)
Tv = np.eye(4); Tv[:3, :3] = v2c["R"].reshape(3, 3); Tv[:3, 3] = v2c["T"]
P = np.loadtxt(poses_path).reshape(-1, 3, 4)
F = 180
T = np.eye(4); T[:3, :] = P[F]
W = T @ R0 @ Tv
s = np.load(scans_npz)[f"s{F}"][:, :3].astype(np.float64)
h = s[:, 2] + 1.73
keep = (h > 0.3) & (h < 2.0) & (np.hypot(s[:, 0], s[:, 1]) < 30) & (np.hypot(s[:, 0], s[:, 1]) > 2.5)  # as build_map.py
q = (W[:3, :3] @ s[keep].T).T + W[:3, 3]
c = route[F]
ahead = route[min(F + 8, len(route) - 1)] - c
ang = np.arctan2(ahead[0], ahead[1])  # rotate so that the heading points up
Rm = np.array([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]])
ii, jj = np.nonzero(occ)
cells = (np.stack([ii, jj], 1) + 0.5) * res + lo
r = 32
near = np.all(np.abs(cells - c) < r * 1.5, axis=1)
cr = (cells[near] - c) @ Rm.T
qr = (q[:, [0, 2]] - c) @ Rm.T
rr = (route - c) @ Rm.T
fig, ax = plt.subplots(figsize=(6.4, 5.6), dpi=220)
ax.scatter(cr[:, 0], cr[:, 1], s=2.2, marker="s", c="#b5b5b5", lw=0)
ax.scatter([], [], s=40, marker="s", c="#b5b5b5", label="地図（277 回分）")
ax.plot(rr[:, 0], rr[:, 1], color=INK, lw=1, alpha=0.35, ls=(0, (2, 2)))
ax.scatter(qr[:, 0], qr[:, 1], s=0.8, c=BLUE, lw=0)
ax.scatter([], [], s=40, c=BLUE, label="その 1 回分")
ax.add_patch(plt.Rectangle((-0.9, -2.5), 1.8, 4.5, fc="white", ec=ORANGE, lw=1.8, zorder=4))
ax.annotate("", (0, 7), (0, 2.4), arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=1.8))
ax.set_aspect("equal"); ax.set_xlim(-r, r); ax.set_ylim(-r * 0.62, r * 0.78)
ax.set_xticks([]); ax.set_yticks([])
for sp in ax.spines.values():
    sp.set_visible(False)
ax.plot([r - 22, r - 12], [-r * 0.58] * 2, color=INK, lw=2)
ax.text(r - 17, -r * 0.58 + 0.9, "10 m", ha="center", va="bottom", fontsize=12, color=INK)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=2, fontsize=13, frameon=False, handletextpad=0.2, columnspacing=0.8)
fig.tight_layout()
fig.savefig(f"{img}/map_build.png", bbox_inches="tight")
plt.close(fig)

# 2. sideways drift: normal vs 5 deg mounting error ------------------------------------------
d = json.load(open(os.path.join(HERE, "drift_result.json")))
Ls = [10, 25, 50, 100]
fig, ax = plt.subplots(figsize=(6.6, 4.6), dpi=220)
ax.axhline(2.0, color=GREY, lw=1.2, ls=(0, (4, 3)))
ax.text(62, 2.2, "道の余裕（中央値 2 m）", fontsize=13, color=MUTED, va="bottom", ha="left")
for key, label, col in [("lidar_slam_yaw5", "取り付けが 5 度ずれ", ORANGE), ("lidar_slam", "正しく取り付け", BLUE)]:
    y = [d[key][f"{L}m"]["side_median"] for L in Ls]
    ax.plot(Ls, y, color=col, lw=2.5, marker="o", ms=8, mec="white", mew=1.5)
    for L, v in zip(Ls, y):
        if key.endswith("5") or L == 100:
            ax.annotate(f"{v:.2f} m" if v < 1.5 else f"{v:.1f} m", (L, v), xytext=(-6, 9) if key.endswith("5") else (0, 9),
                        textcoords="offset points", ha="right" if key.endswith("5") else "center", fontsize=13, color=INK)
    ax.text(Ls[-1] + 1, y[-1], label, fontsize=14, color=col, va="center")
ax.set_xlim(0, 135); ax.set_ylim(-0.4, 10)
ax.set_xticks(Ls)
ax.set_xlabel("地図と見比べてから走った距離 [m]", fontsize=14, color=MUTED)
ax.set_ylabel("横のずれ [m]（中央値）", fontsize=14, color=MUTED)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
fig.tight_layout()
fig.savefig(f"{img}/yaw5_drift.png", bbox_inches="tight")
plt.close(fig)

# 3. stale map: across passes vs within one pass --------------------------------------------
st = json.load(open(os.path.join(HERE, "stale_result.json")))
rows = [("同じ回の中\n（誤差）", st["within"], GREY), ("1 回目と\n2 回目", st["across"], BLUE)]
fig, ax = plt.subplots(figsize=(5.4, 3.0), dpi=220)
for yi, (label, vals, col) in enumerate(rows):
    v = np.array(list(vals.values())) * 100
    ax.plot([v.min(), v.max()], [yi, yi], color=col, lw=6, alpha=0.3, solid_capstyle="round")
    ax.plot(v, [yi] * len(v), "o", ms=12, color=col, mec="white", mew=1.5)
    ax.text((v.min() + v.max()) / 2, yi + 0.3, f"{v.min():.1f}〜{v.max():.1f}%", va="bottom", ha="center", fontsize=15, color=INK)
ax.set_yticks([0, 1]); ax.set_yticklabels([r[0] for r in rows], fontsize=15)
ax.set_ylim(-0.5, 1.75); ax.set_xlim(4, 8.5)
ax.set_xlabel("「違っていた」格子の割合 [%]", fontsize=14, color=MUTED)
ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0, labelcolor=INK)
fig.tight_layout()
fig.savefig(f"{img}/stale_split.png", bbox_inches="tight")
plt.close(fig)
print("ok")

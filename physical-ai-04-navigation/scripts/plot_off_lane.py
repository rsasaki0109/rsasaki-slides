"""Chart of drift_result.json: share of the route where the car would leave its room.

usage: plot_off_lane.py <drift_result.json> <out.png>
"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
rows = {name: [(int(k[:-1]), v["off_lane_pct"]) for k, v in r.items() if k != "ape_rmse_m"]
        for name, r in json.load(open(sys.argv[1])).items()}
series = [("imu", "IMU だけ", "#6a4ce2"), ("lidar_slam_yaw5", "取り付けが 5° ずれた lidar_slam", "#f47230"),
          ("lidar_slam", "lidar_slam（LiDAR＋IMU）", "#257de0")]
fig, ax = plt.subplots(figsize=(8, 4.6), dpi=200)
for key, label, c in series:
    x, y = zip(*rows[key])
    ax.plot(x, y, color=c, lw=2, marker="o", ms=5, label=label)
    ax.annotate(label, (x[-1], y[-1]), xytext=(6, 0), textcoords="offset points", va="center", fontsize=10, color="#191919")
ax.set_xscale("log")
ax.set_xticks([10, 25, 50, 100, 200, 400]); ax.set_xticklabels(["10", "25", "50", "100", "200", "400"])
ax.set_xlim(8, 1600)
ax.set_ylim(0, 100)
ax.set_xlabel("地図と見比べる間隔 (m)", color="#666666")
ax.set_ylabel("はみ出す地点の割合 (%)", color="#666666")
ax.grid(color="#e5e5e5", lw=0.8)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color("#e5e5e5")
ax.tick_params(colors="#666666")
ax.legend(frameon=False, loc="upper left", fontsize=10)
fig.tight_layout()
fig.savefig(sys.argv[2])

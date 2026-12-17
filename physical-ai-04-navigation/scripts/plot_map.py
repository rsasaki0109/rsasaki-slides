"""Top-down obstacle map of KITTI 05 with the driven route coloured by the room left."""
import sys

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import ListedColormap

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
map_npz, nscan_npy, lat_npz, out = sys.argv[1:5]
m = np.load(map_npz); occ = np.load(nscan_npy) >= 3; lat = np.load(lat_npz)
lo, res, route = m["lo"], float(m["res"]), m["route"]
fig, ax = plt.subplots(figsize=(8, 7), dpi=200)
ext = [lo[0], lo[0] + occ.shape[0] * res, lo[1], lo[1] + occ.shape[1] * res]
ax.imshow(occ.T, origin="lower", extent=ext, cmap=ListedColormap(["white", "#9c9c9c"]), interpolation="nearest")
p = route[lat["idx"]]
s = np.clip(lat["slack"], -1, 10)
bands = [(-9, 0.9, "#f47230", "余裕 0.9 m 未満（全体の 1 割）"), (0.9, 2.0, "#f2a600", "0.9–2 m"), (2.0, 99, "#257de0", "2 m 以上")]
for a, b, c, label in bands:
    k = (s >= a) & (s < b)
    ax.scatter(p[k, 0], p[k, 1], s=2.5, c=c, label=label, linewidths=0)
ax.set_aspect("equal")
ax.set_xlim(route[:, 0].min() - 30, route[:, 0].max() + 30)
ax.set_ylim(route[:, 1].min() - 30, route[:, 1].max() + 30)
ax.set_xticks([]); ax.set_yticks([])
for sp in ax.spines.values():
    sp.set_visible(False)
ax.plot([ax.get_xlim()[0] + 10, ax.get_xlim()[0] + 110], [ax.get_ylim()[0] + 10] * 2, color="#191919", lw=2)
ax.text(ax.get_xlim()[0] + 60, ax.get_ylim()[0] + 16, "100 m", ha="center", fontsize=10)
ax.legend(loc="upper right", frameon=False, markerscale=5, fontsize=10, title="車幅 1.8 m の車の左右の余裕", title_fontsize=10)
fig.tight_layout()
fig.savefig(out)

"""Figure: the simulated scene (left) and what the robot sees from its depth camera (right),
for one L-shaped object, with the rule-based grasp drawn on the point cloud.

usage: MUJOCO_GL=egl render_scene.py out.png
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mujoco
import numpy as np
from matplotlib import font_manager

import grasp_sim as gs

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"

rng = np.random.default_rng(7)
o = gs.random_object(rng, "lshape")
o["pos"] = np.array([0.0, 0.0]); o["yaw"] = 0.5
o["size"] = [0.012, 0.055, 0.02, 0.028]   # a clear L: long thin bar with a wide block on one end
m = gs.build_model(o)
d = mujoco.MjData(m)
gs.settle(m, d)
cloud = gs.capture(m, d, rng, depth_noise=0.002)
plan = gs.classical_grasp(cloud)
gx, gy, yaw, top = plan

# put the open gripper just above the planned grasp for the picture
d.qpos[7:11] = [gx, gy, top + 0.09, yaw]
d.qpos[11:13] = 0.042
mujoco.mj_forward(m, d)
m.vis.headlight.ambient[:] = 0.45
m.vis.headlight.diffuse[:] = 0.6
for g in range(m.ngeom):
    body = m.body(m.geom_bodyid[g]).name
    m.geom_rgba[g] = {"world": [0.93, 0.93, 0.93, 1], "obj": [0.15, 0.49, 0.88, 1]}.get(body, [0.96, 0.45, 0.19, 1])
r = mujoco.Renderer(m, 480, 640)
cam = mujoco.MjvCamera()
cam.lookat[:] = [0, 0, 0.04]
cam.distance, cam.azimuth, cam.elevation = 0.38, 115, -40
r.update_scene(d, cam)
rgb = r.render()

fig, (a0, a1) = plt.subplots(1, 2, figsize=(11, 4.4), dpi=200, gridspec_kw=dict(width_ratios=[1.25, 1]))
a0.imshow(rgb); a0.axis("off")
a0.set_title("シミュレーション（MuJoCo）", fontsize=12, color="#191919")
sc = a1.scatter(cloud[:, 0] * 100, cloud[:, 1] * 100, c=cloud[:, 2] * 100, s=6, cmap="Blues", vmin=0, vmax=max(5, top * 100))
# true footprint of the object (two boxes)
bw, bl, bh, blk = o["size"]
R = np.array([[np.cos(o["yaw"]), -np.sin(o["yaw"])], [np.sin(o["yaw"]), np.cos(o["yaw"])]])
ctr = d.body("obj").xpos[:2]
for cx, cy, hx, hy in [(0, 0, bw, bl), (blk - bw, bl - blk, blk, blk)]:
    corners = np.array([[-hx, -hy], [hx, -hy], [hx, hy], [-hx, hy], [-hx, -hy]]) + [cx, cy]
    q = corners @ R.T + ctr
    a1.plot(q[:, 0] * 100, q[:, 1] * 100, color="#666666", lw=1, ls="--")
# fingers of the planned grasp
c = np.array([-np.sin(yaw), np.cos(yaw)]); a = np.array([np.cos(yaw), np.sin(yaw)])
for sgn in (1, -1):
    f = np.array([gx, gy]) + c * sgn * 0.047
    q = np.array([f + a * 0.01 + c * 0.005, f - a * 0.01 + c * 0.005, f - a * 0.01 - c * 0.005, f + a * 0.01 - c * 0.005, f + a * 0.01 + c * 0.005])
    a1.fill(q[:, 0] * 100, q[:, 1] * 100, color="#f47230")
a1.plot(gx * 100, gy * 100, marker="+", color="#f47230", ms=12, mew=2)
a1.annotate("カメラ側", xy=(0.5, 0.02), xycoords="axes fraction", ha="center", fontsize=10, color="#666666")
a1.set_aspect("equal")
a1.set_xlim(gx * 100 - 8, gx * 100 + 8); a1.set_ylim(gy * 100 - 8, gy * 100 + 8)
a1.set_xlabel("cm", color="#666666"); a1.tick_params(colors="#666666", labelsize=8)
for s in a1.spines.values():
    s.set_color("#e5e5e5")
a1.set_title("ロボットに見えている点（真上から）", fontsize=12, color="#191919")
cb = fig.colorbar(sc, ax=a1, fraction=0.04, pad=0.02); cb.set_label("高さ (cm)", color="#666666", fontsize=9)
cb.ax.tick_params(labelsize=8, colors="#666666"); cb.outline.set_visible(False)
fig.tight_layout()
fig.savefig(sys.argv[1])
print("plan", plan, "object centre", ctr)

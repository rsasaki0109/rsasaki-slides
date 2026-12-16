"""Figure: the six object shapes on the table, rendered in MuJoCo (random sizes as in the experiments),
with the open gripper above the box for scale.

usage: MUJOCO_GL=egl render_shapes.py out.png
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
FAM = [("box", "箱"), ("cylinder", "円柱"), ("sphere", "球"), ("capsule", "寝かせたカプセル"), ("ellipsoid", "楕円体"), ("lshape", "L 字")]
frames = []
for k, (fam, _) in enumerate(FAM):
    rng = np.random.default_rng(200000 + 3 + k)   # seeds of the perception trials
    o = gs.random_object(rng, fam)
    o["pos"] = np.array([0.0, 0.0])
    m = gs.build_model(o)
    d = mujoco.MjData(m)
    gs.settle(m, d)
    top = 2 * gs.object_xml(o)[0]
    d.qpos[7:11] = [0, 0, top + 0.11, o["yaw"]]   # open hand 5 cm above the object, for scale
    d.qpos[11:13] = 0.042
    mujoco.mj_forward(m, d)
    m.vis.headlight.ambient[:] = 0.6
    m.vis.headlight.diffuse[:] = 0.6
    for g in range(m.ngeom):
        body = m.body(m.geom_bodyid[g]).name
        m.geom_rgba[g] = {"world": [0.93, 0.93, 0.93, 1], "obj": [0.15, 0.49, 0.88, 1]}.get(body, [0.96, 0.45, 0.19, 1])
    r = mujoco.Renderer(m, 360, 400)
    cam = mujoco.MjvCamera()
    cam.lookat[:] = [0, 0, 0.07]
    cam.distance, cam.azimuth, cam.elevation = 0.36, 115, -42
    r.update_scene(d, cam)
    frames.append(r.render())
    print(fam, o["size"], "mass %.2f mu %.2f" % (o["mass"], o["mu"]))
fig, axs = plt.subplots(2, 3, figsize=(7.6, 5.4), dpi=200)
for a, f, (fam, lab) in zip(axs.ravel(), frames, FAM):
    a.imshow(f); a.set_xticks([]); a.set_yticks([])
    for s in a.spines.values():
        s.set_visible(False)
    a.set_title(lab, fontsize=19, color="#222222", pad=4)
fig.text(0.015, 0.73, "学習に使う形", fontsize=17, color="#257de0", rotation=90, va="center")
fig.text(0.015, 0.27, "初めて見る形", fontsize=17, color="#f47230", rotation=90, va="center")
fig.tight_layout(rect=(0.04, 0, 1, 1), h_pad=0.6, w_pad=0.4)
fig.savefig(sys.argv[1], bbox_inches="tight")

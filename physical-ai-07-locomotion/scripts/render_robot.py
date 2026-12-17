"""Picture of the robot walking with the hand-designed trot on bumpy ground.

usage: MUJOCO_GL=egl render_robot.py out.png
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mujoco
import numpy as np

from quadruped import Quadruped, TrotGait

env = Quadruped(cond=dict(rough_cm=3))
obs, _ = env.reset(seed=3)
gait = TrotGait(3.0, 0.15, 0.4, 0.0, 0.0)
m, d = env.m, env.d
m.vis.headlight.ambient[:] = 0.45
m.vis.headlight.diffuse[:] = 0.6
for g in range(m.ngeom):
    m.geom_rgba[g] = [0.85, 0.85, 0.85, 1] if g in (env.floor, env.plane) else [0.15, 0.49, 0.88, 1] if m.geom_bodyid[g] == 1 else [0.96, 0.45, 0.19, 1]
m.geom_rgba[env.plane, 3] = 0  # hide the flat plane under the bumps
r = mujoco.Renderer(m, 480, 640)
cam = mujoco.MjvCamera()
frames = []
for k in range(200):
    obs, *_ = env.step(gait(obs))
    if k in (60, 66, 72):
        cam.lookat[:] = d.qpos[:3] + [0, 0, -0.08]
        cam.distance, cam.azimuth, cam.elevation = 0.9, 140, -20
        r.update_scene(d, cam)
        frames.append(r.render())
fig, axs = plt.subplots(1, 3, figsize=(12, 3.4), dpi=200)
for a, f in zip(axs, frames):
    a.imshow(f[60:420, 40:600]); a.axis("off")
fig.tight_layout(pad=0.3)
fig.savefig(sys.argv[1])

"""Re-run single evaluation episodes (same seeds and settings as evaluate.py) and record what the
robot did at every control step: time, forward position, height, body tilt, foot contacts.
Also renders frames of the bumpy-ground runs for the filmstrip.

usage: MUJOCO_GL=egl record_rollouts.py <flat_policy_dir> <random_policy_dir> eval_result.json rollouts.npz
"""
import json
import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "1")
import mujoco
import numpy as np

from evaluate import CONDS, PPOPolicy
from quadruped import Quadruped, TrotGait

hand = json.load(open(sys.argv[3]))["hand_params"]
pol = {"hand": lambda: TrotGait(*hand), "rl_flat": (lambda p=PPOPolicy(sys.argv[1]): p),
       "rl_random": (lambda p=PPOPolicy(sys.argv[2]): p)}
SEED = 7000
RUNS = [(c, k) for k in ("平地", "上り坂 8°", "でこぼこ 6 cm") for c in pol] + [("rl_flat", "遅れ 0.04 秒"), ("hand", "遅れ 0.04 秒"), ("rl_random", "遅れ 0.04 秒")]


def episode(ctrl, cname, render_at=(), cam_cfg=None):
    env = Quadruped(cond=dict(CONDS[cname]) or {"slope_deg": 0.0})
    obs, _ = env.reset(seed=SEED)
    p = pol[ctrl]()
    if hasattr(p, "reset"):
        p.reset()
    m, d = env.m, env.d
    frames, rows = {}, []
    if render_at:
        m.vis.headlight.ambient[:] = 0.45
        m.vis.headlight.diffuse[:] = 0.6
        for g in range(m.ngeom):
            m.geom_rgba[g] = [0.85, 0.85, 0.85, 1] if g in (env.floor, env.plane) else [0.15, 0.49, 0.88, 1] if m.geom_bodyid[g] == 1 else [0.96, 0.45, 0.19, 1]
        if CONDS[cname].get("rough_cm"):
            m.geom_rgba[env.plane, 3] = 0
        r = mujoco.Renderer(m, 360, 480)
        cam = mujoco.MjvCamera()
    k, done = 0, False
    while not done:
        obs, _, term, trunc, info = env.step(p(obs))
        done = term or trunc
        k += 1
        R = d.xmat[1].reshape(3, 3)
        rows.append([env.t, d.qpos[0], d.qpos[2], np.degrees(np.arccos(np.clip(R[2, 2], -1, 1))), *env.foot_contacts()])
        if render_at and (k in render_at or done):
            cam.lookat[:] = d.qpos[:3] + [0, 0, -0.08]
            cam.distance, cam.azimuth, cam.elevation = 0.9, 140, -20
            r.update_scene(d, cam)
            frames[k] = r.render()
    return np.array(rows), frames, info["fell"]


out = {}
for ctrl, cname in RUNS:
    rows, _, fell = episode(ctrl, cname)
    key = f"{ctrl}|{cname}"
    out[key] = rows
    print(key, "fell" if fell else "ok", f"{rows[-1, 0]:.1f}s x {rows[-1, 1]:.2f} m", flush=True)
# filmstrip on 6 cm bumps: 1 s, shortly before the fall (or 10 s), and the last step (fall or 20 s)
for ctrl in pol:
    rows = out[f"{ctrl}|でこぼこ 6 cm"]
    K = len(rows)
    _, frames, fell = episode(ctrl, "でこぼこ 6 cm", render_at=(50, K - 15 if K < 1000 else 500))
    for k, f in frames.items():
        out[f"frame|{ctrl}|{k}"] = f
np.savez_compressed(sys.argv[4], **out)

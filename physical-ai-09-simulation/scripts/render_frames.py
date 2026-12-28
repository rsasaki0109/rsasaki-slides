"""Rendered frames: #7's walking controllers in the changed simulators of sim_gap.py (same env code,
same first evaluation seed 9000). Each row is checked against sim_gap_result<training>.json (fell / distance).

usage: MUJOCO_GL=egl render_frames.py <#7 scripts dir> <out.png>
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

S7, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], S7]
sys.path.insert(0, HERE)
import sim_gap  # noqa: E402  (reads the #7 dir from sys.argv[1])
import mujoco  # noqa: E402

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
INK, MUTED = "#222222", "#666666"
FELL, STOOD, WALK = "#f47230", "#b07d00", "#00a383"
SEED = 9000
# (controller, which of #7's trainings, change, label)
ROWS = [("hand", "0", "そのまま", "人が設計した歩き方\nそのまま"),
        ("hand", "0", "関節の摩擦なし", "人が設計した歩き方\n関節の摩擦なし"),
        ("rl_flat", "0", "センサが 0.02 秒遅れ", "学習（平地だけ）1 回目\nセンサが 0.02 秒遅れ"),
        ("rl_random", "1", "モーターが柔らかい (kp 半分)", "学習（色々な条件）2 回目\nモーターが柔らかい")]
NCOL = 3   # frames evenly spaced from the start to the end of the episode (20 s, or the fall)



def run(ctrl, training, change):
    sim_gap.SEED = training
    sim_gap.init()
    saved = json.load(open(os.path.join(HERE, f"sim_gap_result{training}.json")))
    ref = [x for x in saved if x["controller"] == ctrl and x["change"] == change and x["seed"] == SEED][0]
    times = list(np.round(np.linspace(0, ref["seconds"] - 0.02, NCOL) / 0.02) * 0.02)
    env = sim_gap.make_env(sim_gap.CHANGES[change])
    pol = sim_gap.POL[ctrl]()
    m, d = env.m, env.d
    obs, _ = env.reset(seed=SEED)
    if hasattr(pol, "reset"):
        pol.reset()
    for g in range(m.ngeom):
        m.geom_rgba[g] = [0.88, 0.88, 0.88, 1] if g == env.plane else [0.15, 0.49, 0.88, 1] if m.geom_bodyid[g] == 1 else [0.96, 0.45, 0.19, 1]
    m.geom_rgba[env.floor, 3] = 0
    m.geom_size[env.plane, :2] = 50   # drawing only (a plane collides everywhere); the result check below still holds
    m.vis.headlight.ambient[:] = 0.45
    m.vis.headlight.diffuse[:] = 0.6
    r = mujoco.Renderer(m, 360, 480)
    cam = mujoco.MjvCamera()
    cam.distance, cam.azimuth, cam.elevation = 0.95, 130, -28

    def snap():
        cam.lookat[:] = [d.qpos[0], d.qpos[1], 0.1]
        r.update_scene(d, cam)
        return r.render().copy()

    frames = {}
    done = False
    info = {}
    while not done:
        for tt in times:
            if tt not in frames and env.t >= tt - 1e-9:
                frames[tt] = (env.t, snap())
        obs, _, term, trunc, info = env.step(pol(obs))
        done = term or trunc
    r.close()
    res = dict(fell=info["fell"], distance=info["x"], seconds=env.t)
    assert ref["fell"] == res["fell"] and abs(ref["distance"] - res["distance"]) < 1e-6, (ref, res)
    return [frames[t] for t in times], res


fig = plt.figure(figsize=(13, 4.5), dpi=200)
outer = fig.add_gridspec(2, 2, wspace=0.06, hspace=0.38)
for i, (ctrl, training, change, label) in enumerate(ROWS):
    frames, res = run(ctrl, training, change)
    print(ctrl, training, change, res, flush=True)
    if res["fell"]:
        verdict, col = f"{res['seconds']:.1f} 秒で転倒", FELL
    elif res["distance"] / res["seconds"] < 0.1:
        verdict, col = f"20 秒で {res['distance']:.1f} m（止まる）", STOOD
    else:
        verdict, col = f"20 秒で {res['distance']:.1f} m 前進", WALK
    inner = outer[i // 2, i % 2].subgridspec(1, NCOL, wspace=0.04)
    for j, (tt, f) in enumerate(frames):
        ax = fig.add_subplot(inner[0, j])
        ax.imshow(f[40:330, 30:450])
        ax.text(0.04, 0.07, f"{tt:.1f} 秒", transform=ax.transAxes, fontsize=12, color=INK,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_color("#dddddd")
        if j == 0:
            top, bottom = label.split("\n")
            ax.text(0.0, 1.24, top, transform=ax.transAxes, fontsize=15, color=INK, va="bottom")
            ax.text(0.0, 1.04, "設定：" + bottom, transform=ax.transAxes, fontsize=14, color=MUTED, va="bottom")
        if j == NCOL - 1:
            ax.text(1.0, 1.04, verdict, transform=ax.transAxes, fontsize=15, color=col, va="bottom", ha="right")
fig.savefig(OUT, bbox_inches="tight")
print("ok")

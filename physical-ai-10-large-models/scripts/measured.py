"""The classical answers from what a depth camera measures, not from the scene's true values.

Renders a depth image of every scene of scenes.npz, turns each object's pixels into 3D points
(with 5 mm depth noise) and answers
  left/right, near/far   from the median x / y of the points
  size                   from the extents of the points (width x depth x height above the table)
  colour                 from the object's median pixel colour, with one hand-written rule per
                         colour name (a person has to write down what "red" looks like)
The object masks are the true ones, as for CLIP in pick.py. With the CLIP scores of pick.py it
also combines both: place, size and colour words -> rules, shape words -> CLIP, colour+shape ->
the colour rule narrows the objects down, CLIP's score for the shape words picks among them.

usage: MUJOCO_GL=egl measured.py <scenes.npz> <pick.json> <out.json>
"""
import colorsys
import json
import sys

import mujoco
import numpy as np

from pick_geometry import geometry
from scenes import COLOURS, H, W, geom

NOISE = 0.005


def points(objs, mask, rng):
    bodies = ""
    for i, o in enumerate(objs):
        z, g = geom(o["shape"], o["size"], COLOURS[o["colour"]])
        bodies += f'<body pos="{o["x"]} {o["y"]} {z}" euler="0 0 {np.rad2deg(o["yaw"])}">{g}</body>'
    m = mujoco.MjModel.from_xml_string(f'<mujoco><worldbody><geom type="plane" size="1 1 0.01"/>{bodies}</worldbody></mujoco>')
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    r = mujoco.Renderer(m, H, W)
    cam = mujoco.MjvCamera()
    cam.distance, cam.azimuth, cam.elevation = 0.62, 90, -45
    r.update_scene(d, cam)
    r.enable_depth_rendering()
    dep = r.render() + rng.normal(0, NOISE, (H, W))
    r.close()
    f = H / 2 / np.tan(np.deg2rad(m.vis.global_.fovy) / 2)
    v, u = np.mgrid[:H, :W]
    s = np.sqrt(0.5)
    pos, fwd, right, up = np.array([0, -0.62 * s, 0.62 * s]), np.array([0, s, -s]), np.array([1.0, 0, 0]), np.array([0, s, s])
    P = pos + dep[..., None] * (fwd + ((u + 0.5 - W / 2) / f)[..., None] * right - ((v + 0.5 - H / 2) / f)[..., None] * up)
    return [P[mask == i] for i in range(4)]


def colour_name(rgb):
    h, s, v = colorsys.rgb_to_hsv(*(rgb / 255))
    h *= 360
    if s < 0.25:
        return "white"
    return "red" if h < 25 or h > 330 else "yellow" if h < 75 else "green" if h < 170 else "blue"


if __name__ == "__main__":
    D = np.load(sys.argv[1])
    RGB, MASK = D["rgb"], D["mask"]
    rng = np.random.default_rng(0)
    res, both, err = [], [], []
    clip = {(r["scene"], r["text"]): r for r in json.load(open(sys.argv[2]))["results"]}
    for k, sc in enumerate(json.loads(str(D["scenes"]))):
        pts = points(sc["objs"], MASK[k], rng)
        meas = []
        for p, o in zip(pts, sc["objs"]):
            lo, hi = np.percentile(p, 5, axis=0), np.percentile(p, 95, axis=0)
            meas.append(dict(x=float(np.median(p[:, 0])), y=float(np.median(p[:, 1])), vol=float((hi[0] - lo[0]) * (hi[1] - lo[1]) * hi[2])))
            err.append(np.hypot(meas[-1]["x"] - o["x"], meas[-1]["y"] - o["y"]))
        cols = [colour_name(np.median(RGB[k][MASK[k] == i], axis=0)) for i in range(4)]
        for qt, text, tgt in sc["queries"]:
            if qt in ("shape", "colour+shape"):
                sc_ = np.array(clip[k, text]["scores"])
                if qt == "colour+shape":
                    fits = np.array([c == text.split()[1] for c in cols])
                    if fits.any():
                        sc_[~fits] = -np.inf
                both.append(dict(scene=k, type=qt, text=text, target=tgt, pred=int(np.argmax(sc_))))
            if qt == "colour":
                hit = [i for i in range(4) if cols[i] == text.split()[1]]
                res.append(dict(scene=k, type=qt, text=text, target=tgt, pred=hit[0] if len(hit) == 1 else -1))
            elif qt in ("left/right", "near/far", "size"):
                res.append(dict(scene=k, type=qt, text=text, target=tgt, pred=geometry(meas, text)))
    print(f"object position error: median {1000 * np.median(err):.1f} mm, 95% {1000 * np.percentile(err, 95):.1f} mm")
    summary = {}
    for t in ("colour", "left/right", "near/far", "size"):
        q = [r["pred"] == r["target"] for r in res if r["type"] == t]
        summary[t] = dict(n=len(q), measured=float(np.mean(q)))
        print(f"{t:11s} {sum(q)}/{len(q)} = {100 * np.mean(q):.1f}%")
    combined = {t: v["measured"] for t, v in summary.items()}
    for t in ("shape", "colour+shape"):
        combined[t] = float(np.mean([r["pred"] == r["target"] for r in both if r["type"] == t]))
        print(f"{t:12s} rules + CLIP {100 * combined[t]:.1f}%")
    json.dump(dict(summary=summary, combined=combined, results=res, results_with_clip=both), open(sys.argv[3], "w"), indent=0)

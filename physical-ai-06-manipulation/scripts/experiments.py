"""Grasping experiments (see grasp_sim.py). Writes one JSON with every trial.

usage: experiments.py out.json
"""
import json
import multiprocessing as mp
import os
import sys
import time

os.environ.setdefault("OMP_NUM_THREADS", "1")  # forked workers + OpenMP threads deadlock

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

import grasp_sim as gs

SEEN = ["box", "cylinder", "sphere"]
UNSEEN = ["capsule", "ellipsoid", "lshape"]
N_EVAL = 150


def true_grasp(o, offset):
    """Grasp at the true object centre, closing across the narrow side, shifted by `offset`
    metres along the closing axis."""
    yaw_o = o["yaw"]
    if o["family"] == "box" and o["size"][0] < o["size"][1]:
        yaw = yaw_o - np.pi / 2
        half = o["size"][0]
    elif o["family"] == "box":
        yaw, half = yaw_o, o["size"][1]
    else:
        yaw, half = yaw_o, o["size"][0]
    c = np.array([-np.sin(yaw), np.cos(yaw)])

    def fn(cloud):
        x, y = np.asarray(o["pos"]) + c * offset
        return x, y, yaw, float(np.percentile(cloud[:, 2], 95))
    return fn, half


def job(args):
    kind, cond, family, seed = args
    rng = np.random.default_rng(seed)
    o = gs.random_object(rng, family)
    out = dict(kind=kind, cond=cond, family=family, seed=seed, mu=o["mu"], mass=o["mass"])
    if kind == "tolerance":
        if family == "box":
            o["size"][1] = max(o["size"][1], o["size"][0] + 0.005)   # a clear narrow side
        fn, half = true_grasp(o, cond * (1 if rng.random() < 0.5 else -1))
        ok, plan, _ = gs.trial(o, fn, rng)
        out.update(success=ok, offset=cond, clearance=0.042 - half)
    elif kind == "perception":
        name, val = cond
        kw = {"noise": dict(depth_noise=val), "scale": dict(depth_scale=val),
              "calib": dict(calib_offset=(val * np.cos(a := rng.uniform(0, 2 * np.pi)), val * np.sin(a), 0.0)),
              "none": {}}[name]
        ok, plan, true_xy = gs.trial(o, gs.classical_grasp, rng, **kw)
        out.update(success=ok, centre_err=None if plan is None else float(np.hypot(*(np.array(plan[:2]) - true_xy))))
    elif kind == "physics":
        o["grip"] = cond
        ok, plan, _ = gs.trial(o, gs.classical_grasp, rng)
        out.update(success=ok, grip=cond)
    elif kind == "train":
        # one random candidate grasp per scene, labelled by trying it
        m = gs.build_model(o)
        d = gs.mujoco.MjData(m)
        gs.settle(m, d)
        cloud = gs.capture(m, d, rng, depth_noise=0.002)
        if len(cloud) < 10:
            return None
        g = gs.candidates(cloud, rng, n=1, grid=False)[0]
        ok = gs.execute(m, d, *g, float(np.percentile(cloud[:, 2], 95)))
        out.update(success=ok, x=gs.grasp_features(cloud, *g).tolist())
    return out


MODEL = None


def eval_learned(args):
    family, seed, noise = args
    rng = np.random.default_rng(seed)
    o = gs.random_object(rng, family)
    ok, plan, _ = gs.trial(o, gs.learned_grasp_fn(MODEL), rng, depth_noise=noise)
    ok_c, _, _ = gs.trial(o, gs.classical_grasp, np.random.default_rng(seed), depth_noise=noise)
    return dict(family=family, seed=seed, noise=noise, learned=ok, classical=ok_c)


def init_model(model):
    global MODEL
    MODEL = model


def cached(path, fn):
    if os.path.exists(path):
        return json.load(open(path))
    r = fn()
    json.dump(r, open(path, "w"))
    return r


def run_experiments():
    jobs = []
    for off in [0, 0.005, 0.01, 0.015, 0.02, 0.025, 0.03, 0.035, 0.04]:
        for fam in ["box", "cylinder"]:
            jobs += [("tolerance", off, fam, 100000 + 1000 * int(off * 1000) + k + (0 if fam == "box" else 500)) for k in range(N_EVAL)]
    conds = [("none", 0)] + [("noise", v) for v in (0.002, 0.005, 0.01, 0.02)] + \
            [("scale", v) for v in (-0.1, -0.05, 0.05, 0.1)] + [("calib", v) for v in (0.005, 0.01, 0.02, 0.03)]
    for ci, c in enumerate(conds):
        for fi, fam in enumerate(SEEN + UNSEEN):
            jobs += [("perception", c, fam, 200000 + k) for k in range(N_EVAL)]
    for g in (2.0, 5.0, 15.0):
        for fam in SEEN:
            jobs += [("physics", g, fam, 300000 + k) for k in range(N_EVAL)]
    with mp.get_context("spawn").Pool(4) as pool:
        return pool.map(job, jobs, chunksize=20)


def run_training_data():
    # learned grasp scorer: training data from seen shapes only
    train_jobs = [("train", None, SEEN[k % 3], 400000 + k) for k in range(30000)]
    with mp.get_context("spawn").Pool(4) as pool:
        return [r for r in pool.map(job, train_jobs, chunksize=50) if r is not None]


def main():
    out = {}
    t0 = time.time()
    stem = sys.argv[1].rsplit(".", 1)[0]
    out["trials"] = cached(stem + "_trials.json", run_experiments)
    print("experiments done", time.time() - t0, flush=True)
    tr = cached(stem + "_train.json", run_training_data)
    X = np.array([r["x"] for r in tr]); y = np.array([r["success"] for r in tr])
    print("train set", len(y), "positive rate", y.mean(), time.time() - t0, flush=True)
    out["train_positive_rate"] = float(y.mean())
    out["learned"] = []
    for n in (1000, 3000, 10000, len(y)):
        model = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.1, random_state=0).fit(X[:n], y[:n])
        ev = [(fam, 500000 + k, noise) for fam in SEEN + UNSEEN for k in range(N_EVAL) for noise in (0.002, 0.01)]
        with mp.get_context("spawn").Pool(4, initializer=init_model, initargs=(model,)) as pool:
            r = pool.map(eval_learned, ev, chunksize=20)
        for x in r:
            x["n_train"] = n
        out["learned"] += r
        print("learned", n, time.time() - t0, flush=True)
    json.dump(out, open(sys.argv[1], "w"))


if __name__ == "__main__":
    main()

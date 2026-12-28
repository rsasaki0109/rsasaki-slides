"""Kalman filter (EKF) fusion of a poor GPS with wheel speed + gyro, on a real drive.

Truth: KITTI raw 2011_09_30 drive 0018 (= odometry seq 05) OXTS RTK-GPS/IMU, 10 Hz.
Simulated sensors (seeded):
  GPS   1 Hz, position + N(0, 3 m) per axis, no fix in two outages (60-90 s, 150-210 s)
  speed 10 Hz, forward speed x 1.02 (scale error) + N(0, 0.1 m/s)
  gyro  10 Hz, yaw rate + 0.002 rad/s bias (~7 deg/min, a cheap MEMS gyro) + N(0, 0.01 rad/s)
Methods:
  gps_only  last GPS fix held until the next one
  dead_reck speed + gyro integrated from the true start, no GPS
  ekf3      state (x, y, heading); predict with speed+gyro, update with GPS
  ekf5      + speed scale and gyro bias as states (the filter learns its sensors),
            process noise from the sensor spec (0.01 m, 0.001 rad per step)
  ekf5_tuned same, process noise raised to 0.05 m, 0.003 rad per step (picked by
            hand on this drive so the 95% region holds ~90-95% of the errors;
            the real car slips and tilts, which the model does not have)
Output: kf_result.json (per seed metrics + one trace for plotting)

usage: kf.py <oxts dir> <out.json> [n_seeds]
  OUTAGES="25-40,50-80" changes when the GPS is lost (seconds). A 100 Hz oxts folder (KITTI
  "extract" data) is thinned to 10 Hz.
"""
import datetime
import glob
import json
import os
import sys

import numpy as np

oxts, out = sys.argv[1:3]
N_SEEDS = int(sys.argv[3]) if len(sys.argv) > 3 else 100
OUTAGES = [tuple(float(v) for v in o.split("-")) for o in os.environ.get("OUTAGES", "60-90,150-210").split(",")]
GPS_SIGMA = 3.0

rows = np.array([np.loadtxt(f) for f in sorted(glob.glob(os.path.join(oxts, "data", "*.txt")))])
stamp = np.array([datetime.datetime.strptime(l.strip()[:26], "%Y-%m-%d %H:%M:%S.%f").timestamp()
                  for l in open(os.path.join(oxts, "timestamps.txt")) if l.strip()])
if len(stamp) == len(rows) and np.median(np.diff(stamp)) < 0.05:   # 100 Hz -> the row nearest to each 0.1 s
    grid = np.arange(stamp[0], stamp[-1], 0.1)
    rows = rows[np.abs(stamp[None] - grid[:, None]).argmin(1)]
lat, lon, yaw = rows[:, 0], rows[:, 1], rows[:, 5]
vf, wz = rows[:, 8], rows[:, 19]
R_E = 6378137.0
scale = np.cos(np.deg2rad(lat[0]))
x = scale * R_E * np.deg2rad(lon - lon[0])
y = scale * R_E * np.log(np.tan(np.pi / 4 + np.deg2rad(lat) / 2)) - scale * R_E * np.log(np.tan(np.pi / 4 + np.deg2rad(lat[0]) / 2))
truth = np.stack([x, y], 1)
n = len(rows)
dt = 0.1
t = np.arange(n) * dt


def in_outage(tt):
    return any(a <= tt < b for a, b in OUTAGES)


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def first_of(gps):
    return min(gps) + 50


def ekf(gps, v_meas, w_meas, first, with_bias, qp=0.01, qh=0.001):
    """Start: position from a GPS fix, heading from the direction between two fixes
    5 s apart (the usual way to initialise; the car is moving)."""
    m = 5 if with_bias else 3
    prev = gps[first - 50]
    d = gps[first] - prev
    s = np.zeros(m); s[:2] = gps[first]; s[2] = np.arctan2(d[1], d[0])
    head_sd = min(np.pi, 2 * GPS_SIGMA / max(np.linalg.norm(d), 1e-3))
    if with_bias:
        s[3] = 1.0  # speed scale
    P = np.diag([GPS_SIGMA ** 2, GPS_SIGMA ** 2, head_sd ** 2, 0.05 ** 2, 0.01 ** 2][:m])
    # process noise per 0.1 s step: speed noise / gyro noise from the sensor spec;
    # the 3-state filter has no other way to admit scale/bias error than a larger Q
    if with_bias:
        Q = np.diag([qp ** 2, qp ** 2, qh ** 2, 1e-6 ** 2, 1e-6 ** 2])
    else:
        Q = np.diag([0.05 ** 2, 0.05 ** 2, 0.02 ** 2])
    Rm = np.eye(2) * GPS_SIGMA ** 2
    H = np.zeros((2, m)); H[0, 0] = H[1, 1] = 1
    est = np.full((n, 2), np.nan); sig = np.full(n, np.nan); nees = np.full(n, np.nan)
    for k in range(first, n):
        if k in gps and k != first:
            S = H @ P @ H.T + Rm
            K = P @ H.T @ np.linalg.inv(S)
            s = s + K @ (gps[k] - s[:2]); s[2] = wrap(s[2])
            P = (np.eye(m) - K @ H) @ P
        est[k] = s[:2]
        sig[k] = np.sqrt(np.trace(P[:2, :2]) / 2)
        e = truth[k] - s[:2]
        nees[k] = e @ np.linalg.inv(P[:2, :2]) @ e
        c, si = np.cos(s[2]), np.sin(s[2])
        if with_bias:
            v = v_meas[k] / s[3]; w = w_meas[k] - s[4]
            F = np.eye(5)
            F[0, 2] = -v * si * dt; F[1, 2] = v * c * dt
            F[0, 3] = -v / s[3] * c * dt; F[1, 3] = -v / s[3] * si * dt
            F[2, 4] = -dt
            s = s + np.array([v * c * dt, v * si * dt, w * dt, 0, 0])
        else:
            v = v_meas[k]; w = w_meas[k]
            F = np.array([[1, 0, -v * si * dt], [0, 1, v * c * dt], [0, 0, 1]])
            s = s + np.array([v * c * dt, v * si * dt, w * dt])
        P = F @ P @ F.T + Q
    return est, sig, nees


def run(seed):
    rng = np.random.default_rng(seed)
    v_meas = vf * 1.02 + rng.normal(0, 0.1, n)
    w_meas = wz + 0.002 + rng.normal(0, 0.01, n)
    gps = {}
    for k in range(0, n, 10):
        if not in_outage(t[k]):
            gps[k] = truth[k] + rng.normal(0, GPS_SIGMA, 2)

    # GPS only
    held = np.zeros((n, 2)); last = truth[0].copy()
    for k in range(n):
        if k in gps:
            last = gps[k]
        held[k] = last

    # dead reckoning
    dr = np.zeros((n, 2)); s = np.array([x[0], y[0], yaw[0]])
    for k in range(n):
        dr[k] = s[:2]
        s = s + np.array([v_meas[k] * np.cos(s[2]) * dt, v_meas[k] * np.sin(s[2]) * dt, w_meas[k] * dt])

    est3, sig3, nees3 = ekf(gps, v_meas, w_meas, first_of(gps), False)
    est5, sig5, nees5 = ekf(gps, v_meas, w_meas, first_of(gps), True)
    est5t, sig5t, nees5t = ekf(gps, v_meas, w_meas, first_of(gps), True, 0.05, 0.003)
    first = first_of(gps)
    res = {}
    valid = np.arange(n) >= first + 100  # after 10 s of convergence
    out_mask = np.array([in_outage(tt) for tt in t]) & valid
    ok_mask = ~out_mask & valid
    for name, tr in [("gps_only", held), ("dead_reck", dr), ("ekf3", est3), ("ekf5", est5), ("ekf5_tuned", est5t)]:
        err = np.linalg.norm(tr - truth, axis=1)
        res[name] = dict(rmse=float(np.sqrt(np.mean(err[valid] ** 2))),
                         rmse_gps_on=float(np.sqrt(np.mean(err[ok_mask] ** 2))),
                         max_outage=float(err[out_mask].max()),
                         p95=float(np.percentile(err[valid], 95)),
                         final=float(err[-1]))
    res["ekf3"]["inside_95"] = float(np.mean(nees3[valid] < 5.991))
    res["ekf5"]["inside_95"] = float(np.mean(nees5[valid] < 5.991))
    res["ekf5_tuned"]["inside_95"] = float(np.mean(nees5t[valid] < 5.991))
    trace = dict(t=t.tolist(), gps_only=np.linalg.norm(held - truth, axis=1).tolist(),
                 dead_reck=np.linalg.norm(dr - truth, axis=1).tolist(),
                 ekf3=np.linalg.norm(est3 - truth, axis=1).tolist(), ekf3_sigma=sig3.tolist(),
                 ekf5=np.linalg.norm(est5 - truth, axis=1).tolist(), ekf5_sigma=sig5.tolist(),
                 ekf5_tuned=np.linalg.norm(est5t - truth, axis=1).tolist(), ekf5_tuned_sigma=sig5t.tolist())
    return res, trace


all_res = []
for sd in range(N_SEEDS):
    r, tr = run(sd)
    all_res.append(r)
    if sd == 0:
        trace0 = tr
summary = {}
for m in ["gps_only", "dead_reck", "ekf3", "ekf5", "ekf5_tuned"]:
    summary[m] = {k: float(np.median([r[m][k] for r in all_res])) for k in all_res[0][m]}
print("route length %.0f m, duration %.0f s" % (np.sum(np.linalg.norm(np.diff(truth, axis=0), axis=1)), t[-1]))
for m, v in summary.items():
    print(m, {k: round(x_, 3) for k, x_ in v.items()})
json.dump(dict(summary=summary, outages=OUTAGES, trace=trace0), open(out, "w"))

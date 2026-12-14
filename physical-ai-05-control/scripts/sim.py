"""Path tracking on the KITTI 05 route: PID vs pure pursuit vs MPC, with a steering
actuator that responds late.

Vehicle: kinematic bicycle (wheelbase 2.7 m). Steering: dead time d, then first-order
lag tau = 0.1 s, rate limit 0.6 rad/s, |delta| <= 0.6 rad. Speed follows the recorded
speed of the KITTI drive (times a factor); only steering is controlled. Control 20 Hz,
simulation 100 Hz.

usage: sim.py poses_05.txt oxts_timestamps.txt <out.json>
"""
import datetime as dt
import itertools
import json
import sys
import time

import numpy as np
import osqp
import scipy.sparse as sp
from scipy.ndimage import gaussian_filter1d

WB, TAU, RATE, DMAX = 2.7, 0.1, 0.6, 0.6
DT_SIM, DT_CTRL = 0.01, 0.05


# ---------------------------------------------------------------- reference path
def load_reference(poses_path, ts_path, ds=0.5):
    P = np.loadtxt(poses_path).reshape(-1, 3, 4)
    xy = P[:, [0, 2], 3]
    t = np.array([dt.datetime.strptime(l.strip()[:26], "%Y-%m-%d %H:%M:%S.%f").timestamp() for l in open(ts_path)])[:len(xy)]
    seg = np.linalg.norm(np.diff(xy, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    keep = np.concatenate([[True], seg > 1e-3])
    s, xy, t = s[keep], xy[keep], t[keep]
    sg = np.arange(0, s[-1], ds)
    x = gaussian_filter1d(np.interp(sg, s, xy[:, 0]), 4)
    y = gaussian_filter1d(np.interp(sg, s, xy[:, 1]), 4)
    tg = np.interp(sg, s, t)
    v = gaussian_filter1d(np.gradient(sg, tg), 4)
    dx, dy = np.gradient(x, ds), np.gradient(y, ds)
    psi = np.unwrap(np.arctan2(dy, dx))
    kappa = gaussian_filter1d(np.gradient(psi, ds), 2)
    return dict(s=sg, x=x, y=y, psi=psi, kappa=kappa, v=np.clip(v, 1.0, None), ds=ds)


def project(ref, px, py, i0):
    lo, hi = max(i0 - 20, 0), min(i0 + 60, len(ref["s"]))
    d2 = (ref["x"][lo:hi] - px) ** 2 + (ref["y"][lo:hi] - py) ** 2
    i = lo + int(np.argmin(d2))
    ex, ey = px - ref["x"][i], py - ref["y"][i]
    c, s_ = np.cos(ref["psi"][i]), np.sin(ref["psi"][i])
    e_lat = -s_ * ex + c * ey  # positive = left of the path
    return i, e_lat


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


# ---------------------------------------------------------------- controllers
class PID:
    """PID on the lateral error at a preview point lp metres ahead (lane-keeping style)."""

    def __init__(self, kp, ki, kd, lp):
        self.kp, self.ki, self.kd, self.lp = kp, ki, kd, lp
        self.integral, self.prev = 0.0, None

    def __call__(self, ref, i, e_lat, e_psi, v, delta):
        e_lat = e_lat + self.lp * np.sin(e_psi)
        self.integral = np.clip(self.integral + e_lat * DT_CTRL, -5, 5)
        de = 0.0 if self.prev is None else (e_lat - self.prev) / DT_CTRL
        self.prev = e_lat
        return -(self.kp * e_lat + self.ki * self.integral + self.kd * de)


class PurePursuit:
    def __init__(self, k_v, l0):
        self.k_v, self.l0 = k_v, l0

    def __call__(self, ref, i, e_lat, e_psi, v, delta, state=None):
        x, y, psi = state
        ld = self.l0 + self.k_v * v
        j = min(i + int(ld / ref["ds"]), len(ref["s"]) - 1)
        alpha = wrap(np.arctan2(ref["y"][j] - y, ref["x"][j] - x) - psi)
        return np.arctan2(2 * WB * np.sin(alpha), ld)


class MPC:
    """Linear MPC on lateral error dynamics, horizon N steps of h seconds.
    States [e_lat, e_psi, delta, u_{k-1}, ..., u_{k-m}] where m = dead-time steps the
    model knows about (0 = the controller assumes the actuator has no dead time)."""

    def __init__(self, q_lat, q_psi, r_du, known_delay, N=25, h=0.1):
        self.q_lat, self.q_psi, self.r_du = q_lat, q_psi, r_du
        self.N, self.h = N, h
        self.m = int(round(known_delay / h))
        self.u_hist = [0.0] * max(self.m, 1)
        self.last_u = 0.0

    def __call__(self, ref, i, e_lat, e_psi, v, delta):
        N, h, m = self.N, self.h, self.m
        nx = 3 + m
        # reference curvature along the horizon (by distance travelled at speed v)
        idx = np.clip(i + (np.arange(N) * v * h / ref["ds"]).astype(int), 0, len(ref["s"]) - 1)
        kap = ref["kappa"][idx]
        a = np.exp(-h / TAU)
        A = np.zeros((nx, nx)); B = np.zeros((nx, 1))
        A[0, 0] = 1; A[0, 1] = v * h
        A[1, 1] = 1; A[1, 2] = v * h / WB
        A[2, 2] = a
        if m == 0:
            B[2, 0] = 1 - a
        else:
            A[2, 3 + m - 1] = 1 - a      # oldest stored command reaches the wheel
            for k in range(m - 1, 0, -1):
                A[3 + k, 3 + k - 1] = 1  # shift register
            B[3, 0] = 1
        # QP over z = [x_1..x_N, u_0..u_{N-1}]
        nz = N * nx + N
        Q = np.zeros(nx); Q[0] = self.q_lat; Q[1] = self.q_psi
        P = sp.lil_matrix((nz, nz)); qv = np.zeros(nz)
        for k in range(N):
            for j in range(nx):
                P[k * nx + j, k * nx + j] = Q[j]
        # input-rate penalty
        D = sp.lil_matrix((N, N))
        for k in range(N):
            D[k, k] = 1
            if k:
                D[k, k - 1] = -1
        R = self.r_du * (D.T @ D)
        P[N * nx:, N * nx:] = R
        qv[N * nx] = -self.r_du * self.last_u
        # dynamics equality: x_{k+1} = A x_k + B u_k + c_k
        x0 = np.zeros(nx); x0[0], x0[1], x0[2] = e_lat, e_psi, delta
        if m:
            x0[3:] = self.u_hist[:m]
        Aeq = sp.lil_matrix((N * nx, nz)); beq = np.zeros(N * nx)
        for k in range(N):
            c = np.zeros(nx); c[1] = -v * h * kap[k]
            for j in range(nx):
                Aeq[k * nx + j, k * nx + j] = 1
            if k:
                Aeq[k * nx:(k + 1) * nx, (k - 1) * nx:k * nx] = -A
                beq[k * nx:(k + 1) * nx] = c
            else:
                beq[0:nx] = A @ x0 + c
            Aeq[k * nx:(k + 1) * nx, N * nx + k] = -B
        # input bounds and rate bounds
        Ain = sp.lil_matrix((2 * N, nz)); lo = np.zeros(2 * N); hi = np.zeros(2 * N)
        for k in range(N):
            Ain[k, N * nx + k] = 1; lo[k], hi[k] = -DMAX, DMAX
            Ain[N + k, N * nx + k] = 1
            if k:
                Ain[N + k, N * nx + k - 1] = -1
                lo[N + k], hi[N + k] = -RATE * h, RATE * h
            else:
                lo[N], hi[N] = self.last_u - RATE * h, self.last_u + RATE * h
        Aall = sp.vstack([Aeq, Ain]).tocsc()
        prob = osqp.OSQP()
        prob.setup(sp.csc_matrix(P), qv, Aall, np.concatenate([beq, lo]), np.concatenate([beq, hi]),
                   verbose=False, polishing=False, eps_abs=1e-4, eps_rel=1e-4)
        res = prob.solve()
        u = float(res.x[N * nx]) if res.x is not None and np.all(np.isfinite(res.x[N * nx:N * nx + 1])) else self.last_u
        return u

    def committed(self, u):
        self.last_u = u
        if self.m:
            self.u_hist = [u] + self.u_hist[:-1]


# ---------------------------------------------------------------- simulation
def simulate(ref, ctrl, delay, speed=1.0, s_from=0.0, s_to=None):
    s_to = ref["s"][-1] - 30 if s_to is None else s_to
    i = int(s_from / ref["ds"])
    x, y, psi = ref["x"][i], ref["y"][i], ref["psi"][i]
    delta = np.arctan(WB * ref["kappa"][i])
    buf = [delta] * (int(round(delay / DT_SIM)) + 1)
    if isinstance(ctrl, MPC):
        ctrl.last_u = delta
        ctrl.u_hist = [delta] * max(ctrl.m, 1)
    u = delta
    t_limit = 3 * np.sum(ref["ds"] / (ref["v"][i:int(s_to / ref["ds"])] * speed)) + 10
    errs, steer_rate, t = [], [], 0.0
    nctrl = int(round(DT_CTRL / DT_SIM))
    step = 0
    is_mpc_ctrl_step = isinstance(ctrl, MPC)
    mpc_every = int(round(ctrl.h / DT_SIM)) if is_mpc_ctrl_step else nctrl
    while ref["s"][i] < s_to:
        i, e_lat = project(ref, x, y, i)
        e_psi = wrap(psi - ref["psi"][i])
        v = ref["v"][i] * speed
        if step % (mpc_every if is_mpc_ctrl_step else nctrl) == 0:
            if isinstance(ctrl, PurePursuit):
                u = ctrl(ref, i, e_lat, e_psi, v, delta, state=(x, y, psi))
            elif isinstance(ctrl, MPC):
                u = ctrl(ref, i, e_lat, e_psi, v, delta)
                ctrl.committed(u)
            else:
                u = ctrl(ref, i, e_lat, e_psi, v, delta)
            u = float(np.clip(u, -DMAX, DMAX))
            errs.append(e_lat)
        buf.append(u)
        cmd = buf.pop(0)
        target = delta + (cmd - delta) * (1 - np.exp(-DT_SIM / TAU))
        d_new = np.clip(target, delta - RATE * DT_SIM, delta + RATE * DT_SIM)
        steer_rate.append(abs(d_new - delta) / DT_SIM)
        delta = d_new
        x += v * np.cos(psi) * DT_SIM
        y += v * np.sin(psi) * DT_SIM
        psi += v / WB * np.tan(delta) * DT_SIM
        step += 1
        t += DT_SIM
        if abs(e_lat) > 10 or t > t_limit:  # lost the path, or circling without progress
            return dict(p95=float("inf"), max=float("inf"), lost=True, steer_rate=float("nan"))
    e = np.abs(np.array(errs))
    return dict(p95=float(np.percentile(e, 95)), max=float(e.max()), mean=float(e.mean()),
                lost=False, steer_rate=float(np.mean(steer_rate)))


def make(name, p, delay_known=0.0):
    if name == "pid":
        return PID(*p)
    if name == "pp":
        return PurePursuit(*p)
    return MPC(*p, known_delay=delay_known)


def main():
    ref = load_reference(sys.argv[1], sys.argv[2])
    out = sys.argv[3]
    TUNE = (0.0, 800.0)          # tune on the first 800 m, delay 0.1 s, speed x1 and x1.5
    TEST = (800.0, None)         # evaluate on the remaining ~1.4 km
    NOMINAL_DELAY = 0.1
    grids = {
        "pid": list(itertools.product([0.05, 0.1, 0.2, 0.4], [0.0, 0.02], [0.0, 0.1, 0.3], [0.0, 5.0, 10.0])),
        "pp": list(itertools.product([0.2, 0.4, 0.6, 0.9, 1.2, 1.5], [2.0, 4.0, 6.0])),
        "mpc": list(itertools.product([1.0, 10.0], [1.0, 10.0], [10.0, 100.0, 1000.0])),
    }
    tuned = {}
    for name, grid in grids.items():
        best = None
        for p in grid:
            t0 = time.time()
            # score = worse of the two speeds, so a gain that only works when slow is not picked
            score = max(simulate(ref, make(name, p, NOMINAL_DELAY if name == "mpc" else 0.0), NOMINAL_DELAY, sp, *TUNE)["p95"]
                        for sp in (1.0, 1.5))
            r = {"p95": score}
            if best is None or score < best[0]:
                best = (score, p)
            print(f"tune {name} {p} p95 {r['p95']:.3f} ({time.time() - t0:.1f}s)", flush=True)
        tuned[name] = best[1]
        print("best", name, best, flush=True)
    results = []
    for speed in (1.0, 1.5):
        for delay in (0.0, 0.1, 0.2, 0.3):
            for name in ("pid", "pp", "mpc_blind", "mpc_aware"):
                if name.startswith("mpc"):
                    known = delay if name == "mpc_aware" else 0.0
                    ctrl = make("mpc", tuned["mpc"], known)
                else:
                    ctrl = make(name, tuned[name])
                r = simulate(ref, ctrl, delay, speed, *TEST)
                r.update(controller=name, speed=speed, delay=delay)
                results.append(r)
                print(r, flush=True)
    json.dump({"tuned": {k: list(v) for k, v in tuned.items()}, "results": results,
               "route_m": float(ref["s"][-1]), "mean_speed_mps": float(np.mean(ref["v"])),
               "max_lat_acc": float(np.max(np.abs(ref["v"] ** 2 * ref["kappa"])))}, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()

"""Extra figures for #8, all from the real runs of kf.py / pf.py (same code, same seeds).

  kf_map.png         seed 0 of kf.py seen from above: truth, GPS fixes, wheel+gyro only, Kalman filter
  kf_confidence.png  seed 0: error vs the filter's own 95% radius, spec noise vs tuned noise
  pf_counts.png      pf_result.json: found / wrong place out of 20 runs per particle count
  pf_snapshots.png   seed 0 of pf.py with 30000 particles: the particle cloud on the map over time
                     (the run is repeated with pf.py's own functions; its error trace is checked
                     against pf_result.json)

usage: plot_figures.py <oxts dir of KITTI raw 0018_sync> <pf raw dir> <poses_05.txt>
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "img")
INK, MUTED, GRID = "#222222", "#666666", "#e6e6e6"
C1, C2, C3, C4, BASE = "#257de0", "#f47230", "#00a383", "#8e5bd6", "#9a9a9a"
oxts, pf_raw, poses = sys.argv[1:4]


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=MUTED, labelsize=13)


def load(path, stop, argv):
    """Run the set-up part of an experiment script (everything before `stop`) and return its names."""
    src = open(path).read()
    ns = {"__name__": "setup", "__file__": path}
    old = sys.argv
    sys.argv = argv
    exec(compile(src[:src.index(stop)], path, "exec"), ns)
    sys.argv = old
    return ns


# ---------------------------------------------------------------- Kalman filter, seed 0
K = load(os.path.join(HERE, "kf.py"), "all_res = []", ["kf.py", oxts, "/dev/null"])
n, truth, t = K["n"], K["truth"], K["t"]
rng = np.random.default_rng(0)  # same draws, same order as run(0) in kf.py
v_meas = K["vf"] * 1.02 + rng.normal(0, 0.1, n)
w_meas = K["wz"] + 0.002 + rng.normal(0, 0.01, n)
gps = {}
for k in range(0, n, 10):
    if not K["in_outage"](t[k]):
        gps[k] = truth[k] + rng.normal(0, K["GPS_SIGMA"], 2)
dr = np.zeros((n, 2)); s = np.array([K["x"][0], K["y"][0], K["yaw"][0]])
for k in range(n):
    dr[k] = s[:2]
    s = s + np.array([v_meas[k] * np.cos(s[2]) * 0.1, v_meas[k] * np.sin(s[2]) * 0.1, w_meas[k] * 0.1])
first = K["first_of"](gps)
est5, sig5, nees5 = K["ekf"](gps, v_meas, w_meas, first, True)
est5t, sig5t, nees5t = K["ekf"](gps, v_meas, w_meas, first, True, 0.05, 0.003)
saved = json.load(open(os.path.join(HERE, "kf_result.json")))
ref = np.array(saved["trace"]["ekf5_tuned"], float)
mine = np.linalg.norm(est5t - truth, axis=1)
ok = ~np.isnan(ref)
assert np.allclose(mine[ok], ref[ok], atol=1e-6), "kf seed 0 does not reproduce kf_result.json"
print("kf seed 0 reproduced")

out_mask = np.array([K["in_outage"](tt) for tt in t])
fig, ax = plt.subplots(figsize=(8.4, 5.6), dpi=200)
ax.plot(truth[:, 0], truth[:, 1], color=INK, lw=5, alpha=0.18, solid_capstyle="round", label="正解")
g = np.array([gps[k] for k in sorted(gps)])
ax.plot(g[:, 0], g[:, 1], "o", ms=3.2, color=BASE, alpha=0.8, label="悪い GPS")
ax.plot(dr[:, 0], dr[:, 1], color=C2, lw=2, label="車輪＋\nジャイロだけ")
ax.plot(est5t[:, 0], est5t[:, 1], color=C1, lw=2, label="カルマン\nフィルタ")
BOX = dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9)
for (a, b), xy in zip(K["OUTAGES"], [(60, 212), (-245, 30)]):
    seg = truth[(t >= a) & (t < b)]
    ax.plot(seg[:, 0], seg[:, 1], color=C4, lw=9, alpha=0.25, solid_capstyle="butt")
    ax.text(*xy, f"GPS なし\n{int(b - a)} 秒", fontsize=13, color=C4, bbox=BOX, ha="left", va="center")
ax.plot(*truth[0], "s", ms=9, color=INK)
ax.text(truth[0, 0] + 10, truth[0, 1] - 22, "スタート", fontsize=13, color=INK, bbox=BOX)
e_end = np.linalg.norm(dr[-1] - truth[-1])
ax.annotate(f"車輪＋ジャイロは\n終点で {e_end:.0f} m ずれ", dr[-1], xytext=(-290, 330), fontsize=13, color=C2, bbox=BOX,
            arrowprops=dict(arrowstyle="-", color=C2, lw=1))
ax.set_aspect("equal")
ax.set_xlabel("東 [m]", fontsize=13, color=MUTED); ax.set_ylabel("北 [m]", fontsize=13, color=MUTED)
ax.grid(color=GRID); ax.set_axisbelow(True); style(ax)
ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0), fontsize=15, frameon=False, labelspacing=1.0)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "kf_map.png"), bbox_inches="tight"); plt.close(fig)

# error vs the filter's own 95% radius (chi2 2 dof: 2.45 sigma)
fig, axs = plt.subplots(2, 1, figsize=(8, 5.0), dpi=200, sharex=True)
summ = saved["summary"]
for ax, (est, sig, nees, lab, key) in zip(axs, [(est5, sig5, nees5, "センサの仕様書どおり", "ekf5"),
                                                (est5t, sig5t, nees5t, "実データを見て大きくした", "ekf5_tuned")]):
    e = np.linalg.norm(est - truth, axis=1)
    r95 = 2.45 * sig
    ax.fill_between(t, 0, r95, color=C1, alpha=0.18, lw=0)
    outside = e > r95
    ax.plot(t, e, color=INK, lw=1.3)
    ax.fill_between(t, r95, e, where=outside, color=C2, alpha=0.9, lw=0, interpolate=True)
    for a, b in K["OUTAGES"]:
        ax.axvspan(a, b, color="#f2f2f2", zorder=0)
    ax.set_ylim(0, 25); ax.set_xlim(t[first], t[-1])
    ax.set_title(f"{lab}：95% の範囲に本当に入ったのは {int(100 * summ[key]['inside_95'] + 0.5)}%（100 回の中央値）",
                 loc="left", fontsize=14, color=INK)
    ax.set_ylabel("誤差 [m]", fontsize=13, color=MUTED)
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
for ax in axs:
    ax.text(75, 23.5, "GPS なし", ha="center", va="top", fontsize=12, color=MUTED)
    ax.text(180, 23.5, "GPS なし", ha="center", va="top", fontsize=12, color=MUTED)
axs[1].set_xlabel("時間 [秒]　黒線：本当の誤差、青：フィルタ自身の「95% この中」、オレンジ：はみ出し",
                  fontsize=12, color=MUTED)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "kf_confidence.png"), bbox_inches="tight"); plt.close(fig)

# ---------------------------------------------------------------- particle filter: counts
P = json.load(open(os.path.join(HERE, "pf_result.json")))["res"]
sizes = sorted(P, key=int)
lab = {"100": "100", "300": "300", "1000": "1000", "3000": "3000", "10000": "1 万", "30000": "3 万"}
fig, ax = plt.subplots(figsize=(8, 4.4), dpi=200)
x = np.arange(len(sizes)); w = 0.38
okn = [P[s]["n_ok"] for s in sizes]; wr = [P[s]["n_wrong"] for s in sizes]
ax.bar(x - w / 2, okn, w * 0.92, color=C1, label="居場所を見つけた")
ax.bar(x + w / 2, wr, w * 0.92, color=C2, label="間違った所で自信を持った")
for xi, a, b in zip(x, okn, wr):
    ax.text(xi - w / 2, a + 0.4, str(a), ha="center", fontsize=14, color=INK)
    ax.text(xi + w / 2, b + 0.4, str(b), ha="center", fontsize=14, color=INK)
ax.set_xticks(x)
ax.set_xticklabels([f"{lab[s]}\n{1000 * P[s]['sec_per_scan']:.1f} ms" for s in sizes], fontsize=14, color=INK)
ax.set_ylim(0, 22); ax.set_yticks([0, 5, 10, 15, 20])
ax.set_xlabel("粒の数（下の段は 1 回の見比べの計算時間）", fontsize=14, color=MUTED); ax.set_ylabel("回数（20 回中）", fontsize=14, color=MUTED)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
ax.legend(loc="upper left", fontsize=13, frameon=False)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "pf_counts.png"), bbox_inches="tight"); plt.close(fig)

# ---------------------------------------------------------------- particle filter: snapshots
os.environ.pop("SCAN_SOURCE", None)
F = load(os.path.join(HERE, "pf.py"), "N_RUNS = int(", ["pf.py", pf_raw, poses, "/dev/null"])
pose2d, likelihood, loc_frames, scans = F["pose2d"], F["likelihood"], F["loc_frames"], F["scans"]
lo, RES, occ, road_cells = F["lo"], F["RES"], F["occ"], F["road_cells"]
SNAP = [0, 10, 40, 90]


def run_snap(n_part, seed):
    """pf.py's run(), line for line, recording the particles at SNAP steps (after the weight update)."""
    rng = np.random.default_rng(seed)
    cells = road_cells[rng.integers(0, len(road_cells), n_part)]
    parts = np.c_[lo + (cells + rng.random((n_part, 2))) * RES, rng.uniform(-np.pi, np.pi, n_part)]
    logw = np.zeros(n_part)
    errs, snaps = [], {}
    prev = None
    for step, k in enumerate(loc_frames):
        truth_ = pose2d(k)
        if prev is not None:
            a, b = pose2d(prev), truth_
            c, s_ = np.cos(a[2]), np.sin(a[2])
            dxw, dzw = b[0] - a[0], b[1] - a[1]
            dx_l = c * dxw - s_ * dzw; dz_l = s_ * dxw + c * dzw
            dth = (b[2] - a[2] + np.pi) % (2 * np.pi) - np.pi
            L = np.hypot(dx_l, dz_l)
            f = 1 + rng.normal(0, 0.05)
            dx_m, dz_m, dth_m = dx_l * f, dz_l * f, dth + rng.normal(0, 0.02)
            m = len(parts)
            fx = 1 + rng.normal(0, 0.08, m)
            ddx = dx_m * fx + rng.normal(0, 0.3, m)
            ddz = dz_m * fx + rng.normal(0, 0.3, m)
            c, s_ = np.cos(parts[:, 2]), np.sin(parts[:, 2])
            parts[:, 0] += c * ddx + s_ * ddz
            parts[:, 1] += -s_ * ddx + c * ddz
            parts[:, 2] += dth_m + rng.normal(0, 0.03 + 0.002 * L, m)
        if step == 0:
            snaps["prior"] = (parts[:, :2].copy(), np.full(n_part, 1.0 / n_part), truth_)
        sc = scans[k]
        sc = sc[rng.choice(len(sc), min(120, len(sc)), replace=False)]
        logw = logw + likelihood(parts, sc)
        w = np.exp(logw - logw.max()); w /= w.sum()
        mean = (w[:, None] * parts[:, :2]).sum(0)
        errs.append(float(np.hypot(*(mean - truth_[:2]))))
        if step in SNAP:
            snaps[step] = (parts[:, :2].copy(), w.copy(), truth_, mean)
        if 1.0 / (w ** 2).sum() < n_part / 2:
            idx = np.searchsorted(np.cumsum(w), (rng.random() + np.arange(n_part)) / n_part)
            parts = parts[np.minimum(idx, n_part - 1)].copy()
            logw = np.zeros(n_part)
        prev = k
    return errs, snaps


pres = json.load(open(os.path.join(HERE, "pf_result.json")))["res"]
N_SNAP, SEED = 30000, 4   # a run that does not lock at once (found after 83 scans), to show the candidates
errs, snaps = run_snap(N_SNAP, SEED)
assert np.allclose(errs, pres[str(N_SNAP)]["runs"][SEED]["errs"], atol=1e-6), "pf run does not reproduce pf_result.json"
print("pf run reproduced; conv", pres[str(N_SNAP)]["runs"][SEED]["conv"], [round(errs[i], 1) for i in SNAP])
route = np.array([pose2d(k)[:2] for k in loc_frames])
oi, oj = np.nonzero(occ)
mp_ = lo + (np.c_[oi, oj] + 0.5) * RES
fig, axs = plt.subplots(1, 4, figsize=(13, 4.0), dpi=200)
titles = {"prior": "最初：道の上に一様に\n ", 0: "1 回目の見比べ：候補がたくさん", 10: "20 秒後", 40: "80 秒後", 90: "180 秒後"}
for ax, key in zip(axs, ["prior", 0, 40, 90]):
    pp, w, tr = snaps[key][:3]
    ax.plot(mp_[::3, 0], mp_[::3, 1], ",", color="#b0b0b0")
    ax.plot(route[:, 0], route[:, 1], color=GRID, lw=1)
    keep = w > w.max() * 1e-3 if key != "prior" else np.arange(len(w)) % 3 == 0
    sz = 1.5 if key == "prior" else 30
    ax.scatter(pp[keep, 0], pp[keep, 1], s=sz, color=C1, alpha=0.6 if key == "prior" else 0.7, lw=0, zorder=3)
    ax.plot(tr[0], tr[1], "*", ms=22, mfc="none", mec=C2, mew=2.2, zorder=4)
    ax.set_title(titles[key] + ("" if key == "prior" else f"\n推定のずれ {errs[key]:.0f} m" if errs[key] >= 1
                 else f"\n推定のずれ {errs[key]:.1f} m"), fontsize=16, color=INK)
    ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
fig.text(0.5, 0.01, f"灰色：LiDAR の地図　青：粒（{N_SNAP} 個、重みの小さい粒は省略）　オレンジの星：本当の位置",
         ha="center", fontsize=15, color=MUTED)
fig.tight_layout(rect=(0, 0.05, 1, 1)); fig.savefig(os.path.join(OUT, "pf_snapshots.png"), bbox_inches="tight")
plt.close(fig)
print("ok")

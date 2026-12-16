"""Extra figures for deck #12, all from the saved runs (no new SLAM runs).

Runs:  /home/user/work/ops12/run_*/odometry_tum.txt (KITTI 05), /home/user/work/ops12_07/run_* (KITTI 07)
GT:    /home/user/work/loc/gt_tum.txt (05), /home/user/work/loc07/gt_tum.txt (07), OXTS in the IMU frame
Error: the same as evaluate.py (evo APE, translation, SE(3) Umeyama alignment, 0.02 s association).

usage: <python with evo> plot_figures.py
"""
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
from matplotlib import font_manager
from evo.core import metrics, sync
from evo.tools import file_interface

font_manager.fontManager.addfont('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf')
plt.rcParams['font.family'] = 'IPAGothic'
OUT = '/home/user/rsasaki-slides/physical-ai-12-roboticsops/img/'
W = '/home/user/work/'
INK, MUTED, GRID = '#222222', '#666666', '#e6e6e6'
C1, C2, C3, C4, BASE = '#257de0', '#f47230', '#00a383', '#8e5bd6', '#9a9a9a'
ROUTES = {'05': (W + 'loc/gt_tum.txt', W + 'ops12'), '07': (W + 'loc07/gt_tum.txt', W + 'ops12_07')}


def style(ax):
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'): ax.spines[s].set_color('#bbbbbb')
    ax.tick_params(colors=MUTED, labelsize=13)


def ape(route, run):
    gtp, d = ROUTES[route]
    g = file_interface.read_tum_trajectory_file(gtp)
    e = file_interface.read_tum_trajectory_file(f'{d}/run_{run}/odometry_tum.txt')
    g, e = sync.associate_trajectories(g, e, max_diff=0.02)
    e.align(g, correct_scale=False)
    a = metrics.APE(metrics.PoseRelation.translation_part); a.process_data((g, e))
    dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(g.positions_xyz, axis=0), axis=1))]
    return dist, np.asarray(a.error), a.get_all_statistics()['rmse'], g.positions_xyz


# ---- 1. the two routes (ground truth), same scale
fig, axs = plt.subplots(1, 2, figsize=(8, 4.2), dpi=200, gridspec_kw=dict(width_ratios=[1.45, 1]))
for ax, r, col in zip(axs, ('05', '07'), (C1, C2)):
    g = file_interface.read_tum_trajectory_file(ROUTES[r][0]).positions_xyz
    L = np.sum(np.linalg.norm(np.diff(g, axis=0), axis=1))
    ax.plot(g[:, 0], g[:, 1], color=col, lw=2.5)
    ax.plot(g[0, 0], g[0, 1], 'o', ms=10, color=INK, mec='white', mew=2, zorder=3)
    ax.annotate('スタート', (g[0, 0], g[0, 1]), xytext=(8, -16), textcoords='offset points', fontsize=12, color=INK)
    ax.set_title(f'KITTI {r}（{L / 1000:.1f} km）', fontsize=16, color=INK)
    ax.set_aspect('equal'); ax.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
    ax.set_xlabel('m', fontsize=12, color=MUTED)
axs[1].set_xlim(axs[1].get_xlim()[0] - 20, axs[1].get_xlim()[1] + 20)
fig.tight_layout(); fig.savefig(OUT + 'routes.png', bbox_inches='tight'); plt.close(fig)

# ---- 2. six runs with the same settings: same fingerprint, different wall time
res = json.load(open(W + 'ops12/ops_runs.json'))
md5 = dict(l.split()[::-1] for l in open('/home/user/rsasaki-slides/physical-ai-12-roboticsops/scripts/md5_kitti05.txt'))
runs = [('repeat0', '1 スレッド 1 回目'), ('repeat1', '1 スレッド 2 回目'), ('repeat2', '1 スレッド 3 回目'),
        ('threads4_0', '4 スレッド 1 回目'), ('threads4_1', '4 スレッド 2 回目'), ('threads4_2', '4 スレッド 3 回目')]
fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=200)
y = np.arange(len(runs))[::-1]
for yi, (k, lab) in zip(y, runs):
    t = res[k]['wall_s']; h = md5[f'run_{k}/odometry_tum.txt'][:8]
    ax.barh(yi, t, height=0.7, color=C2 if k == 'repeat0' else C1, edgecolor='white', linewidth=2)
    ax.text(t + 6, yi, f'{t:.0f} 秒　指紋 {h}…', va='center', fontsize=13, color=INK)
ax.set_yticks(y); ax.set_yticklabels([r[1] for r in runs], fontsize=14, color=INK)
ax.set_xlim(0, 720); ax.set_xlabel('かかった時間 [秒]（KITTI 05、2.2 km）', fontsize=13, color=MUTED)
ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
fig.tight_layout(); fig.savefig(OUT + 'repeat_runs.png', bbox_inches='tight'); plt.close(fig)

# ---- 3. each change: KITTI 05 vs KITTI 07
names = [('voxel0.9', '箱 0.9 m'), ('voxel1.1', '箱 1.1 m'), ('corr0.45', '距離 0.45 m'), ('corr0.55', '距離 0.55 m'),
         ('minrange1.5', '近い点 1.5 m'), ('iter50', '反復 50 回')]
base = {r: ape(r, 'repeat0')[2] for r in ROUTES}
d = {n: tuple(100 * (ape(r, n)[2] / base[r] - 1) for r in ('05', '07')) for n, _ in names}
fig, ax = plt.subplots(figsize=(7, 5.2), dpi=200)
ax.axvspan(-10, 0, ymin=0, ymax=10 / 28, color=C3, alpha=0.12, lw=0)
ax.text(-5, -5, 'どちらでも良くなる\n（1 つもない）', ha='center', va='center', fontsize=14, color=INK)
ax.axhline(0, color='#bbbbbb', lw=1); ax.axvline(0, color='#bbbbbb', lw=1)
off = {'voxel0.9': (-10, 8, 'right'), 'voxel1.1': (10, 0, 'left'), 'corr0.45': (10, -4, 'left'),
       'corr0.55': (-10, -14, 'right'), 'minrange1.5': (10, 6, 'left'), 'iter50': (-10, 14, 'right')}
for n, lab in names:
    x, yv = d[n]
    col = C1 if n == 'voxel1.1' else (C2 if n == 'corr0.45' else BASE)
    ax.plot(x, yv, 'o', ms=12, color=col, mec='white', mew=2, zorder=3)
    dx, dy, ha = off[n]
    ax.annotate(f'{lab}（{x:+.0f}% / {yv:+.0f}%）', (x, yv), xytext=(dx, dy), textcoords='offset points',
                fontsize=12.5, color=INK, ha=ha, va='center')
ax.set_xlim(-10, 14); ax.set_ylim(-10, 18)
ax.set_xlabel('KITTI 05 での誤差の変化 [%]（−は改善）', fontsize=13, color=MUTED)
ax.set_ylabel('KITTI 07 での誤差の変化 [%]（−は改善）', fontsize=13, color=MUTED)
ax.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
fig.tight_layout(); fig.savefig(OUT + 'change_05_vs_07.png', bbox_inches='tight'); plt.close(fig)

# ---- 4. error along the route: same settings vs voxel 1.1 m
fig, axs = plt.subplots(1, 2, figsize=(8.4, 3.9), dpi=200, gridspec_kw=dict(width_ratios=[1.6, 1]))
for ax, r in zip(axs, ('05', '07')):
    db, eb, rb, _ = ape(r, 'repeat0'); dv, ev, rv, _ = ape(r, 'voxel1.1')
    ax.plot(db / 1000, eb, color=BASE, lw=2, label=f'元の設定（{rb:.2f} m）')
    ax.plot(dv / 1000, ev, color=C1, lw=2, label=f'箱 1.1 m（{rv:.2f} m）')
    ax.set_title(f'KITTI {r}：{100 * (rv / rb - 1):+.0f}%', fontsize=16, color=INK)
    ax.set_xlabel('走った距離 [km]', fontsize=13, color=MUTED)
    ax.set_ylim(0, None); ax.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
    ax.legend(loc='upper left', fontsize=12, frameon=False)
axs[0].set_ylabel('位置の誤差 [m]', fontsize=13, color=MUTED)
axs[0].set_ylim(0, 8.5); axs[1].set_ylim(0, 1.25)
fig.tight_layout(); fig.savefig(OUT + 'error_along_route.png', bbox_inches='tight'); plt.close(fig)

# ---- 5. the release checks as a flow (diagram; thresholds are lidar_slam's CI settings)
fig, ax = plt.subplots(figsize=(12, 3.4), dpi=200)
ax.set_xlim(0, 123); ax.set_ylim(0, 36); ax.axis('off')
steps = [('変更', '', BASE), ('① 指紋を比べる', '速くするだけなら\n出力は同じはず', C1),
         ('② 先に決めた基準', '10 系列の平均で改善\nどれも大きく悪化しない', C1),
         ('③ 毎晩', '決まった実データを\n通しで動かす', C1), ('④ 閾値で止める', 'CI で位置の誤差が\n0.10 m 超は不合格', C1)]
xs = [1, 14, 42, 70, 98]; ws = [9, 24, 24, 24, 24]
for (t, sub, col), x, w in zip(steps, xs, ws):
    ax.add_patch(FancyBboxPatch((x, 12), w, 20, boxstyle='round,pad=0.3,rounding_size=1.5', fc=col, ec='none', alpha=0.15 if col != BASE else 0.25))
    ax.text(x + w / 2, 27 if sub else 22, t, ha='center', va='center', fontsize=15, color=INK)
    if sub: ax.text(x + w / 2, 18, sub, ha='center', va='center', fontsize=12.5, color=INK, linespacing=1.5)
for x0, x1 in zip([a + b for a, b in zip(xs, ws)], xs[1:]):
    ax.annotate('', (x1 - 0.5, 22), (x0 + 0.5, 22), arrowprops=dict(arrowstyle='-|>', color=MUTED, lw=1.8))
ax.text(61, 4, 'どこかで引っかかったら、採用しない', ha='center', fontsize=15, color=MUTED)
fig.savefig(OUT + 'release_checks.png', bbox_inches='tight'); plt.close(fig)

# ---- 6. params.png again, from the full-precision errors (plot.py reads the 3-decimal txt: 07 / 1.1 m gave +14%, really +14.6%)
labels = ['点を間引く箱\n1.0→0.9 m', '点を間引く箱\n1.0→1.1 m', '対応を探す距離\n0.5→0.45 m', '対応を探す距離\n0.5→0.55 m',
          '近い点を捨てる\n1.0→1.5 m', '反復の上限\n100→50 回']
fig, ax = plt.subplots(figsize=(12, 5.2), dpi=150)
x = np.arange(len(names)); w = 0.36
for k, (xs, col, lab) in enumerate([(x - w / 2, C1, f'KITTI 05（2.2 km、元 {base["05"]:.2f} m）'),
                                    (x + w / 2, C2, f'KITTI 07（0.7 km、元 {base["07"]:.2f} m）')]):
    v = [d[n][k] for n, _ in names]
    ax.bar(xs, v, w * 0.92, color=col, label=lab)
    for xi, vi in zip(xs, v):
        ax.text(xi, vi + (0.6 if vi >= 0 else -0.6), f'{vi:+.0f}%', ha='center', va='bottom' if vi >= 0 else 'top', fontsize=13, color=INK)
ax.axhline(0, color=INK, lw=1)
ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=13, color=INK)
ax.set_ylabel('位置の誤差の変化（＋は悪化）', fontsize=14, color=MUTED); ax.set_ylim(-12, 20)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
ax.legend(loc='upper right', frameon=False, fontsize=14)
fig.tight_layout(); fig.savefig(OUT + 'params.png'); plt.close(fig)

print({n: tuple(round(v, 1) for v in d[n]) for n in d}, base)

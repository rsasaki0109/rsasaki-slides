"""Charts for deck #2, drawn from the lidar_slam runs (see configs/README.md).

usage: python plot_charts.py <folder with run_*> <folder with the clock-error run_*>"""
import os
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf')
plt.rcParams['font.family'] = 'IPAGothic'
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'configs'))
import numpy as np
from evaluate_end_shift import load, shift
RUNS, CLOCK = sys.argv[1:3]
OUT = '/home/user/rsasaki-slides/physical-ai-02-calibration/img/'
INK, MUTED, GRID = '#222222', '#666666', '#e6e6e6'
YAW, PITCH, POS, TIME, BASE = '#257de0', '#f47230', '#00a383', '#8e5bd6', '#9a9a9a'

def style(ax):
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'): ax.spines[s].set_color('#bbbbbb')
    ax.tick_params(colors=MUTED, labelsize=13)

def moved(folder, name):
    """Distance [m] between the end of a run and the end of the run with the correct mounting."""
    os.chdir(folder)
    return float(np.linalg.norm(shift(name, load('base'))[1][-1]))

# 1. How far each injected error moves the end of the route, in both directions
rows = [('向き 1°', 'yaw{}', '1', YAW), ('向き 2°', 'yaw{}', '2', YAW), ('向き 5°', 'yaw{}', '5', YAW),
        ('傾き（前後）1°', 'pitch{}', '1', PITCH), ('傾き（左右）1°', 'roll{}', '1', PITCH),
        ('位置 前後 1 m', 'tx{}', '1.0', POS), ('位置 左右 1 m', 'ty{}', '1.0', POS),
        ('位置 上下 1 m', 'tz{}', '1.0', POS),
        ('時刻 0.1 秒', 'dt{}', '0.1', TIME), ('時刻 0.5 秒', 'dt{}', '0.5', TIME)]
fig, ax = plt.subplots(figsize=(8, 4.8), dpi=200)
for i, (lab, pat, v, c) in enumerate(rows):
    y = len(rows) - 1 - i
    m = [moved(CLOCK if pat.startswith('dt') else RUNS, pat.format(s + v)) for s in ('', '-')]
    print(lab, [round(x, 1) for x in m])
    for off, x in zip((0.19, -0.19), m):
        ax.barh(y + off, x, height=0.34, color=c, edgecolor='white', linewidth=1)
    ax.text(max(m) + 0.5, y, f'{m[0]:.1f} / {m[1]:.1f} m', va='center', fontsize=13, color=INK)
ax.set_yticks(range(len(rows))[::-1]); ax.set_yticklabels([r[0] for r in rows], fontsize=14, color=INK)
ax.set_xlim(0, 39); ax.set_xlabel('終点が動いた距離 [m]（2 本の棒は、逆向きにずらした場合）', fontsize=13, color=MUTED)
ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
fig.tight_layout(); fig.savefig(OUT + 'end_error_bars.png', bbox_inches='tight'); plt.close(fig)

# 2. Clock error sweep, both directions
dts = ['-1.0', '-0.5', '-0.2', '-0.1', '0.05', '0.1', '0.2', '0.5', '1.0']
pts = sorted([(0.0, 0.0)] + [(float(d), moved(CLOCK, 'dt' + d)) for d in dts])
print(pts)
fig, ax = plt.subplots(figsize=(7, 4.6), dpi=200)
ax.axvspan(-0.5, 0.5, color=TIME, alpha=0.08, lw=0)
ax.plot(*zip(*pts), '-', color=TIME, lw=2.5)
ax.plot(*zip(*pts), 'o', color=TIME, ms=9, mec='white', mew=2)
ax.annotate(f'{pts[-1][1]:.1f} m', pts[-1], xytext=(-10, 0), textcoords='offset points', fontsize=14, color=INK, ha='right', va='center')
ax.text(0, 4.2, '0.5 秒ずれても\n2 m 以内', fontsize=15, color=INK, ha='center')
ax.set_xlabel('LiDAR の時計のずれ [秒]', fontsize=14, color=MUTED)
ax.set_ylabel('終点が動いた距離 [m]', fontsize=14, color=MUTED)
ax.set_xlim(-1.08, 1.08); ax.set_ylim(0, 10.5)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
fig.tight_layout(); fig.savefig(OUT + 'time_offset.png', bbox_inches='tight'); plt.close(fig)

# 3. Calibrex: injected vs measured, with its verdict bands
inj = [('なし', 0, 0.05), ('向き 1°', 1, 0.95), ('向き 2°', 2, 1.95), ('向き 5°', 5, 4.95), ('傾き 1°', 1, 1.02), ('傾き 2°', 2, 2.02)]
fig, ax = plt.subplots(figsize=(7, 4.6), dpi=200)
ax.axhspan(0, 1.5, color='#00a383', alpha=0.10, lw=0); ax.axhspan(1.5, 3.0, color='#e0a100', alpha=0.13, lw=0); ax.axhspan(3.0, 5.6, color='#d64545', alpha=0.10, lw=0)
for txt, y0 in (('合格（1.5 度未満）', 0.75), ('注意', 2.25), ('不合格（3 度超）', 4.3)):
    ax.text(5.45, y0, txt, fontsize=14, color=INK, ha='right', va='center')
ax.plot([0, 5.5], [0, 5.5], color=MUTED, lw=1, ls=(0, (3, 3)))
ax.text(2.35, 2.75, '測った値 = 入れた値', fontsize=12, color=MUTED, rotation=33)
for lab, a, b in inj:
    c = PITCH if '傾き' in lab else (BASE if lab == 'なし' else YAW)
    a = a + (0.05 if '傾き' in lab else (-0.05 if lab != 'なし' else 0))
    ax.plot(a, b, 'o', ms=12, color=c, mec='white', mew=2, zorder=3)
ax.plot([], [], 'o', ms=10, color=YAW, label='向き（上から見た回転）'); ax.plot([], [], 'o', ms=10, color=PITCH, label='傾き（前後）')
ax.annotate('1 度ずれていても「合格」', (1, 0.95), xytext=(1.6, 0.35), fontsize=14, color=INK,
            arrowprops=dict(arrowstyle='->', color=INK, lw=1.2))
ax.set_xlim(-0.2, 5.5); ax.set_ylim(0, 5.6)
ax.set_xlabel('わざと入れたずれ [度]', fontsize=14, color=MUTED); ax.set_ylabel('Calibrex が測ったずれ [度]', fontsize=14, color=MUTED)
ax.legend(loc='upper left', fontsize=13, frameon=False); style(ax)
fig.tight_layout(); fig.savefig(OUT + 'calibrex_check.png', bbox_inches='tight'); plt.close(fig)
print('ok')

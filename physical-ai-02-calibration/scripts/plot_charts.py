"""Charts for deck #2. Numbers come from configs/evaluate_start_aligned.py on the lidar_slam runs
(time-offset runs: output stamps shifted back by the injected offset before evaluation)."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf')
plt.rcParams['font.family'] = 'IPAGothic'
OUT = '/home/user/rsasaki-slides/physical-ai-02-calibration/img/'
INK, MUTED, GRID = '#222222', '#666666', '#e6e6e6'
YAW, PITCH, POS, TIME, BASE = '#257de0', '#f47230', '#00a383', '#8e5bd6', '#9a9a9a'

def style(ax):
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'): ax.spines[s].set_color('#bbbbbb')
    ax.tick_params(colors=MUTED, labelsize=13)

# 1. End error (2.2 km, start-aligned) for each injected error
rows = [('なし', 17.4, BASE),
        ('向き 0.5°', 20.7, YAW), ('向き 1°', 21.1, YAW), ('向き 2°', 26.7, YAW), ('向き 5°', 46.0, YAW),
        ('傾き 1°', 22.4, PITCH), ('傾き 2°', 27.6, PITCH),
        ('位置 30 cm', 17.1, POS), ('位置 1 m', 18.1, POS),
        ('時刻 0.1 秒', 17.4, TIME), ('時刻 0.2 秒', 17.4, TIME), ('時刻 0.5 秒', 24.9, TIME)]
fig, ax = plt.subplots(figsize=(8, 4.8), dpi=200)
y = list(range(len(rows)))[::-1]
for yi, (lab, v, c) in zip(y, rows):
    ax.barh(yi, v, height=0.72, color=c, edgecolor='white', linewidth=2)
    ax.text(v + 0.6, yi, f'{v:.1f} m', va='center', fontsize=13, color=INK)
ax.axvline(17.4, color=INK, lw=1, ls=(0, (3, 3)), alpha=0.6)
ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows], fontsize=14, color=INK)
ax.set_xlim(0, 52); ax.set_xlabel('終点（2.2 km）のずれ [m]　スタート地点だけ正解に合わせた', fontsize=13, color=MUTED)
ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
fig.tight_layout(); fig.savefig(OUT + 'end_error_bars.png', bbox_inches='tight'); plt.close(fig)

# 2. Time offset sweep
dts = [0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0]
end = [17.43, 17.65, 17.72, 17.66, 17.36, 17.44, 24.86, 46.96]
fig, ax = plt.subplots(figsize=(7, 4.2), dpi=200)
ax.axvspan(0, 0.2, color=TIME, alpha=0.08, lw=0)
ax.plot(dts, end, '-', color=TIME, lw=2.5)
ax.plot(dts, end, 'o', color=TIME, ms=9, mec='white', mew=2)
for d, e in zip(dts, end):
    if d in (0.2, 0.5, 1.0): ax.annotate(f'{e:.1f} m', (d, e), xytext=(-8, 10), textcoords='offset points', fontsize=13, color=INK, ha='right')
ax.text(0.1, 31, '0.2 秒までは\nほぼ変わらない', fontsize=14, color=INK, ha='center')
ax.set_xlabel('LiDAR と IMU の時刻のずれ [秒]', fontsize=14, color=MUTED)
ax.set_ylabel('終点のずれ [m]', fontsize=14, color=MUTED)
ax.set_xlim(-0.03, 1.05); ax.set_ylim(0, 52)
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

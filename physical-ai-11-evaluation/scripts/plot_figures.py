"""Extra figures for deck #11, from the saved results (protocol_result.json, long_run_result.json).

usage: python plot_figures.py      (run from anywhere)
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from scipy.stats import beta

font_manager.fontManager.addfont('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf')
plt.rcParams['font.family'] = 'IPAGothic'
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'img'
INK, MUTED, GRID = '#222222', '#666666', '#e6e6e6'
C1, C2, C3, C4, BASE = '#257de0', '#f47230', '#00a383', '#8e5bd6', '#9a9a9a'
P = json.load(open(HERE / 'protocol_result.json'))
LR = json.load(open(HERE / 'long_run_result.json'))


def style(ax):
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'): ax.spines[s].set_color('#bbbbbb')
    ax.tick_params(colors=MUTED, labelsize=13)


# ---- 1. which objects you test on: learned vs rule grasp (dumbbell)
rows = [('学習に使った形', '学習に使った形だけ'), ('全部の形', '全部の形'), ('学習していない形', '学習していない形だけ'),
        ('L 字だけ', 'L 字だけ'), ('楕円体だけ', '楕円体だけ')]
fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=200)
y = np.arange(len(rows))[::-1]
for yi, (lab, k) in zip(y, rows):
    a, b = P['test_set'][k]['learned'], P['test_set'][k]['rule']
    ax.plot([a, b], [yi, yi], color='#cccccc', lw=3, zorder=1)
    ax.plot(a, yi, 'o', ms=13, color=C1, mec='white', mew=2, zorder=3)
    ax.plot(b, yi, 'o', ms=13, color=C2, mec='white', mew=2, zorder=3)
    lo, hi = (a, b) if a < b else (b, a)
    ax.text(lo - 1.6, yi, f'{lo:.0f}%', ha='right', va='center', fontsize=13, color=INK)
    ax.text(hi + 1.6, yi, f'{hi:.0f}%', ha='left', va='center', fontsize=13, color=INK)
ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows], fontsize=14, color=INK)
ax.set_xlim(50, 106); ax.set_ylim(-0.6, len(rows) - 0.2)
ax.plot([], [], 'o', ms=11, color=C1, label='学習した把持'); ax.plot([], [], 'o', ms=11, color=C2, label='ルールの把持')
ax.legend(loc='lower left', fontsize=13, frameon=False)
ax.set_xlabel('掴めた割合 [%]', fontsize=13, color=MUTED)
ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
fig.tight_layout(); fig.savefig(OUT / 'test_set.png', bbox_inches='tight'); plt.close(fig)

# ---- 2. best of k sets: how often "100%" can be reported
ks = ['1', '3', '5', '10']
fig, ax = plt.subplots(figsize=(7, 4.4), dpi=200)
v = [100 * P['best_of'][k]['p_100'] for k in ks]
ax.bar(range(len(ks)), v, width=0.62, color=[BASE] + [C1] * 3, edgecolor='white', linewidth=2)
for i, vi in enumerate(v):
    ax.text(i, vi + 2, f'{vi:.0f}%', ha='center', fontsize=15, color=INK)
ax.set_xticks(range(len(ks))); ax.set_xticklabels([f'{k} セット' for k in ks], fontsize=14, color=INK)
ax.set_ylim(0, 108); ax.set_ylabel('「100% 成功」と言える割合', fontsize=14, color=MUTED)
ax.set_xlabel('10 回の試行を何セットやって、一番良いのを見せたか', fontsize=13, color=MUTED)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
fig.tight_layout(); fig.savefig(OUT / 'best_of.png', bbox_inches='tight'); plt.close(fig)

# ---- 3. comparing two methods: wrong / tie by number of trials
ns = ['10', '20', '50', '100', '300']
fig, ax = plt.subplots(figsize=(7, 4.4), dpi=200)
w = [100 * P['compare'][n]['wrong'] for n in ns]; t = [100 * P['compare'][n]['tie'] for n in ns]
x = np.arange(len(ns))
ax.bar(x, w, width=0.62, color=C2, edgecolor='white', linewidth=2, label='逆の結論（劣る方が上）')
ax.bar(x, t, bottom=w, width=0.62, color=BASE, edgecolor='white', linewidth=2, label='同点')
for xi, wi, ti in zip(x, w, t):
    if wi >= 3: ax.text(xi, wi / 2, f'{wi:.0f}%', ha='center', va='center', fontsize=13, color='white')
    ax.text(xi, wi + ti + 1.2, f'計 {wi + ti:.0f}%', ha='center', fontsize=13, color=INK)
ax.set_xticks(x); ax.set_xticklabels([f'{n} 回' for n in ns], fontsize=14, color=INK)
ax.set_ylim(0, 50); ax.set_ylabel('正しい結論にならない割合 [%]', fontsize=13, color=MUTED)
ax.set_xlabel('各手法を何回試したか', fontsize=13, color=MUTED)
ax.legend(loc='upper right', fontsize=13, frameon=False)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
fig.tight_layout(); fig.savefig(OUT / 'compare.png', bbox_inches='tight'); plt.close(fig)

# ---- 4. zero failures in n trials: exact 95% upper bound vs the rule of three
n = np.logspace(1, np.log10(3000), 200)
exact = 1 - 0.05 ** (1 / n)                         # Clopper-Pearson upper bound with 0 failures
assert np.allclose(exact[[0]], beta.ppf(0.95, 1, 10))
fig, ax = plt.subplots(figsize=(7.4, 4.6), dpi=200)
ax.plot(n, 100 * 3 / n, color=BASE, lw=2, ls=(0, (4, 3)), label='3 ÷ 回数（3 の法則）')
ax.plot(n, 100 * exact, color=C1, lw=2.5, label='正確な 95% 上限')
for k in ['10', '20', '100', '300', '1000', '3000']:
    u = 100 * P['zero_fail'][k]
    ax.plot(int(k), u, 'o', ms=9, color=C1, mec='white', mew=2, zorder=3)
    lab = f'{u:.0f}%' if u >= 0.95 else f'{u:.1f}%'
    ax.annotate(lab, (int(k), u), xytext=(6, 6), textcoords='offset points', fontsize=13, color=INK)
ax.annotate('20 回失敗なしでも\n14% までありうる', (20, 100 * P['zero_fail']['20']), xytext=(60, 25),
            fontsize=14, color=INK, arrowprops=dict(arrowstyle='->', color=INK, lw=1.2))
ax.set_xscale('log'); ax.set_yscale('log')
ax.set_xticks([10, 20, 100, 300, 1000, 3000]); ax.set_xticklabels(['10', '20', '100', '300', '1000', '3000'])
ax.set_yticks([0.1, 0.3, 1, 3, 10, 30]); ax.set_yticklabels(['0.1%', '0.3%', '1%', '3%', '10%', '30%'])
ax.set_xlabel('1 度も失敗せずに試した回数', fontsize=13, color=MUTED)
ax.set_ylabel('本当の失敗率は、ここまでありうる', fontsize=13, color=MUTED)
ax.legend(loc='lower left', fontsize=13, frameon=False)
ax.grid(True, which='major', color=GRID); ax.set_axisbelow(True); style(ax)
fig.tight_layout(); fig.savefig(OUT / 'zero_fail.png', bbox_inches='tight'); plt.close(fig)

# ---- 5. #7 gaits run 1000 times: cumulative falls
cases = [('rl_flat', '押される 30 N', '平地だけで練習・押される', C2),
         ('rl_random', '押される 30 N', '色々な条件で練習・押される', C1),
         ('rl_random', '滑る床 (摩擦 0.3)', '色々な条件で練習・滑る床', C3),
         ('hand', '押される 30 N', '人が設計・押される', C4)]
fig, ax = plt.subplots(figsize=(7.6, 4.4), dpi=200)
ax.axvspan(0, 20, color=BASE, alpha=0.18, lw=0)
ax.text(24, 58, '第 7 回で\n試した 20 回', fontsize=13, color=MUTED, va='top')
for ctrl, cond, lab, col in cases:
    rs = [r for r in LR if r['controller'] == ctrl and r['cond'] == cond]
    rs.sort(key=lambda r: r['seed'])
    c = np.cumsum([r['fell'] for r in rs])
    ax.step(np.arange(1, len(c) + 1), c, where='post', color=col if c[-1] else BASE, lw=2.2, clip_on=False)
    if c[-1]:
        ax.text(len(c) - 10, c[-1] + 2, f'{lab}：{c[-1]} 回（{100 * c[-1] / len(c):.1f}%）', ha='right', va='bottom', fontsize=13, color=INK)
ax.text(990, 3.5, 'ほかの 3 つ：0 回', ha='right', va='bottom', fontsize=13, color=INK)
ax.set_xlim(0, 1000); ax.set_ylim(0, 75)
ax.set_xlabel('試した回数', fontsize=13, color=MUTED); ax.set_ylabel('転んだ回数（累計）', fontsize=13, color=MUTED)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); style(ax)
fig.tight_layout(); fig.savefig(OUT / 'long_run.png', bbox_inches='tight'); plt.close(fig)

f20 = {c[0] + c[1]: sum(r['fell'] for r in sorted([r for r in LR if r['controller'] == c[0] and r['cond'] == c[1]], key=lambda r: r['seed'])[:20]) for c in cases}
print('falls in first 20:', f20)

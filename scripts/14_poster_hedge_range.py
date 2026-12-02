"""Hedge range chart in the same style as the other poster figures (two panels, vertical, Arial 14/12/10, boxed axes, framed legend)."""
import sys, os, warnings; warnings.filterwarnings('ignore')
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from paths import POSTER
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import logging; logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
from core import D
BLUE = '#3976af'; ORANGE = '#ef8636'; GRAY = '#7f7f7f'
plt.style.use('default')
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Liberation Sans', 'DejaVu Sans'], 'font.size': 10, 'axes.titlesize': 12,
                     'axes.titleweight': 'normal', 'axes.labelsize': 12, 'xtick.labelsize': 10, 'ytick.labelsize': 10, 'figure.titlesize': 14,
                     'legend.fontsize': 10, 'lines.linewidth': 2.5, 'axes.grid': False})
TONS = {'A': 150 / 0.82 / 2000, 'U': 150 / 0.46 / 2000}
Wk = pd.concat({'A': D['ammonia'], 'U': D['Spot'], 'G': D['nat gas'], 'UF': D['Sheet1']}, axis=1, sort=True)
def hedge_sets(prod, insts, k=13):
    ch = Wk[[prod] + insts].dropna().diff(k).dropna()
    out = {'No hedge': ch[prod].values * TONS[prod]}; rm = {}
    for inst in insts:
        h = np.cov(ch[prod], ch[inst])[0, 1] / np.var(ch[inst], ddof=1)
        out[inst] = (ch[prod] - h * ch[inst]).values * TONS[prod]; rm[inst] = 1 - out[inst].var() / out['No hedge'].var()
    return out, rm, ch.index[0].year, ch.index[-1].year
U, rmU, u0, u1 = hedge_sets('U', ['G', 'UF']); A, rmA, a0, a1 = hedge_sets('A', ['G'])
NAME = {'No hedge': 'No hedge', 'G': 'Henry Hub\nfutures hedge', 'UF': 'Urea futures\nhedge'}
money = lambda v: ('−' if v < 0 else '+') + f'${abs(v):.0f}'
fig, axes = plt.subplots(1, 2, figsize=(11, 4.9), sharey=True, gridspec_kw=dict(width_ratios=[3, 2]))
for ax, sets, rm, col, ttl in [(axes[0], U, rmU, ORANGE, f'Urea ({u0}–{u1})'), (axes[1], A, rmA, BLUE, f'Ammonia ({a0}–{a1})')]:
    labels = []
    for i, (k, g) in enumerate(sets.items()):
        lo, med, hi = np.percentile(g, [10, 50, 90])
        ax.bar(i, hi - lo, bottom=lo, width=0.55, color=col, alpha=0.45, edgecolor='black', lw=1.2)
        ax.plot([i - 0.275, i + 0.275], [med, med], color='black', lw=2)
        ax.text(i, hi + 1.2, money(hi), ha='center', va='bottom', fontsize=10)
        ax.text(i, lo - 1.2, money(lo), ha='center', va='top', fontsize=10)
        labels.append(NAME[k] + ('' if k == 'No hedge' else f'\nremoves {rm[k] * 100:.0f}% of risk'))
    ax.set_xticks(range(len(sets))); ax.set_xticklabels(labels); ax.set_xlim(-0.6, len(sets) - 0.4)
    ax.axhline(0, color=GRAY, lw=1); ax.set_title(ttl)
axes[0].set_ylabel('3-month cost change ($/acre)'); axes[0].set_ylim(-32, 30)
axes[0].yaxis.set_major_formatter(FuncFormatter(lambda v, p: money(v) if v else '\\$0'))
fig.suptitle('Nitrogen Cost Change per Acre Over 3 Months, With and Without a Hedge')
fig.legend(handles=[Patch(facecolor=GRAY, alpha=0.45, edgecolor='black', label='Middle 80% of 3-month periods (10th–90th pct)'),
                    Line2D([], [], color='black', lw=2, label='Median')],
           loc='lower center', bbox_to_anchor=(0.5, -0.07), ncol=2, frameon=True)
fig.tight_layout(); fig.savefig(f'{POSTER}/impact_hedge_range.png', dpi=200, bbox_inches='tight')
print({k: [round(x, 1) for x in np.percentile(v, [10, 50, 90])] for k, v in U.items()}, {k: [round(x, 1) for x in np.percentile(v, [10, 50, 90])] for k, v in A.items()})

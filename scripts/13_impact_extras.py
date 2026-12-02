"""Research Impact panel: (1) 3-month nitrogen cost change per acre with and without a hedge; (2) indexed prices showing what U.S. gas misses."""
import sys, os, json, warnings; warnings.filterwarnings('ignore')
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import logging; logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
from core import D, M as M0
from eu import EU
from paths import POSTER as OUT
BLUE = '#3976af'; ORANGE = '#ef8636'; RED = '#c03d3e'; PURPLE = '#8d69b8'; DARK = '#333333'; GRAY = '#7f7f7f'
plt.style.use('default')
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Liberation Sans', 'DejaVu Sans'], 'font.size': 10, 'axes.titlesize': 12,
                     'axes.titleweight': 'normal', 'axes.labelsize': 12, 'xtick.labelsize': 10, 'ytick.labelsize': 10, 'figure.titlesize': 14,
                     'legend.fontsize': 10, 'lines.linewidth': 2.5, 'axes.grid': False})
TONS = {'A': 150 / 0.82 / 2000, 'U': 150 / 0.46 / 2000}
Wk = pd.concat({'A': D['ammonia'], 'U': D['Spot'], 'G': D['nat gas'], 'UF': D['Sheet1']}, axis=1, sort=True)
R = {}
def hedge_sets(prod, insts, k=13):
    sub = Wk[[prod] + insts].dropna(); ch = sub.diff(k).dropna()           # $ changes over k weeks (all start weeks)
    out = {'No hedge': ch[prod].values * TONS[prod]}; rm = {}
    for inst in insts:
        h = np.cov(ch[prod], ch[inst])[0, 1] / np.var(ch[inst], ddof=1)    # minimum-variance hedge ratio (tons of product per unit of contract, $ terms)
        hedged = (ch[prod] - h * ch[inst]).values * TONS[prod]
        out[inst] = hedged; rm[inst] = 1 - hedged.var() / out['No hedge'].var()
    return out, rm, [str(ch.index[0].date()), str(ch.index[-1].date())], len(ch)
U, rmU, spU, nU = hedge_sets('U', ['G', 'UF']); A, rmA, spA, nA = hedge_sets('A', ['G'])
R['urea'] = dict(removed=rmU, span=spU, n=nU, sd={k: float(v.std()) for k, v in U.items()}, p10_p90={k: [float(np.percentile(v, 10)), float(np.percentile(v, 90))] for k, v in U.items()})
R['ammonia'] = dict(removed=rmA, span=spA, n=nA, sd={k: float(v.std()) for k, v in A.items()}, p10_p90={k: [float(np.percentile(v, 10)), float(np.percentile(v, 90))] for k, v in A.items()})
print(json.dumps(R, indent=1, default=float))

# ---------- Figure A: hedged vs unhedged ----------
NAME = {'No hedge': 'No hedge', 'G': 'Henry Hub\nfutures hedge', 'UF': 'Urea futures\nhedge'}
fig, axes = plt.subplots(1, 2, figsize=(11, 4.9), sharey=True, gridspec_kw=dict(width_ratios=[3, 2]))
for ax, sets, rm, col, ttl in [(axes[0], U, rmU, ORANGE, f'Urea ({spU[0][:4]}–{spU[1][:4]})'), (axes[1], A, rmA, BLUE, f'Ammonia ({spA[0][:4]}–{spA[1][:4]})')]:
    keys = list(sets); groups = [sets[k] for k in keys]; pos = list(range(len(keys)))
    ax.boxplot(groups, positions=pos, widths=0.55, patch_artist=True, whis=1.5, showfliers=True,
               medianprops=dict(color='black', lw=2), boxprops=dict(facecolor=col, alpha=0.45, edgecolor='black', lw=1.2),
               whiskerprops=dict(color='black', lw=1.2), capprops=dict(color='black', lw=1.2),
               flierprops=dict(marker='o', markersize=4, markerfacecolor='white', markeredgecolor=col, markeredgewidth=1.0, alpha=0.7))
    labels = []
    for k, g in zip(keys, groups):
        ax.plot([keys.index(k)], [g.mean()], marker='D', ms=8, color='white', markeredgecolor='black', markeredgewidth=1.5, zorder=4)
        labels.append(NAME[k] + ('' if k == 'No hedge' else f'\nremoves {rm[k] * 100:.0f}% of risk'))
    ax.set_xticks(pos); ax.set_xticklabels(labels); ax.axhline(0, color=GRAY, lw=1); ax.set_title(ttl)
axes[0].set_ylabel('3-month cost change ($/acre)')
axes[0].yaxis.set_major_formatter(FuncFormatter(lambda v, p: ('−' if v < 0 else ('+' if v > 0 else '')) + '\\$' + f'{abs(v):.0f}'))
fig.suptitle('Nitrogen Cost Change per Acre Over 3 Months, With and Without a Hedge')
fig.legend(handles=[Patch(facecolor=GRAY, alpha=0.45, edgecolor='black', label='Middle 50% (25th–75th pct)'), Line2D([], [], color='black', lw=2, label='Median'),
                    Line2D([], [], marker='D', color='white', markeredgecolor='black', markeredgewidth=1.5, ms=8, lw=0, label='Mean'),
                    Line2D([], [], color='black', lw=1.2, label='Whiskers (within 1.5× box height)'),
                    Line2D([], [], marker='o', color='white', markeredgecolor=GRAY, markeredgewidth=1.2, ms=5, lw=0, label='Outlier weeks')],
           loc='lower center', bbox_to_anchor=(0.5, -0.07), ncol=5, frameon=True)
fig.tight_layout(); fig.savefig(f'{OUT}/impact_hedged_vs_unhedged.png', dpi=200, bbox_inches='tight'); plt.close(fig)

# ---------- Figure B: indexed prices ----------
Mi = M0[['G', 'A', 'U']].copy(); Mi['E'] = EU.reindex(Mi.index)
Mi = Mi.loc['2017-01-01':]; idx = Mi / Mi.iloc[0] * 100
fig, ax = plt.subplots(figsize=(11, 4.6))
ax.axvspan(pd.Timestamp('2021-06-01'), pd.Timestamp('2022-12-31'), color=GRAY, alpha=0.12, lw=0)
ax.axvspan(pd.Timestamp('2026-03-01'), pd.Timestamp('2026-07-31'), color=GRAY, alpha=0.12, lw=0)
for c, lab, col, ls in [('E', 'European gas', PURPLE, '-'), ('A', 'Ammonia', BLUE, '-'), ('U', 'Urea', RED, '-'), ('G', 'Henry Hub (U.S. gas)', DARK, '--')]:
    s = idx[c].dropna(); ax.plot(s.index, s.values, color=col, ls=ls, lw=2.2, label=lab)
ax.set_yscale('log'); ax.set_yticks([25, 50, 100, 200, 400, 800]); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f'{v:.0f}'))
ax.axhline(100, color=GRAY, lw=1)
ax.set_ylabel('Price index (Jan 2017 = 100, log scale)'); ax.set_xlabel('Month')
ax.xaxis.set_major_locator(mdates.YearLocator(1)); ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
ax.text(pd.Timestamp('2022-03-15'), 2050, '2021–22 global\ngas shock', ha='center', va='top', fontsize=10, color=DARK)
ax.text(pd.Timestamp('2026-05-01'), 2050, '2026 Strait of\nHormuz closure', ha='center', va='top', fontsize=10, color=DARK)
ax.set_ylim(18, 2200); ax.set_xlim(pd.Timestamp('2016-12-01'), pd.Timestamp('2027-01-31'))
ax.legend(loc='upper left', ncol=2, frameon=True)
fig.suptitle('Fertilizer Spikes Tracked Global Gas and Supply Shocks More Than U.S. Gas')
fig.tight_layout(); fig.savefig(f'{OUT}/next_steps_prices.png', dpi=200, bbox_inches='tight'); plt.close(fig)
json.dump(R, open(os.path.join(__import__('paths').RES, 'results_impact.json'), 'w'), indent=1, default=float); print('ok')

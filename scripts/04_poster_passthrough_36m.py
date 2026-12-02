"""Original row-1 layout (percent and dollar pass-through, ammonia and urea overlaid), extended from 18 to 36 months. Same local-projection model."""
import sys, os, json
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import logging; logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
from core import M, lp2, Z90
from paths import POSTER as OUT, RES
BLUE = '#3976af'; RED = '#c03d3e'; GRAY = '#7f7f7f'; DARK = '#333333'
plt.style.use('default')
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Liberation Sans', 'DejaVu Sans'], 'font.size': 10, 'axes.titlesize': 12,
                     'axes.titleweight': 'normal', 'axes.labelsize': 12, 'xtick.labelsize': 10, 'ytick.labelsize': 10, 'figure.titlesize': 14,
                     'legend.fontsize': 10, 'lines.linewidth': 2.5, 'axes.grid': False})
H = 36; hs = np.arange(H + 1); COL = {'A': BLUE, 'U': RED}; NAME = {'A': 'Ammonia', 'U': 'Urea'}; R = {}
fig, axes = plt.subplots(1, 2, figsize=(11, 4.9))
for ax, kind in zip(axes, ['pct', 'usd']):
    for nm in 'AU':
        r = [lp2(M, nm, h, kind) for h in hs]
        b = np.array([x[0] for x in r]); s = np.array([x[1] for x in r]); n = [x[2] for x in r]
        R[f'{nm}_{kind}'] = dict(h=hs.tolist(), b=b.tolist(), lo=(b - Z90 * s).tolist(), hi=(b + Z90 * s).tolist(), n=n)
        ax.fill_between(hs, b - Z90 * s, b + Z90 * s, color=COL[nm], alpha=0.14, lw=0)
        ax.plot(hs, b, color=COL[nm], label=NAME[nm])
    ax.axhline(0, color='black', lw=1)
    ax.set_xticks(range(0, H + 1, 6)); ax.set_xlim(-1, H + 1); ax.set_xlabel('Months after a gas price change')
axes[0].axhline(1, color=DARK, lw=1, ls='--')
axes[0].set_title('Percent pass-through'); axes[0].set_ylabel('% change in price per 1% change in gas')
axes[1].set_title('Dollar pass-through'); axes[1].set_ylabel('\\$/ton per \\$1/MMBtu gas change')
axes[1].yaxis.set_major_formatter(FuncFormatter(lambda v, p: ('\u2212' if v < 0 else '') + '\\$' + f'{abs(v):,.0f}'))
for ax in axes: ax.legend(loc='upper left')
fig.suptitle('How Ammonia and Urea Prices Respond to a Natural Gas Price Change (90% Bands)')
fig.tight_layout(); fig.savefig(f'{OUT}/fig1_passthrough_poster.png', dpi=200, bbox_inches='tight')
json.dump(R, open(f'{RES}/results_fig1_poster.json', 'w'), indent=1)
for k, d in R.items():
    b = np.array(d['b']); lo = np.array(d['lo']); hi = np.array(d['hi'])
    sig = [h for h in range(H + 1) if lo[h] > 0]
    print(k, 'n at 0/18/36:', d['n'][0], d['n'][18], d['n'][36], '| peak 0-18: %.2f at %d' % (b[:19].max(), b[:19].argmax()),
          '| b at 18/24/30/36:', np.round(b[[18, 24, 30, 36]], 2), '| band>0 after 18:', [h for h in sig if h > 18])

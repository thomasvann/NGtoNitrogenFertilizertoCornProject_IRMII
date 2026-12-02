"""Figure 12: corn response to an ammonia or urea price change (local projections, Henry Hub controlled)."""
import sys, os, json
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import logging; logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
from core import M, lp2, Z90
from paths import FIG as OUT, RES
BLUE = '#3976af'; ORANGE = '#ef8636'; DARK = '#333333'; GRAY = '#7f7f7f'
plt.style.use('default')
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Liberation Sans', 'DejaVu Sans'], 'font.size': 10, 'axes.titlesize': 12,
                     'axes.titleweight': 'normal', 'axes.labelsize': 12, 'xtick.labelsize': 10, 'ytick.labelsize': 10, 'figure.titlesize': 14,
                     'legend.fontsize': 10, 'lines.linewidth': 2.5, 'lines.markersize': 8, 'axes.grid': False})
yr = lambda ys: (lambda m: m.year in ys)
hc = np.arange(25); R = {}
fig, axes = plt.subplots(1, 2, figsize=(11, 4.9), sharey=True)
for ax, shock, nm, c in [(axes[0], 'A', 'Ammonia', BLUE), (axes[1], 'U', 'Urea', ORANGE)]:
    r = [lp2(M, 'C', h, shock=shock, controls=['G']) for h in hc]
    r2 = [lp2(M, 'C', h, shock=shock, controls=['G'], drop=yr([2021, 2022, 2023])) for h in hc]
    b = np.array([x[0] for x in r]); s = np.array([x[1] for x in r]); b2 = np.array([x[0] for x in r2])
    R[shock] = dict(h=hc.tolist(), b=b.tolist(), lo=(b - Z90 * s).tolist(), hi=(b + Z90 * s).tolist(), n=[x[2] for x in r], b_no2123=b2.tolist(), n_no2123=[x[2] for x in r2])
    ax.fill_between(hc, b - Z90 * s, b + Z90 * s, color=c, alpha=0.18, lw=0, label='90% band')
    ax.plot(hc, b, color=c, marker='o', ms=5, label='All months')
    ax.plot(hc, b2, color=DARK, lw=1.8, ls='--', marker='o', ms=4, label='Without 2021–2023')
    ax.axhline(0, color=GRAY, lw=1); ax.set_xticks(range(0, 25, 6))
    ax.set_title(f'After a 1% {nm.lower()} price change'); ax.set_xlabel(f'Months after {nm.lower()} price change')
    ax.legend(loc='upper left')
axes[0].set_ylabel('% change in corn price')
fig.suptitle('Corn Price Response to Ammonia and Urea Price Changes, Controlling for Henry Hub')
fig.tight_layout(); fig.savefig(f'{OUT}/fig12_fertilizer_to_corn.png', dpi=200, bbox_inches='tight')
json.dump(R, open(f'{RES}/results_fert_to_corn.json', 'w'), indent=1)
print('done')

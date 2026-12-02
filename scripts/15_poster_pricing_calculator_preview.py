"""Next-steps figure: illustrative hedge payoffs for a urea buyer, option priced with Black-76 using volatility from the Bloomberg urea futures series."""
import sys, os, json, warnings; warnings.filterwarnings('ignore')
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from paths import POSTER, RES
import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from scipy.stats import norm
import logging; logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
from core import D
BLUE = '#3976af'; ORANGE = '#ef8636'; DARK = '#333333'; GRAY = '#7f7f7f'
plt.style.use('default')
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Liberation Sans', 'DejaVu Sans'], 'font.size': 10, 'axes.titlesize': 12,
                     'axes.titleweight': 'normal', 'axes.labelsize': 12, 'xtick.labelsize': 10, 'ytick.labelsize': 10, 'figure.titlesize': 14,
                     'legend.fontsize': 10, 'lines.linewidth': 2.5, 'axes.grid': False})
uf = D['Sheet1'].dropna(); F0 = float(uf.iloc[-1]); asof = uf.index[-1].date()
sig = float(np.log(uf).diff().dropna().std() * np.sqrt(52)); T = 0.5; r = 0.04; K = F0
d1 = (np.log(F0 / K) + 0.5 * sig ** 2 * T) / (sig * np.sqrt(T)); d2 = d1 - sig * np.sqrt(T)
C = float(np.exp(-r * T) * (F0 * norm.cdf(d1) - K * norm.cdf(d2)))
TPA = 150 / 0.46 / 2000                                  # tons of urea per acre at 150 lb N
lo90, hi90 = F0 * np.exp(-1.2816 * sig * np.sqrt(T)), F0 * np.exp(1.2816 * sig * np.sqrt(T))
P = np.linspace(200, 700, 300)
fig, ax = plt.subplots(figsize=(11, 4.6))
ax.axvspan(lo90, hi90, color=GRAY, alpha=0.12, lw=0, label=f'Likely price range in 6 months (\\${lo90:.0f}–\\${hi90:.0f})')
ax.plot(P, TPA * P, color=DARK, label='No hedge: pay the market price')
ax.plot(P, np.full_like(P, TPA * F0), color=BLUE, label=f'Futures or forward: lock in \\${F0:.0f}/ton')
ax.plot(P, TPA * (np.minimum(P, K) + C), color=ORANGE, label=f'Call option: cap at \\${K:.0f}/ton for a \\${C:.0f}/ton premium')
ax.axvline(F0, color=GRAY, lw=1, ls=':')
ax.text(F0 + 4, TPA * 205, f'Futures price\n{asof:%b %Y}', fontsize=10, color=DARK, va='bottom')
ax.set_xlabel('Urea price when the fertilizer is bought ($/ton)'); ax.set_ylabel('Urea cost ($/acre)')
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f'\\${v:.0f}')); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f'\\${v:.0f}'))
ax.set_xlim(200, 700); ax.set_ylim(TPA * 190, TPA * 720)
ax.legend(loc='upper left', frameon=True)
fig.suptitle('Pricing Calculator Preview: Urea Cost per Acre Under Three Hedging Choices')
fig.tight_layout(); fig.savefig(f'{POSTER}/next_steps_payoff.png', dpi=200, bbox_inches='tight')
out = dict(F0=F0, asof=str(asof), vol=sig, T=T, r=r, premium=C, tons_per_acre=TPA, lock_per_acre=TPA * F0, cap_per_acre=TPA * (K + C), range=[lo90, hi90])
json.dump(out, open(f'{RES}/results_payoff.json', 'w'), indent=1); print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in out.items()})

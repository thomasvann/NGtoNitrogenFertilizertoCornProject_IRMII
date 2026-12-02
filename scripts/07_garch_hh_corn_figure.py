"""Figure 13: GARCH volatility and DCC correlation, Henry Hub vs front-month corn futures (weekly)."""
import os, sys, json
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as mdates
import logging; logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
from paths import FIG as OUT, RES, TMP
BLUE = '#3976af'; GREEN = '#519e3e'; PURPLE = '#8d69b8'; DARK = '#333333'; GRAY = '#7f7f7f'
plt.style.use('default')
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Liberation Sans', 'DejaVu Sans'], 'font.size': 10, 'axes.titlesize': 12,
                     'axes.titleweight': 'normal', 'axes.labelsize': 12, 'xtick.labelsize': 10, 'ytick.labelsize': 10, 'figure.titlesize': 14,
                     'legend.fontsize': 10, 'lines.linewidth': 2.5, 'lines.markersize': 8, 'axes.grid': False})
S = np.load(f'{TMP}/garch_series.npy', allow_pickle=True).item(); res = json.load(open(f'{RES}/results_garch_ng_corn.json'))
idx = pd.to_datetime(S['idx'])
fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.9))
a1.plot(idx, np.sqrt(S['s2G'] * 52), color=BLUE, lw=1.8, label='Henry Hub')
a1.plot(idx, np.sqrt(S['s2C'] * 52), color=GREEN, lw=1.8, label='Corn (front-month futures)')
a1.set_title('Volatility from GARCH(1,1)'); a1.set_ylabel('Annualized volatility (%)'); a1.set_ylim(0, None); a1.legend(loc='upper left')
rho_c = res['corr_weekly']['HH_corn']
a2.plot(idx, S['rho'], color=PURPLE, lw=1.6, label='DCC correlation')
a2.axhline(rho_c, color=DARK, lw=1.8, ls='--', label=f'Constant correlation ({rho_c:.2f})')
a2.axhline(0, color=GRAY, lw=1)
a2.set_title('Henry Hub–corn correlation from DCC-GARCH'); a2.set_ylabel('Weekly correlation'); a2.set_ylim(-0.6, 0.6); a2.legend(loc='upper left')
for ax in (a1, a2):
    ax.xaxis.set_major_locator(mdates.YearLocator(2)); ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y')); ax.set_xlabel('Week')
fig.suptitle('Henry Hub vs Corn Futures: GARCH Volatility and Correlation, Weekly 2016–2026')
fig.tight_layout(); fig.savefig(f'{OUT}/fig13_garch_hh_corn.png', dpi=200, bbox_inches='tight'); print('ok')

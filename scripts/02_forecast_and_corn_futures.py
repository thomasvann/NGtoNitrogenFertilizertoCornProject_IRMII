"""Figure 10 (forecast from Aug 2026) and Figure 11 (ammonia and urea vs corn prices and futures).
Reads data/UFC1_1.xlsx and data/BloombergData.xlsx (see src/paths.py)."""
import sys, os, json
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import logging; logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter, FixedLocator, NullLocator
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from load import load
from core import M as M0, W
from forecast import forecast, backtest

from paths import FIG as OUT, RES, BBG_XLSX as BBG

BLUE = '#3976af'; ORANGE = '#ef8636'; GREEN = '#519e3e'; DARK = '#333333'; GRAY = '#7f7f7f'
plt.style.use('default')
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Liberation Sans', 'DejaVu Sans'], 'font.size': 10, 'axes.titlesize': 12, 'axes.titleweight': 'normal', 'axes.labelsize': 12,
                     'xtick.labelsize': 10, 'ytick.labelsize': 10, 'figure.titlesize': 14, 'legend.fontsize': 10,
                     'lines.linewidth': 2.5, 'lines.markersize': 8, 'axes.grid': False,
                     'axes.prop_cycle': matplotlib.cycler(color=[BLUE, ORANGE, GREEN])})
USD = FuncFormatter(lambda v, p: f'\\${v:,.0f}')
def save(fig, name, title):
    fig.suptitle(title); fig.tight_layout(); fig.savefig(f'{OUT}/{name}.png', dpi=200, bbox_inches='tight'); plt.close(fig)

M = M0.copy(); NAMES = {'A': 'Ammonia', 'U': 'Urea'}; COL = {'A': BLUE, 'U': ORANGE}
RES = {}

# ---------------- Figure 10: forecast ----------------
FC = {nm: forecast(M, nm, K=12) for nm in 'AU'}
BT = {nm: backtest(M, nm) for nm in 'AU'}
fig, axes = plt.subplots(1, 3, figsize=(13.5, 5.0), gridspec_kw=dict(width_ratios=[1.25, 1.25, 1]))
start = pd.Timestamp('2023-01-01'); T = M.index[-1]
for ax, nm in zip(axes[:2], 'AU'):
    hist = M.loc[start:, nm]; f = FC[nm]
    ax.fill_between(f.month, f.lo, f.hi, color=COL[nm], alpha=0.18, lw=0, label='90% forecast band')
    ax.plot(hist.index, hist.values, color=COL[nm], marker='o', ms=4.5, label='Actual (monthly average)')
    fx = [T] + list(f.month); fy = [M.loc[T, nm]] + list(f['median'])
    ax.plot(fx, fy, color=COL[nm], ls='--', marker='o', ms=4.5, markerfacecolor='white', label='Forecast')
    ax.axhline(M.loc[T, nm], color=GRAY, lw=1.2, ls=':', label='No change from Jul 2026')
    ax.axvline(T, color=GRAY, lw=1)
    ax.set_title(NAMES[nm]); ax.yaxis.set_major_formatter(USD); ax.set_xlabel('Month')
    ax.xaxis.set_major_locator(mdates.YearLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    ax.legend(loc='upper left', fontsize=10)
    RES[f'forecast_{nm}'] = dict(origin=str(T.date()), last_actual=float(M.loc[T, nm]),
                                 rows=[dict(month=str(r.month.date()), median=float(r.median), lo=float(r.lo), hi=float(r.hi), n=int(r.n),
                                            mean_log_change=float(r.mean_log), se_log=float(r.se)) for r in f.itertuples()])
axes[0].set_ylabel('\\$/ton')
ax = axes[2]
ks = [1, 3, 6, 12]
for nm in 'AU':
    s = BT[nm][1]
    ax.plot(range(len(ks)), s.loc[ks, 'ratio'].values, color=COL[nm], marker='o', label=NAMES[nm])
    RES[f'backtest_{nm}'] = s.reset_index().to_dict('list')
ax.axhline(1, color=GRAY, lw=1.2, ls=':')
ax.set_xticks(range(len(ks))); ax.set_xticklabels([f'{k} mo' for k in ks]); ax.set_xlabel('Forecast horizon')
ax.set_ylabel('Forecast error ÷ no-change error\n(below 1 = model better)'); ax.set_title('Backtest, Jan 2022–Jul 2026')
ax.legend(loc='upper left')
save(fig, 'fig10_forecast', 'Ammonia and Urea Price Forecast From the Pass-Through Regressions, Aug 2026–Jul 2027')

# ---------------- Figure 11: vs corn ----------------
B = load(BBG)
fut = B['corn price futures'].dropna() / 100           # $/bu, daily, Oct 30 2025 – Nov 20 2026
fut_m = fut.resample('MS').mean()
front_m = M['C'] / 100                                    # front-month corn, monthly avg of weekly ($/bu)
fig, axes = plt.subplots(1, 3, figsize=(13.5, 5.0), gridspec_kw=dict(width_ratios=[1.3, 1, 1]))
# Panel A: indexed levels
ax = axes[0]
idx = (M[['A', 'U', 'C']] / M[['A', 'U', 'C']].iloc[0] * 100)
ax.plot(idx.index, idx.A, color=BLUE, lw=2, label='Ammonia')
ax.plot(idx.index, idx.U, color=ORANGE, lw=2, label='Urea')
ax.plot(idx.index, idx.C, color=GREEN, lw=2, label='Corn (front-month futures)')
ax.axhline(100, color=GRAY, lw=1)
ax.set_yscale('log'); ax.yaxis.set_major_locator(FixedLocator([50, 100, 200, 400])); ax.yaxis.set_minor_locator(NullLocator())
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f'{v:g}'))
ax.set_ylabel('Index, Aug 2016 = 100 (log scale)'); ax.set_xlabel('Month'); ax.set_title('Prices, Aug 2016–Jul 2026')
ax.xaxis.set_major_locator(mdates.YearLocator(2)); ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
ax.legend(loc='upper left')
RES['index_latest'] = {k: float(idx[k].iloc[-1]) for k in 'AUC'}
# 6-month change correlations
ch = np.log(M[['A', 'U', 'C']]).diff(6).dropna()
RES['corr_6m_changes'] = dict(ammonia_corn=float(ch.A.corr(ch.C)), urea_corn=float(ch.U.corr(ch.C)))
# Panels B, C: bushels per ton, Nov 2025 – Nov 2026
win = pd.date_range('2025-11-01', '2026-11-01', freq='MS')
for ax, nm in zip(axes[1:], 'AU'):
    act = M[nm].reindex(win)                               # actual monthly fertilizer (NaN after Jul 2026)
    f = FC[nm].set_index('month').reindex(win)
    r_front = act / front_m.reindex(win)
    r_fut = act / fut_m.reindex(win)
    p_mid = f['median'] / fut_m.reindex(win); p_lo = f['lo'] / fut_m.reindex(win); p_hi = f['hi'] / fut_m.reindex(win)
    ax.fill_between(win, p_lo, p_hi, color=COL[nm], alpha=0.18, lw=0)
    ax.plot(win, r_front, color=COL[nm], marker='o', ms=6, label='÷ front-month corn')
    ax.plot(win, r_fut, color=COL[nm], ls='--', marker='s', ms=6, markerfacecolor='white', label='÷ deferred corn futures')
    pj = p_mid.copy(); pj.loc[T] = r_fut.loc[T]
    ax.plot(pj.index, pj.values, color=COL[nm], ls=':', marker='s', ms=6, markerfacecolor='white', label='Forecast ÷ deferred futures (90% band)')
    ax.axvline(T, color=GRAY, lw=1)
    ax.set_title(f'{NAMES[nm]} in bushels of corn per ton'); ax.set_xlabel('Month')
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10])); ax.xaxis.set_major_formatter(mdates.DateFormatter('%b\n%Y'))
    ax.legend(loc='upper left', fontsize=10)
    ax.set_ylim(0, max(np.nanmax(p_hi.values), np.nanmax(r_front.values)) * 1.5)
    RES[f'bu_per_ton_{nm}'] = dict(month=[str(d.date()) for d in win], fert_actual=act.tolist(), corn_front=front_m.reindex(win).tolist(),
                                    corn_deferred=fut_m.reindex(win).tolist(), ratio_front=r_front.tolist(), ratio_deferred=r_fut.tolist(),
                                    forecast_ratio=p_mid.tolist(), forecast_ratio_lo=p_lo.tolist(), forecast_ratio_hi=p_hi.tolist())
axes[1].set_ylabel('Bushels of corn per ton')
save(fig, 'fig11_vs_corn', 'Ammonia and Urea vs Corn Prices and Futures')

# corn futures summary
RES['corn_futures'] = dict(first=str(fut.index[0].date()), last=str(fut.index[-1].date()), last_price=float(fut.iloc[-1]),
                           monthly={str(k.date()): float(v) for k, v in fut_m.round(4).items()}, premium_vs_front_overlap=float((B['corn price futures'].dropna().reindex(B['Corn 1'].index).dropna()
                                                                                              - B['Corn 1'].reindex(B['corn price futures'].dropna().index).dropna()).mean() / 100))
json.dump(RES, open(os.path.join(__import__('paths').RES, 'results_forecast_corn.json'), 'w'), indent=1, default=str)
print('done')

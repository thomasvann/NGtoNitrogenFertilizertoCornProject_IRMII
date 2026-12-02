"""Checks whether the monthly gas-to-corn volatility lead is a calendar (seasonal) effect. Run after 08."""
import sys, os, json
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from paths import RES, TMP
import numpy as np, pandas as pd
from scipy import stats
from lp import ols
d = pd.read_pickle(f'{TMP}/monthly_vol.pkl'); rv = d['rv']; L = np.log(rv)
ann = rv * np.sqrt(12)
seas = ann.groupby(ann.index.month).mean().round(1); print('avg annualized realized vol by calendar month:\n', seas.T.to_string())
def lp_vol(L, y, x, h, nl=3, season=False, drop=False):
    cols = {'x': L[x]}
    for l in range(1, nl + 1): cols[f'x{l}'] = L[x].shift(l); cols[f'y{l}'] = L[y].shift(l)
    Z = pd.concat([L[y].shift(-h).rename('yy'), pd.DataFrame(cols)], axis=1).dropna()
    if drop:
        Z = Z[np.array([not any(m.year in (2021, 2022, 2023) for m in pd.date_range(t - pd.DateOffset(months=nl), t + pd.DateOffset(months=h), freq='ME')) for t in Z.index])]
    Xl = [np.ones(len(Z))] + [Z[c].values for c in cols]
    if season:  # calendar month of the outcome month (t+h) — removes the fixed seasonal volatility pattern
        mo = (Z.index + pd.DateOffset(months=h)).month; Xl += [(mo == m).astype(float) for m in range(2, 13)]
    X = np.column_stack(Xl); b, se, n = ols(Z.yy.values, X, h + 1); return float(b[1]), float(se[1]), int(n)
res = {}
for lab, kw in [('no season', {}), ('season dummies', dict(season=True)), ('season, no 2021-23', dict(season=True, drop=True))]:
    r = [lp_vol(L, 'C', 'G', h, **kw) for h in range(13)]; res[lab] = r
    print(f'{lab:20s} b:', [round(x[0], 2) for x in r], 'sig90:', [h for h, x in enumerate(r) if abs(x[0] / x[1]) > 1.645])
def granger(L, y, x, nl=3, season=False):
    Z = pd.concat({'y': L[y]} | {f'y{l}': L[y].shift(l) for l in range(1, nl + 1)} | {f'x{l}': L[x].shift(l) for l in range(1, nl + 1)}, axis=1).dropna()
    base = [np.ones(len(Z))] + [Z[f'y{l}'].values for l in range(1, nl + 1)]
    if season: base += [(Z.index.month == m).astype(float) for m in range(2, 13)]
    Xr = np.column_stack(base); Xu = np.column_stack([Xr] + [Z[f'x{l}'].values for l in range(1, nl + 1)])
    rss = lambda X: ((Z.y.values - X @ np.linalg.lstsq(X, Z.y.values, rcond=None)[0]) ** 2).sum()
    F = ((rss(Xr) - rss(Xu)) / nl) / (rss(Xu) / (len(Z) - Xu.shape[1])); return round(float(F), 2), round(float(1 - stats.f.cdf(F, nl, len(Z) - Xu.shape[1])), 3)
print('corn->gas vol Granger: no season', granger(L, 'G', 'C'), '| with season', granger(L, 'G', 'C', season=True))
print('gas->corn vol Granger: no season', granger(L, 'C', 'G'), '| with season', granger(L, 'C', 'G', season=True))
# share of months significant by chance
json.dump({k: v for k, v in res.items()} | {'seasonal_avg_vol': {str(k): v for k, v in seas.to_dict('index').items()}}, open(f'{RES}/results_monthly_vol_season.json', 'w'), indent=1)

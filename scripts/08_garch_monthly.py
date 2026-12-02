"""Monthly volatility links: Henry Hub vs front-month corn (and urea as the fertilizer step).
Monthly returns from month-end prices; monthly realized volatility = sqrt(sum of squared weekly log returns in the month)."""
import sys, os, json
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from paths import UFC_XLSX, RES, TMP
import numpy as np, pandas as pd
from scipy import stats
from scipy.optimize import minimize
from load import load; from lp import ols
D = load(UFC_XLSX)
P = pd.concat({'G': D['nat gas'], 'C': D['Corn 1'], 'U': D['Spot']}, axis=1)
Pw = P[['G', 'C']].dropna()
rw = 100 * np.log(Pw).diff().dropna()
rm = 100 * np.log(Pw.resample('ME').last()).diff().dropna()
rv = np.sqrt((rw ** 2).resample('ME').sum()).loc[rm.index]           # monthly realized vol, % per month
cnt = rw.resample('ME').count().loc[rm.index]
rv = rv[(cnt >= 3).all(axis=1)]
# urea realized vol (spot urea is weekly, rarely stale)
Pu = P[['G', 'C', 'U']].dropna(); rwu = 100 * np.log(Pu).diff().dropna()
rvu = np.sqrt((rwu ** 2).resample('ME').sum()); rvu = rvu[(rwu.resample('ME').count() >= 3).all(axis=1)]
out = {'n_months': int(len(rm)), 'span': [str(rm.index[0].date()), str(rm.index[-1].date())]}

def corr_p(x, y):
    r = np.corrcoef(x, y)[0, 1]; n = len(x); t = r * np.sqrt((n - 2) / (1 - r ** 2)); return float(r), float(2 * (1 - stats.t.cdf(abs(t), n - 2))), n
excl = lambda idx: ~idx.year.isin([2021, 2022, 2023])
out['return_corr'] = dict(all=corr_p(rm.G, rm.C), no2123=corr_p(rm.G[excl(rm.index)], rm.C[excl(rm.index)]))
out['abs_return_corr'] = dict(all=corr_p(rm.G.abs(), rm.C.abs()), no2123=corr_p(rm.G.abs()[excl(rm.index)], rm.C.abs()[excl(rm.index)]))
L = np.log(rv)
out['realized_vol_level_corr'] = dict(all=corr_p(L.G, L.C), no2123=corr_p(L.G[excl(L.index)], L.C[excl(L.index)]))
dL = L.diff().dropna()
out['realized_vol_change_corr'] = dict(all=corr_p(dL.G, dL.C), no2123=corr_p(dL.G[excl(dL.index)], dL.C[excl(dL.index)]))

# same-month regression of log corn RV on log gas RV with own lags, Newey-West
def lp_vol(L, y, x, h, nl=3, drop=False):
    cols = {'x': L[x]}
    for l in range(1, nl + 1): cols[f'x{l}'] = L[x].shift(l); cols[f'y{l}'] = L[y].shift(l)
    Z = pd.concat([L[y].shift(-h).rename('yy'), pd.DataFrame(cols)], axis=1).dropna()
    if drop:
        keep = [not any(m.year in (2021, 2022, 2023) for m in pd.date_range(t - pd.DateOffset(months=nl), t + pd.DateOffset(months=h), freq='ME')) for t in Z.index]
        Z = Z[np.array(keep)]
    X = np.column_stack([np.ones(len(Z))] + [Z[c].values for c in cols]); b, se, n = ols(Z.yy.values, X, h + 1)
    return float(b[1]), float(se[1]), int(n)
H = range(13)
out['lp_gasvol_to_cornvol'] = {'all': [lp_vol(L, 'C', 'G', h) for h in H], 'no2123': [lp_vol(L, 'C', 'G', h, drop=True) for h in H]}
Lu = np.log(rvu)
out['lp_gasvol_to_ureavol'] = {'all': [lp_vol(Lu, 'U', 'G', h) for h in H]}
out['lp_ureavol_to_cornvol'] = {'all': [lp_vol(Lu, 'C', 'U', h) for h in H]}

def granger(L, y, x, nl=3, drop=False):
    Z = pd.concat({'y': L[y]} | {f'y{l}': L[y].shift(l) for l in range(1, nl + 1)} | {f'x{l}': L[x].shift(l) for l in range(1, nl + 1)}, axis=1).dropna()
    if drop: Z = Z[excl(Z.index)]
    Xr = np.column_stack([np.ones(len(Z))] + [Z[f'y{l}'] for l in range(1, nl + 1)]); Xu = np.column_stack([Xr] + [Z[f'x{l}'] for l in range(1, nl + 1)])
    rss = lambda X: ((Z.y - X @ np.linalg.lstsq(X, Z.y, rcond=None)[0]) ** 2).sum()
    F = ((rss(Xr) - rss(Xu)) / nl) / (rss(Xu) / (len(Z) - Xu.shape[1])); return float(F), float(1 - stats.f.cdf(F, nl, len(Z) - Xu.shape[1])), int(len(Z))
out['granger_vol'] = {'gas->corn': granger(L, 'C', 'G'), 'corn->gas': granger(L, 'G', 'C'), 'gas->corn no2123': granger(L, 'C', 'G', drop=True),
                      'gas->urea': granger(Lu, 'U', 'G'), 'urea->corn': granger(Lu, 'C', 'U')}

# monthly GARCH(1,1) and DCC on monthly returns
def arch_lm(x, q=3):
    e2 = (x - x.mean()) ** 2; Y = e2[q:]; X = np.column_stack([np.ones(len(Y))] + [e2[q - i:-i] for i in range(1, q + 1)])
    b = np.linalg.lstsq(X, Y, rcond=None)[0]; r2 = 1 - ((Y - X @ b) ** 2).sum() / ((Y - Y.mean()) ** 2).sum(); return float(len(Y) * r2), float(1 - stats.chi2.cdf(len(Y) * r2, q))
out['arch_lm_monthly'] = {k: arch_lm(rm[k].values) for k in 'GC'}
def gfilt(p, r, x=None):
    mu, om, a, b = p[:4]; g = p[4] if len(p) > 4 else 0; e = r - mu; s2 = np.empty(len(r)); s2[0] = e.var()
    for t in range(1, len(r)): s2[t] = om + a * e[t - 1] ** 2 + b * s2[t - 1] + (g * x[t - 1] ** 2 if x is not None else 0)
    return e, s2
def gnll(p, r, x=None):
    if p[1] <= 0 or p[2] < 0 or p[3] < 0 or p[2] + p[3] >= .9999 or (len(p) > 4 and p[4] < 0): return 1e10
    e, s2 = gfilt(p, r, x); return 1e10 if np.any(s2 <= 0) else 0.5 * np.sum(np.log(2 * np.pi) + np.log(s2) + e ** 2 / s2)
def gfit(r, x=None, start=None):
    v = r.var(); S = [[r.mean(), v * (1 - a - b), a, b] + ([.01] if x is not None else []) for a, b in [(.05, .9), (.1, .8), (.15, .6), (.2, .3), (.05, .5)]]
    if start is not None: S += [list(start) + [1e-4], list(start) + [.02]]
    best = min((minimize(gnll, s, args=(r, x), method='Nelder-Mead', options=dict(maxiter=20000, xatol=1e-9, fatol=1e-9)) for s in S), key=lambda z: z.fun)
    return best.x, -best.fun
g, c = rm.G.values, rm.C.values
pg, llg = gfit(g); pc, llc = gfit(c)
# constant-variance benchmark log-likelihood
llc0 = float(np.sum(stats.norm.logpdf(c, c.mean(), c.std()))); llg0 = float(np.sum(stats.norm.logpdf(g, g.mean(), g.std())))
pcx, llcx = gfit(c, g - g.mean(), start=pc)
out['garch_monthly'] = {'HH': dict(alpha=pg[2], beta=pg[3], persistence=pg[2] + pg[3], LR_vs_constant_var=2 * (llg - llg0)),
                        'corn': dict(alpha=pc[2], beta=pc[3], persistence=pc[2] + pc[3], LR_vs_constant_var=2 * (llc - llc0)),
                        'spill_HH_to_corn': dict(gamma=pcx[4], LR=2 * (llcx - llc), p=float(0.5 * (1 - stats.chi2.cdf(max(2 * (llcx - llc), 0), 1))))}
eG, sG = gfilt(pg, g); eC, sC = gfilt(pc, c); Z = np.column_stack([eG / np.sqrt(sG), eC / np.sqrt(sC)]); Qb = np.cov(Z.T, bias=True)
def dcc(ab):
    a, b = ab; Q = Qb.copy(); ll = 0; rho = []
    for t in range(len(Z)):
        if t: Q = (1 - a - b) * Qb + a * np.outer(Z[t - 1], Z[t - 1]) + b * Q
        d = np.sqrt(np.diag(Q)); R = Q / np.outer(d, d); rho.append(R[0, 1]); ll += -.5 * (np.log(np.linalg.det(R)) + Z[t] @ np.linalg.solve(R, Z[t]) - Z[t] @ Z[t])
    return ll, np.array(rho)
f = lambda ab: 1e10 if (ab[0] < 0 or ab[1] < 0 or ab[0] + ab[1] >= .999) else -dcc(ab)[0]
best = min((minimize(f, s, method='Nelder-Mead') for s in [(.02, .95), (.05, .9), (.1, .7), (.01, .5)]), key=lambda z: z.fun)
ll0, _ = dcc((0, 0)); llD, rhoD = dcc(best.x)
out['dcc_monthly'] = dict(a=best.x[0], b=best.x[1], LR=2 * (llD - ll0), p=float(1 - stats.chi2.cdf(max(2 * (llD - ll0), 0), 2)), rho_range=[float(rhoD.min()), float(rhoD.max())])
b_ols = np.cov(c, g)[0, 1] / np.var(g, ddof=1); out['hedge_monthly'] = dict(ratio=b_ols, var_removed=1 - np.var(c - b_ols * g) / np.var(c))
out['ann_vol'] = {k: float(rm[k].std() * np.sqrt(12)) for k in 'GC'}
json.dump(out, open(f'{RES}/results_monthly_vol.json', 'w'), indent=1, default=float)
pd.to_pickle(dict(rv=rv, rm=rm), f'{TMP}/monthly_vol.pkl')
fmt = lambda v: [round(x, 3) if isinstance(x, float) else x for x in v] if isinstance(v, (list, tuple)) else (round(v, 3) if isinstance(v, float) else v)
for k, v in out.items():
    if k.startswith('lp_'):
        for kk, vv in v.items(): print(k, kk, 'b:', [round(x[0], 2) for x in vv], 'sig90:', [h for h, x in enumerate(vv) if abs(x[0] / x[1]) > 1.645], 'n0/n12:', vv[0][2], vv[-1][2])
    elif isinstance(v, dict): print(k, {kk: (fmt(vv) if not isinstance(vv, dict) else {a: fmt(b) for a, b in vv.items()}) for kk, vv in v.items()})
    else: print(k, v)

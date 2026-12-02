"""GARCH(1,1) + DCC(1,1) for weekly Henry Hub vs front-month corn futures; GARCH-X spillover test; hedge comparison."""
import sys, os, json
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from paths import UFC_XLSX, RES, TMP
import numpy as np, pandas as pd
from scipy.optimize import minimize
from scipy import stats
from load import load
D = load(UFC_XLSX)
P = pd.concat({'G': D['nat gas'], 'C': D['Corn 1'], 'O': D['Crude']}, axis=1).dropna()
R = 100 * np.log(P).diff().dropna()          # weekly % log returns

def arch_lm(x, q=4):
    e2 = (x - x.mean()) ** 2; Y = e2[q:]; X = np.column_stack([np.ones(len(Y))] + [e2[q - i:-i] for i in range(1, q + 1)])
    b = np.linalg.lstsq(X, Y, rcond=None)[0]; r2 = 1 - ((Y - X @ b) ** 2).sum() / ((Y - Y.mean()) ** 2).sum()
    return len(Y) * r2, 1 - stats.chi2.cdf(len(Y) * r2, q)

def garch_filter(p, r, x=None, s0=None):
    mu, om, a, b = p[:4]; g = p[4] if len(p) > 4 else 0.0
    e = r - mu; s2 = np.empty(len(r)); s2[0] = s0 if s0 is not None else e.var()
    for t in range(1, len(r)):
        s2[t] = om + a * e[t - 1] ** 2 + b * s2[t - 1] + (g * x[t - 1] ** 2 if x is not None else 0)
    return e, s2

def garch_nll(p, r, x=None):
    if p[1] <= 0 or p[2] < 0 or p[3] < 0 or p[2] + p[3] >= 0.9999 or (len(p) > 4 and p[4] < 0): return 1e10
    e, s2 = garch_filter(p, r, x)
    if np.any(s2 <= 0): return 1e10
    return 0.5 * np.sum(np.log(2 * np.pi) + np.log(s2) + e ** 2 / s2)

def fit_garch(r, x=None, start=None):
    v = r.var(); best = None
    starts = [[r.mean(), v * (1 - a0 - b0), a0, b0] + ([0.01] if x is not None else []) for a0, b0 in [(0.05, 0.9), (0.1, 0.8), (0.15, 0.6), (0.03, 0.95)]]
    if start is not None: starts += [list(start) + [1e-4], list(start) + [0.02]]
    for p0 in starts:
        res = minimize(garch_nll, p0, args=(r, x), method='Nelder-Mead', options=dict(maxiter=20000, xatol=1e-8, fatol=1e-8))
        if best is None or res.fun < best.fun: best = res
    return best.x, -best.fun

def dcc_filter(ab, Z, Qbar):
    a, b = ab; T = len(Z); Q = Qbar.copy(); rho = np.empty(T); ll = 0.0
    for t in range(T):
        if t > 0: Q = (1 - a - b) * Qbar + a * np.outer(Z[t - 1], Z[t - 1]) + b * Q
        d = np.sqrt(np.diag(Q)); Rt = Q / np.outer(d, d); rho[t] = Rt[0, 1]
        ll += -0.5 * (np.log(np.linalg.det(Rt)) + Z[t] @ np.linalg.solve(Rt, Z[t]) - Z[t] @ Z[t])
    return rho, ll

def fit_dcc(Z):
    Qbar = np.cov(Z.T, bias=True)
    f = lambda ab: 1e10 if (ab[0] < 0 or ab[1] < 0 or ab[0] + ab[1] >= 0.999) else -dcc_filter(ab, Z, Qbar)[1]
    best = min((minimize(f, x0, method='Nelder-Mead') for x0 in [(0.02, 0.95), (0.05, 0.9), (0.01, 0.98), (0.1, 0.7)]), key=lambda r: r.fun)
    return best.x, -best.fun, Qbar

out = {}
g, c, o = R.G.values, R.C.values, R.O.values
out['n_weeks'] = len(R); out['span'] = [str(R.index[0].date()), str(R.index[-1].date())]
out['corr_weekly'] = dict(HH_corn=float(np.corrcoef(g, c)[0, 1]), crude_corn=float(np.corrcoef(o, c)[0, 1]), HH_crude=float(np.corrcoef(g, o)[0, 1]))
out['corr_by_period'] = {lab: float(R.loc[a:b, ['G', 'C']].corr().iloc[0, 1]) for lab, a, b in
                         [('2016-2020', '2016', '2020'), ('2021-2022', '2021', '2022'), ('2023-2026', '2023', '2026')]}
for k in [4, 13]:
    Pk = np.log(P[['G', 'C']]).iloc[::k].diff().dropna(); out[f'corr_{k}wk_nonoverlap'] = float(Pk.corr().iloc[0, 1])
out['arch_lm'] = {nm: dict(zip(['LM', 'p'], map(float, arch_lm(R[nm].values)))) for nm in ['G', 'C']}
out['ann_vol_pct'] = {nm: float(R[nm].std() * np.sqrt(52)) for nm in ['G', 'C']}

# univariate GARCH
pg, llg = fit_garch(g); pc, llc = fit_garch(c)
out['garch'] = {'HH': dict(mu=pg[0], omega=pg[1], alpha=pg[2], beta=pg[3], persistence=pg[2] + pg[3], half_life_wk=np.log(.5) / np.log(pg[2] + pg[3]), ll=llg),
                'corn': dict(mu=pc[0], omega=pc[1], alpha=pc[2], beta=pc[3], persistence=pc[2] + pc[3], half_life_wk=np.log(.5) / np.log(pc[2] + pc[3]), ll=llc)}
# GARCH-X spillover: does last week's HH shock raise corn variance (and vice versa)?
eg = g - g.mean(); ec = c - c.mean()
pcx, llcx = fit_garch(c, eg, start=pc); pgx, llgx = fit_garch(g, ec, start=pg)
out['spillover'] = {'HH_to_corn': dict(gamma=pcx[4], LR=2 * (llcx - llc), p=float(0.5 * (1 - stats.chi2.cdf(max(2 * (llcx - llc), 0), 1)))),
                    'corn_to_HH': dict(gamma=pgx[4], LR=2 * (llgx - llg), p=float(0.5 * (1 - stats.chi2.cdf(max(2 * (llgx - llg), 0), 1))))}
# DCC
eG, s2G = garch_filter(pg, g); eC, s2C = garch_filter(pc, c)
Z = np.column_stack([eG / np.sqrt(s2G), eC / np.sqrt(s2C)])
ab, lld, Qbar = fit_dcc(Z); rho, _ = dcc_filter(ab, Z, Qbar); _, ll_const = dcc_filter((0, 0), Z, Qbar)
out['dcc'] = dict(a=ab[0], b=ab[1], LR_vs_constant=2 * (lld - ll_const), p=float(1 - stats.chi2.cdf(max(2 * (lld - ll_const), 0), 2)),
                  rho_min=float(rho.min()), rho_max=float(rho.max()), rho_mean=float(rho.mean()), rho_share_above_0_2=float((rho > 0.2).mean()))
h_dcc = rho * np.sqrt(s2C) / np.sqrt(s2G)
he = lambda h: 1 - np.var(c - h * g) / np.var(c)
b_ols = np.cov(c, g)[0, 1] / np.var(g, ddof=1)
out['hedge_in_sample'] = dict(ols_ratio=b_ols, ols_var_removed=he(b_ols), dcc_ratio_mean=float(h_dcc.mean()), dcc_ratio_range=[float(h_dcc.min()), float(h_dcc.max())], dcc_var_removed=he(h_dcc))

# out of sample: fit on data through 2022, filter forward with fixed parameters
split = (R.index <= '2022-12-31').sum(); gi, ci = g[:split], c[:split]
pg1, _ = fit_garch(gi); pc1, _ = fit_garch(ci)
eG1, s2G1 = garch_filter(pg1, g); eC1, s2C1 = garch_filter(pc1, c)   # parameters fixed from first part, filtered over the full sample
Z1 = np.column_stack([eG1 / np.sqrt(s2G1), eC1 / np.sqrt(s2C1)])
ab1, _, Qbar1 = fit_dcc(Z1[:split]); rho1, _ = dcc_filter(ab1, Z1, Qbar1)
# one-step-ahead: s2 and rho at t use info through t-1 by construction of the recursions (Q_t uses z_{t-1})
h1 = (rho1 * np.sqrt(s2C1) / np.sqrt(s2G1))[split:]
go, co = g[split:], c[split:]
b1 = np.cov(ci, gi)[0, 1] / np.var(gi, ddof=1)
roll = np.array([np.cov(c[t - 52:t], g[t - 52:t])[0, 1] / np.var(g[t - 52:t], ddof=1) for t in range(split, len(c))])
heo = lambda h: 1 - np.var(co - h * go) / np.var(co)
out['hedge_out_of_sample'] = dict(test_span=[str(R.index[split].date()), str(R.index[-1].date())], n=int(len(co)),
                                  static_ols_ratio=b1, static_ols_var_removed=heo(b1), rolling52_var_removed=heo(roll), dcc_var_removed=heo(h1),
                                  dcc_params_train=dict(a=ab1[0], b=ab1[1]))
json.dump(out, open(f'{RES}/results_garch_ng_corn.json', 'w'), indent=1, default=float)
np.save(f'{TMP}/garch_series.npy', dict(idx=R.index.values, rho=rho, h=h_dcc, s2G=s2G, s2C=s2C, split=split, h_oos=h1, roll=roll, b_ols=b_ols, b1=b1), allow_pickle=True)

"""Direct multi-step forecasts of monthly ammonia and urea prices, using the Figure 1 ingredients.
For each k = 1..K:  ln P(t+k) - ln P(t) = a_k + b_k*dlnG(t) + sum_{j=1..3} c_kj*dlnG(t-j) + sum_{j=0..2} d_kj*dlnP(t-j) + e
Estimated on all months where t+k is observed, then evaluated at the last month T (Jul 2026)."""
import numpy as np, pandas as pd
from core import M as M0, ols, Z90

def design(M, nm):
    g = np.log(M.G).diff(); p = np.log(M[nm]).diff()
    X = pd.DataFrame({'g0': g, 'g1': g.shift(1), 'g2': g.shift(2), 'g3': g.shift(3), 'p0': p, 'p1': p.shift(1), 'p2': p.shift(2)})
    X.insert(0, 'const', 1.0)
    return X

def fit_k(M, nm, k, end=None):
    """Fit horizon-k regression using data up to `end` (inclusive) for both y and X."""
    lp = np.log(M[nm]); X = design(M, nm)
    y = (lp.shift(-k) - lp).rename('y')
    Z = pd.concat([y, X], axis=1)
    if end is not None:
        Z = Z[Z.index <= end - pd.DateOffset(months=k)]   # y must be known by `end`
    Z = Z.dropna()
    Xm = Z.drop(columns='y').values; yv = Z.y.values
    XtX = np.linalg.inv(Xm.T @ Xm); b = XtX @ Xm.T @ yv; e = yv - Xm @ b
    n, kk = Xm.shape; s2 = e @ e / (n - kk)
    # HAC covariance for parameter uncertainty (k lags: overlapping k-month windows)
    u = Xm * e[:, None]; S = u.T @ u
    for l in range(1, k + 1):
        w = 1 - l / (k + 1); G = u[l:].T @ u[:-l]; S += w * (G + G.T)
    V = XtX @ S @ XtX * n / (n - kk)
    return b, V, s2, n

def forecast(M, nm, K=12, origin=None):
    origin = M.index[-1] if origin is None else origin
    X = design(M, nm); x = X.loc[origin].values
    out = []
    for k in range(1, K + 1):
        b, V, s2, n = fit_k(M, nm, k, end=origin)
        mu = x @ b; se = np.sqrt(s2 + x @ V @ x)
        base = np.log(M.loc[origin, nm])
        out.append(dict(k=k, month=origin + pd.DateOffset(months=k), mean_log=mu, se=se, n=n,
                        median=np.exp(base + mu), lo=np.exp(base + mu - Z90 * se), hi=np.exp(base + mu + Z90 * se)))
    return pd.DataFrame(out)

def backtest(M, nm, ks=(1, 3, 6, 12), first='2022-01-01', min_train=48):
    rows = []
    for origin in M.index[M.index >= first]:
        for k in ks:
            tgt = origin + pd.DateOffset(months=k)
            if tgt > M.index[-1]: continue
            b, V, s2, n = fit_k(M, nm, k, end=origin)
            if n < min_train: continue
            x = design(M, nm).loc[origin].values
            if np.isnan(x).any(): continue
            actual = np.log(M.loc[tgt, nm] / M.loc[origin, nm])
            rows.append(dict(origin=origin, k=k, model_err=actual - x @ b, nochange_err=actual))
    D = pd.DataFrame(rows)
    summ = D.groupby('k').apply(lambda d: pd.Series(dict(n=len(d), rmse_model=np.sqrt((d.model_err ** 2).mean()),
                                                         rmse_nochange=np.sqrt((d.nochange_err ** 2).mean()))), include_groups=False)
    summ['ratio'] = summ.rmse_model / summ.rmse_nochange
    return D, summ

if __name__ == '__main__':
    M = M0.copy()
    for nm in 'AU':
        f = forecast(M, nm)
        print(nm, 'last actual', M.index[-1].date(), round(M[nm].iloc[-1], 1), '| last 4 months', M[nm].iloc[-4:].round(1).tolist())
        print(f[['month', 'median', 'lo', 'hi', 'n']].round(1).to_string(index=False))
        D, s = backtest(M, nm); print(s.round(3)); print()

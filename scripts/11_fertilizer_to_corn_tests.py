"""Does a fertilizer price change lead corn prices? Local projections (corn on ammonia/urea, Henry Hub controlled) and Granger tests, with and without 2021-23."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import numpy as np, pandas as pd
from scipy import stats
from core import M, lp2, Z90
yr = lambda ys: (lambda m: m.year in ys)
out = {}
for shock in ['A', 'U']:
    r = [lp2(M, 'C', h, shock=shock, controls=['G']) for h in range(25)]
    r2 = [lp2(M, 'C', h, shock=shock, controls=['G'], drop=yr([2021, 2022, 2023])) for h in range(25)]
    b = np.array([x[0] for x in r]); s = np.array([x[1] for x in r])
    out[shock] = dict(b=b, lo=b - Z90 * s, hi=b + Z90 * s, n=[x[2] for x in r], b2=np.array([x[0] for x in r2]), n2=[x[2] for x in r2])
    sig = [h for h in range(25) if (b - Z90 * s)[h] > 0 or (b + Z90 * s)[h] < 0]
    print(shock, 'corn response:', np.round(b[[0, 3, 6, 9, 12, 15, 18, 24]], 3), '| sig horizons', sig, '| without 21-23:', np.round(out[shock]['b2'][[3, 6, 12, 18]], 3))
# Granger: does fertilizer help predict next month's corn change (and vice versa)? 3 lags, controlling own lags and gas lags
L = np.log(M)
def granger(y, x, lags=3, drop=None):
    dy, dx, dg = L[y].diff(), L[x].diff(), L['G'].diff()
    cols = {f'y{l}': dy.shift(l) for l in range(1, lags + 1)}
    cols.update({f'g{l}': dg.shift(l) for l in range(1, lags + 1)})
    xc = {f'x{l}': dx.shift(l) for l in range(1, lags + 1)}
    Dd = pd.concat([dy.rename('dep'), pd.DataFrame(cols), pd.DataFrame(xc)], axis=1).dropna()
    if drop is not None: Dd = Dd[~Dd.index.year.isin(drop)]
    def ssr(cs):
        X = np.column_stack([np.ones(len(Dd))] + [Dd[c].values for c in cs]); e = Dd.dep.values - X @ np.linalg.lstsq(X, Dd.dep.values, rcond=None)[0]
        return e @ e, X.shape[1]
    s_r, k_r = ssr(list(cols)); s_u, k_u = ssr(list(cols) + list(xc)); n = len(Dd)
    F = ((s_r - s_u) / lags) / (s_u / (n - k_u)); p = 1 - stats.f.cdf(F, lags, n - k_u)
    return F, p, n
for a, b_ in [('C', 'A'), ('C', 'U'), ('A', 'C'), ('U', 'C')]:
    F, p, n = granger(a, b_); F2, p2, n2 = granger(a, b_, drop=[2021, 2022, 2023])
    print(f'Does {b_} predict {a}? F={F:.2f} p={p:.3f} (n={n}) | without 2021-23: F={F2:.2f} p={p2:.3f} (n={n2})')
np.save(os.path.join(__import__('paths').TMP, 'fert_to_corn.npy'), out, allow_pickle=True)

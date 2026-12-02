"""Independent re-computation of Figures 5 and 6 straight from BloombergData.xlsx (no shared code with the figure scripts)."""
import sys, json, numpy as np, pandas as pd, openpyxl
path = sys.argv[1]; res_path = sys.argv[2]
wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
def sheet(name):
    rows = [r for r in wb[name].iter_rows(min_row=2, values_only=True) if r[0] is not None and r[1] is not None]
    return pd.Series({pd.Timestamp(r[0]): float(r[1]) for r in rows}).sort_index()
gas, amm, urea, corn, crude = (sheet(n) for n in ['nat gas', 'ammonia', 'Spot', 'Corn 1', 'Crude'])
R = json.load(open(res_path))
out = {}
# ---------------- Figure 5 ----------------
W4 = pd.concat({'G': gas, 'A': amm, 'U': urea, 'C': corn}, axis=1).dropna()
print('Fig 5 weeks used:', len(W4), W4.index.min().date(), '->', W4.index.max().date())
print('  weeks dropped because a series was missing:', len(pd.concat({'G': gas, 'A': amm, 'U': urea, 'C': corn}, axis=1).loc['2016-08-05':'2026-07-24']) - len(W4))
cb = W4.C / 100
last = W4.index[-1]
print('  latest week', last.date(), {k: W4.loc[last, k] for k in 'GAUC'})
for k, lab in [('A', 'Ammonia bu/ton'), ('U', 'Urea bu/ton'), ('G', 'Henry Hub bu/MMBtu')]:
    r = W4[k] / cb
    stats = dict(avg=r.mean(), latest=r.iloc[-1], pct=(r < r.iloc[-1]).mean() * 100, hi=r.max(), hi_date=str(r.idxmax().date()), lo=r.min(), lo_date=str(r.idxmin().date()))
    plotted = R[f'fig5_{k}']
    print(f'  {lab:20s} avg {stats["avg"]:.3f} (plot {plotted["avg"]:.3f}) | latest {stats["latest"]:.3f} (plot {plotted["last"]:.3f}) | pct {stats["pct"]:.1f} (plot {plotted["pctile"]:.1f}) | high {stats["hi"]:.2f} on {stats["hi_date"]} (plot {plotted["max"]:.2f} {plotted["max_date"]}) | low {stats["lo"]:.2f} on {stats["lo_date"]}')
print('  gas & corn also have Jul 29, 2026 (not in fertilizer sheets): gas', gas.iloc[-1], 'corn', corn.iloc[-1], '-> gas ratio', round(gas.iloc[-1] / (corn.iloc[-1] / 100), 3))
# ---------------- Figure 6 ----------------
W5 = pd.concat({'G': gas, 'A': amm, 'U': urea, 'C': corn, 'O': crude}, axis=1).dropna()
Mo = W5.groupby([W5.index.year, W5.index.month]).mean()
Mo.index = pd.to_datetime([f'{y}-{m:02d}-01' for y, m in Mo.index])
print('\nFig 6 monthly panel:', len(Mo), 'months', Mo.index.min().date(), '->', Mo.index.max().date())
lg = np.log(Mo)
def lp(prod, h, drop_years=None):
    dC = lg.C.diff(); dG = lg.G.diff(); dP = lg[prod].diff()
    y = lg[prod].shift(-h) - lg[prod].shift(1)
    X = pd.DataFrame({'const': 1.0, 'dC': dC, 'dC1': dC.shift(1), 'dC2': dC.shift(2), 'dC3': dC.shift(3),
                      'dP1': dP.shift(1), 'dP2': dP.shift(2), 'dP3': dP.shift(3),
                      'dG': dG, 'dG1': dG.shift(1), 'dG2': dG.shift(2), 'dG3': dG.shift(3)})
    D = pd.concat([y.rename('y'), X], axis=1).dropna()
    if drop_years:
        keep = []
        for t in D.index:
            months = pd.date_range(t - pd.DateOffset(months=3), t + pd.DateOffset(months=h), freq='MS')
            keep.append(not any(m.year in drop_years for m in months))
        D = D[keep]
    Xm = D.drop(columns='y').to_numpy(); yv = D.y.to_numpy(); n, k = Xm.shape
    b, *_ = np.linalg.lstsq(Xm, yv, rcond=None); e = yv - Xm @ b
    A = np.linalg.inv(Xm.T @ Xm); u = Xm * e[:, None]; S = u.T @ u; L = h + 1
    for l in range(1, L + 1):
        w = 1 - l / (L + 1); G_ = u[l:].T @ u[:-l]; S = S + w * (G_ + G_.T)
    V = A @ S @ A * n / (n - k); se = np.sqrt(V[1, 1])
    return b[1], b[1] - 1.6448536 * se, b[1] + 1.6448536 * se, n
for prod, nm in [('A', 'Ammonia'), ('U', 'Urea')]:
    P = R[f'fig6_{prod}']; maxd = 0; rows = []
    for h in range(25):
        b, lo, hi, n = lp(prod, h); b2, _, _, n2 = lp(prod, h, {2021, 2022, 2023})
        maxd = max(maxd, abs(b - P['b'][h]), abs(lo - P['lo'][h]), abs(hi - P['hi'][h]), abs(b2 - P['b_no2123'][h]))
        assert n == P['n'][h] and n2 == P['n_no2123'][h], (prod, h, n, P['n'][h], n2, P['n_no2123'][h])
        rows.append((h, b, lo, hi, n, b2, n2))
    print(f'{nm}: largest difference vs plotted values across h=0..24 = {maxd:.2e}; sample sizes match')
    for h, b, lo, hi, n, b2, n2 in rows:
        if h in (0, 3, 6, 9, 12, 18, 24):
            print(f'   h={h:2d} est {b:+.3f} band [{lo:+.3f}, {hi:+.3f}] n={n} | without 2021-23 {b2:+.3f} (n={n2}) | band excludes zero: {lo > 0 or hi < 0}')
    print('   horizons where band excludes zero:', [h for h, b, lo, hi, *_ in rows if lo > 0 or hi < 0])
# ---- gas pass-through at 6 months, with and without corn controls (doc's corn section) ----
def lp_gas(prod, h, with_corn):
    dC = lg.C.diff(); dG = lg.G.diff(); dP = lg[prod].diff()
    y = lg[prod].shift(-h) - lg[prod].shift(1)
    cols = {'const': 1.0, 'dG': dG, 'dG1': dG.shift(1), 'dG2': dG.shift(2), 'dG3': dG.shift(3), 'dP1': dP.shift(1), 'dP2': dP.shift(2), 'dP3': dP.shift(3)}
    if with_corn: cols.update({'dC': dC, 'dC1': dC.shift(1), 'dC2': dC.shift(2), 'dC3': dC.shift(3)})
    D = pd.concat([y.rename('y'), pd.DataFrame(cols)], axis=1).dropna()
    Xm = D.drop(columns='y').to_numpy(); yv = D.y.to_numpy()
    return np.linalg.lstsq(Xm, yv, rcond=None)[0][1], len(D)
print()
for prod in 'AU':
    a, n1 = lp_gas(prod, 6, False); b, n2 = lp_gas(prod, 6, True)
    print(f'{prod}: 6-month gas pass-through {a:.3f} (n={n1}) -> with corn controls {b:.3f} (n={n2})')

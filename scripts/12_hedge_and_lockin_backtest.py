"""Data for decision-making charts: (1) hedge effectiveness at a 3-month horizon, (2) lock-in rule backtest in $/acre."""
import sys, os, json
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from paths import RES
import numpy as np, pandas as pd
from core import D, M as M0
from eu import EU
out = {}
# ---- (1) hedge effectiveness, 13-week / 3-month horizon ----
Wk = pd.concat({'A': D['ammonia'], 'U': D['Spot'], 'G': D['nat gas'], 'UF': D['Sheet1']}, axis=1)
def r2(a, b, step):
    ch = np.log(pd.concat([a, b], axis=1).dropna()).diff(step).dropna()
    over = ch.iloc[:, 0].corr(ch.iloc[:, 1]) ** 2
    nono = ch.iloc[::step]; non = nono.iloc[:, 0].corr(nono.iloc[:, 1]) ** 2
    return dict(overlap=float(over), nonoverlap=float(non), n_non=int(len(nono)), span=[str(ch.index[0].date()), str(ch.index[-1].date())])
M = M0.copy(); M['E'] = EU.reindex(M.index)
H = {'Ammonia | Henry Hub futures': r2(Wk.A, Wk.G, 13), 'Urea | Henry Hub futures': r2(Wk.U, Wk.G, 13),
     'Urea | Urea futures': r2(Wk.U, Wk.UF, 13),
     'Ammonia | European gas': r2(M.A, M.E, 3), 'Urea | European gas': r2(M.U, M.E, 3)}
out['hedge_3m'] = H
for k, v in H.items(): print(f'{k:32s} overlap {v["overlap"]*100:5.1f}%  non-overlap {v["nonoverlap"]*100:5.1f}% (n={v["n_non"]})  {v["span"]}')
# ---- (2) lock-in backtest ----
TONS = {'A': 150 / 0.82 / 2000, 'U': 150 / 0.46 / 2000}   # tons of product per acre for 150 lb N
past = (M.G / M.G.shift(5) - 1) * 100
grp = pd.cut(past, [-1e9, -7.5, 13, 1e9], labels=['Gas fell', 'Gas flat', 'Gas rose'])
LB = {}
for nm in 'AU':
    for k in (6,):
        sav = (M[nm].shift(-k) - M[nm]) * TONS[nm]          # $/acre saved by locking in today vs buying k months later
        d = pd.DataFrame({'sav': sav, 'grp': grp}).dropna()
        x21 = d[~((d.index >= '2020-07-01') & (d.index <= '2022-12-31'))]   # drop windows touching the 2021-22 spike (start Jul 2020 .. Dec 2022)
        for g in ['Gas fell', 'Gas flat', 'Gas rose']:
            s = d.sav[d.grp == g]; s2 = x21.sav[x21.grp == g]
            LB[f'{nm}|{g}'] = dict(n=int(len(s)), mean=float(s.mean()), median=float(s.median()), share_saved=float((s > 0).mean()),
                                   p10=float(s.quantile(.1)), p90=float(s.quantile(.9)),
                                   ex_spike_n=int(len(s2)), ex_spike_mean=float(s2.mean()), ex_spike_median=float(s2.median()), ex_spike_share=float((s2 > 0).mean()))
            v = LB[f'{nm}|{g}']
            print(f'{nm} {g:9s} n={v["n"]:3d} mean ${v["mean"]:6.1f}/ac median ${v["median"]:6.1f} saved {v["share_saved"]*100:3.0f}%  p10/p90 {v["p10"]:6.1f}/{v["p90"]:6.1f} | ex-spike n={v["ex_spike_n"]} mean {v["ex_spike_mean"]:6.1f} median {v["ex_spike_median"]:6.1f} saved {v["ex_spike_share"]*100:3.0f}%')
out['lockin_6m'] = LB
json.dump(out, open(f'{RES}/results_decision.json', 'w'), indent=1)

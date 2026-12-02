"""Static minimum-variance hedge ratios and hedge effectiveness for ammonia and urea using Henry Hub, European gas and urea futures."""
import sys, os
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import numpy as np, pandas as pd
from core import D, M as M0
from eu import EU
def stats(s, f):
    X = pd.concat([s.rename('s'), f.rename('f')], axis=1).dropna()
    b = np.cov(X.s, X.f)[0, 1] / X.f.var(); r = X.s.corr(X.f)
    return len(X), b, r ** 2
rows = []
Wk = pd.concat({'A': D['ammonia'], 'U': D['Spot'], 'G': D['nat gas'], 'UF': D['Sheet1']}, axis=1)
for lag in [4, 13, 26]:
    for prod in ['A', 'U']:
        for inst in ['G', 'UF']:
            if prod == 'A' and inst == 'UF': continue
            sub = Wk[[prod, inst]].dropna()
            ch = np.log(sub).diff(lag).dropna().iloc[::lag]
            n, b, r2 = stats(ch[prod], ch[inst])
            rows.append((f'{lag}-week', {'A': 'Ammonia', 'U': 'Urea'}[prod], {'G': 'Henry Hub futures', 'UF': 'Urea futures (UFC1)'}[inst], n, b, r2))
M = M0.copy(); M['E'] = EU.reindex(M.index)
for lag in [1, 3, 6]:
    for prod in ['A', 'U']:
        for inst in ['G', 'E']:
            ch = np.log(M[[prod, inst]]).diff(lag).dropna().iloc[::lag]
            n, b, r2 = stats(ch[prod], ch[inst])
            rows.append((f'{lag}-month', {'A': 'Ammonia', 'U': 'Urea'}[prod], {'G': 'Henry Hub (monthly avg)', 'E': 'European gas (monthly avg)'}[inst], n, b, r2))
T = pd.DataFrame(rows, columns=['horizon', 'product', 'hedge with', 'n', 'hedge ratio (log)', 'variance removed'])
pd.set_option('display.width', 200)
print(T.round(3).to_string(index=False))

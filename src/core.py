"""Loads the Bloomberg workbook, builds the weekly (W) and monthly-average (M) price tables, and the local-projection functions."""
from load import load; from lp import ols
import numpy as np, pandas as pd
from paths import UFC_XLSX
D=load(UFC_XLSX)
W=pd.concat({'G':D['nat gas'],'A':D['ammonia'],'U':D['Spot'],'C':D['Corn 1'],'O':D['Crude']},axis=1).dropna()
M=W.resample('MS').mean()
Z90=1.6448536269514722
def lp(M,nm,h,kind='pct',nl=3,drop=None,extra=None,shock='G',hac='h+1',dfadj=True):
    P=M[nm]; G=M[shock]
    if kind=='pct':
        lpP=np.log(P); g=np.log(G).diff(); p=lpP.diff(); y=lpP.shift(-h)-lpP.shift(1)
    else:
        g=G.diff(); p=P.diff(); y=P.shift(-h)-P.shift(1)
    cols={'x':g}
    for L in range(1,nl+1):
        cols[f'g{L}']=g.shift(L); cols[f'p{L}']=p.shift(L)
    if extra is not None:
        for nmx in extra:
            ex=np.log(M[nmx]).diff() if kind=='pct' else M[nmx].diff()
            cols[f'{nmx}0']=ex
            for L in range(1,nl+1): cols[f'{nmx}{L}']=ex.shift(L)
    Z=pd.concat([y.rename('y'),pd.DataFrame(cols)],axis=1).dropna()
    if drop is not None:
        # drop rows whose window [t-nl-1, t+h] touches any excluded month
        keep=[]
        for t in Z.index:
            win=pd.date_range(t-pd.DateOffset(months=nl+1),t+pd.DateOffset(months=h),freq='MS')
            keep.append(not any(drop(m) for m in win))
        Z=Z[np.array(keep)]
    X=np.column_stack([np.ones(len(Z))]+[Z[c].values for c in cols])
    hl={'h+1':h+1}[hac] if isinstance(hac,str) else hac
    b,se,n=ols(Z.y.values,X,hl)
    return b[1],se[1],n

def lp2(M,nm,h,kind='pct',nl=3,drop=None,controls=(),shock='G',season=False,hac=None,trim=None):
    """General LP: controls = list of extra series names (their contemporaneous + nl lags of changes)."""
    P=M[nm]; G=M[shock]
    tf=(lambda s: np.log(s).diff()) if kind=='pct' else (lambda s: s.diff())
    g=tf(G); p=tf(P)
    y=(np.log(P).shift(-h)-np.log(P).shift(1)) if kind=='pct' else (P.shift(-h)-P.shift(1))
    cols={'x':g}
    for L in range(1,nl+1): cols[f'g{L}']=g.shift(L); cols[f'p{L}']=p.shift(L)
    for c in controls:
        e=tf(M[c]); cols[f'{c}0']=e
        for L in range(1,nl+1): cols[f'{c}{L}']=e.shift(L)
    Z=pd.concat([y.rename('y'),pd.DataFrame(cols)],axis=1).dropna()
    if trim is not None: Z=Z[(Z.index>=trim[0])&(Z.index<=trim[1])]
    if drop is not None:
        keep=[not any(drop(m) for m in pd.date_range(t-pd.DateOffset(months=nl),t+pd.DateOffset(months=h),freq='MS')) for t in Z.index]
        Z=Z[np.array(keep)]
    Xl=[np.ones(len(Z))]+[Z[c].values for c in cols]
    if season: Xl+=[(Z.index.month==m).astype(float) for m in range(2,13)]
    X=np.column_stack(Xl)
    b,se,n=ols(Z.y.values,X,h+1 if hac is None else hac)
    return b[1],se[1],n

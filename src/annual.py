"""Annual (April) retail anhydrous, Henry Hub, European gas and corn series used in Figures 7-8."""
import numpy as np, pandas as pd
from retail import R
from eu import EU_apr, CORN_apr
A=R.copy(); A['eu']=pd.Series(EU_apr); A['corn_bu']=pd.Series(CORN_apr)/39.368
def fit(df,xs,y='anh'):
    X=np.column_stack([np.ones(len(df))]+[np.log(df[x]).values for x in xs]); Y=np.log(df[y]).values
    b,res,*_=np.linalg.lstsq(X,Y,rcond=None); e=Y-X@b; n,k=X.shape
    s2=e@e/(n-k); se=np.sqrt(np.diag(s2*np.linalg.inv(X.T@X))); r2=1-(e@e)/((Y-Y.mean())@(Y-Y.mean()))
    return b,se,r2,e@e,n

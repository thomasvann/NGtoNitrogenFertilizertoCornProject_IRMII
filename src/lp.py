import numpy as np, pandas as pd
def ols(y,X,hac_lags=None):
    XtX=np.linalg.inv(X.T@X); b=XtX@X.T@y; e=y-X@b; n,k=X.shape
    if hac_lags is None:
        V=XtX*(e@e)/(n-k)
    else:
        u=X*e[:,None]; S=u.T@u
        for l in range(1,hac_lags+1):
            w=1-l/(hac_lags+1); G=u[l:].T@u[:-l]; S+=w*(G+G.T)
        V=XtX@S@XtX
        if hac_lags>=0: V=V*n/(n-k)
    return b,np.sqrt(np.diag(V)),n

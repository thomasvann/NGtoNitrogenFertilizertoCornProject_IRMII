"""Reads values off page 3 of the original PDF (rendered to PNG). Usage: python tools/dots.py page3.png
The recovered numbers are stored in src/retail.py."""
import sys
import numpy as np, pandas as pd
from PIL import Image
from scipy import ndimage
a=np.array(Image.open(sys.argv[1]).convert('RGB')).astype(int)
R=a[:,586:]; off=586
r,g,b=R[...,0],R[...,1],R[...,2]
green=(g>r+30)&(g>b+15)
purple=(b>g+40)&(r>g+10)
x_of=lambda c: 2*np.exp((c-749.5)/227.2)
y_of=lambda rr: 200*np.exp((366-rr)/151.1)
pts=[]
for nm,m in [('green',green),('purple',purple)]:
    op=ndimage.binary_opening(m,structure=np.ones((5,5)))
    dt=ndimage.distance_transform_edt(op)
    lab,n=ndimage.label(op)
    for i in range(1,n+1):
        comp=(lab==i); area=comp.sum()
        ys,xs=np.nonzero(comp)
        if area<20: continue
        # find local maxima of distance transform within comp
        loc=(dt==ndimage.maximum_filter(dt,size=7))&comp&(dt>=3)
        ly,lx=np.nonzero(loc)
        # cluster maxima
        cl=[]
        for yy,xx in zip(ly,lx):
            for c in cl:
                if abs(c[0]-yy)<5 and abs(c[1]-xx)<5: c[2].append((yy,xx)); break
            else: cl.append([yy,xx,[(yy,xx)]])
        for c in cl:
            cy=np.mean([p[0] for p in c[2]]); cx=np.mean([p[1] for p in c[2]])
            pts.append((nm,cx+off,cy,area,len(cl),round(x_of(cx+off),3),round(y_of(cy),1)))
df=pd.DataFrame(pts,columns=['col','x','y','area','ncl','hh','anh']).sort_values(['col','hh'])
print(df.to_string()); print(df.groupby('col').size())

"""Reads values off page 3 of the original PDF (rendered to PNG). Usage: python tools/digitize.py page3.png
The recovered numbers are stored in src/retail.py."""
import sys
import numpy as np, pandas as pd
from PIL import Image
a=np.array(Image.open(sys.argv[1]).convert('RGB')).astype(int)
sat=np.max(a,axis=2)-np.min(a,axis=2); v=np.max(a,axis=2)
green=(a[...,1]>a[...,0]+30)&(a[...,1]>a[...,2]+15)&(v<200)
gray=(sat<25)&(v<130)
ly=np.polyfit([385.5,304.5,224.5,143.5,62.5],[0,400,800,1200,1600],1)
ry=np.polyfit([385,322,260,198,136,74],[0,2,4,6,8,10],1)
xc=np.polyfit([93,175,257,339,421,503],[2000,2005,2010,2015,2020,2025],1)
yr2x=lambda y:(y-xc[1])/xc[0]
out=[]
for y in range(1998,2027):
    x=yr2x(y); xi=int(round(x))
    rows=[i for i in range(40,384) if green[i,xi-1:xi+2].any()]
    # take the central run (line thickness); if multiple segments (steep), take midpoint of extreme rows nearest vertex
    gv=np.polyval(ly,np.median(rows)) if rows else np.nan
    # gray dashed: exclude legend/text area rows > 383
    rg=[i for i in range(40,384) if gray[i,xi-1:xi+2].any()]
    hv=np.polyval(ry,np.median(rg)) if rg else np.nan
    out.append((y,round(x,1),gv,hv,len(rows),len(rg)))
df=pd.DataFrame(out,columns=['year','px','anh','hh','ng','nh'])
print(df.round(2).to_string())

import sys,numpy as np
from check import *
a,b=M(sys.argv[1]),M(sys.argv[2]); bad=[]
for n in a.an:
    if n not in b.an: print('нет',n); continue
    c,N=a.clip(n); d,K=b.clip(n); mx=0 if N==K and set(c)==set(d) else 9
    if mx==0:
        for k in c:
            for q in c[k]: mx=max(mx,np.abs(c[k][q]-d[k][q]).max() if c[k][q].shape==d[k][q].shape else 9)
    if mx>1e-5: bad.append((n,round(float(mx),4)))
print(sys.argv[1:],len(a.an),len(b.an),'изменились:',bad)

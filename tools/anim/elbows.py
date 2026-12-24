import sys
from check import *
for fn in sys.argv[1:]:
    m=M(fn); print(m.names if fn==sys.argv[1] else ""); tr=m.reg('Hips','Spine','Neck'); ar={k:m.reg(k+'ForeArm',k+'Arm') for k in('Left','Right')}
    for a in('lat_pulldown','barbell_row'):
        c,N=m.clip(a); print(fn,a)
        for f in range(0,N//2+3,4):
            W=m.rig.world(c,f); p=lambda n:W(n)[:3,3]; H=p('Hips'); U=p('Neck')-H; U/=np.linalg.norm(U); F=np.cross([1,0,0],U); F/=np.linalg.norm(F); T=m.skin(W,tr); o=["elbow above trunk"]
            for k,sg in(('Left',1),('Right',-1)):
                E=p(k+'ForeArm'); A=m.skin(W,ar[k]); A=A[np.linalg.norm(A-E,axis=1)<.09]; u=(E-H)@U; b=T[(np.abs((T-H)@U-u)<.03)&(np.abs(T[:,0])<.12)]; t=T[np.abs((T-H)@U-u)<.03]
                if len(t) and len(b): o.append('elbow x %.3f, gap to side %4.0f mm, above back %4.0f mm (across), top y %.3f shoulder y %.3f'%(E[0]*sg,1000*((A[:,0]*sg).min()-(t[:,0]*sg).max()),1000*(-((A-H)@F).min()+((b-H)@F).min()),A[:,1].max(),p(k+'Arm')[1]))
            print("  ",f,o[-1])

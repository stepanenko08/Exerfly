import sys; from check import *
def ang(a,b,c): u=a-b; v=c-b; return np.degrees(np.arccos(np.clip(u@v/np.linalg.norm(u)/np.linalg.norm(v),-1,1)))
for fn in sys.argv[1].split(','):
    m=M(fn)
    for a in sys.argv[2].split(','):
        c,N=m.clip(a); r={k:[] for k in('Left','Right')}; h=[]
        for f in range(0,N,4):
            W=m.rig.world(c,f); p=lambda n:W(n)[:3,3]
            for k in r: r[k].append((ang(p(k+'Arm'),p(k+'ForeArm'),p(k+'Hand')),ang(p(k+'UpLeg'),p(k+'Leg'),p(k+'Foot'))))
        L,R=(np.array(r[k]).round() for k in r); print(fn,a,'elbow L',L[:,0].astype(int).tolist(),'R',R[:,0].astype(int).tolist())

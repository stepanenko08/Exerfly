# Пересечения тела со снарядами: pen.py модель.glb[,..] анимации  — глубина (мм) по частям тела; каждая деталь снаряда считается выпуклой
import sys
from check import *
from scipy.spatial import ConvexHull
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
PARTS=dict(foot=('Foot','ToeBase'),shin=('LeftLeg','RightLeg'),thigh=('UpLeg',),hips=('Hips',),trunk=('Spine','Neck'),head=('Head',),upperarm=('LeftArm','RightArm','Shoulder'),forearm=('ForeArm',),hand=('LeftHand','RightHand'))
def comps(m,node):
    n=[x for x in m.g.nodes if x.name==node][0]; out=[]
    for p in m.g.meshes[n.mesh].primitives:
        V=m.rd(p.attributes.POSITION).astype(float); I=m.rd(p.indices).astype(int).reshape(-1,3); k=np.round(V/2e-4).astype(int); _,g=np.unique(k,axis=0,return_inverse=True); g=g.ravel(); F=g[I]; N=g.max()+1
        c=connected_components(coo_matrix((np.ones(len(F)*2),(np.r_[F[:,0],F[:,1]],np.r_[F[:,1],F[:,2]])),shape=(N,N)),directed=False)[1]
        for j in np.unique(c[F[:,0]]):
            Q=V[c[g]==j]
            if node=='Barbell' and np.ptp(Q[:,0])>1.5: Q=np.array([[x,.014*np.cos(a),.014*np.sin(a)] for x in(-.6,.6) for a in np.linspace(0,6.283,24,endpoint=False)])
            try: h=ConvexHull(Q); out.append((h.equations,Q.min(0),Q.max(0),g.max() and p.material))
            except Exception: pass
    return out,(n.translation or [0,0,0]),(n.rotation or [0,0,0,1])
def run(path,anims,skip=()):
    m=M(path); lab=np.full(len(m.V),-1); names=list(PARTS)
    for i,(k,q) in enumerate(PARTS.items()): lab[m.reg(*q)]=i
    lab[m.reg('LeftHand','RightHand')]=names.index('hand')
    cache={}
    for a in anims:
        c,N=m.clip(a); props=[k for k in c if 'scale' in c[k] and k not in m.names]; res={}
        for pr in props:
            if pr not in cache: cache[pr]=comps(m,pr)
        for f in range(0,N,3):
            W=m.rig.world(c,f); P=m.skin(W,np.ones(len(m.V),bool))
            for pr in props:
                cs,t0,r0=cache[pr]; t=c[pr].get('translation'); r=c[pr].get('rotation'); Q=P-(t[min(f,len(t)-1)] if t is not None else np.array(t0)); Q=Q@qmat(r[min(f,len(r)-1)] if r is not None else r0); z=c[pr].get('scale'); z=z[min(f,len(z)-1)] if z is not None else None; Q=Q/np.where(z>1e-3,z,1) if z is not None else Q
                for ci,(eq,lo,hi,mt) in enumerate(cs):
                    s=np.where(((Q>lo)&(Q<hi)).all(1))[0]
                    if not len(s): continue
                    d=-(Q[s]@eq[:,:3].T+eq[:,3]).max(1)
                    for i in np.unique(lab[s]):
                        x=d[lab[s]==i].max()
                        if x>.004:
                            j=s[lab[s]==i][d[lab[s]==i].argmax()]; key=(pr,names[i],ci)
                            if x>res.get(key,(0,))[0]: res[key]=(x,f,P[j].round(2).tolist(),(hi-lo).round(2).tolist())
        print('==',a,N)
        for k,v in sorted(res.items(),key=lambda z:-z[1][0])[:14]: print('  %-14s %-9s %3.0f mm f%d at %s part size %s'%(k[0],k[1],v[0]*1000,v[1],v[2],v[3]))
if __name__=='__main__':
    for p in sys.argv[1].split(','): print('#####',p); run(p,sys.argv[2].split(','))

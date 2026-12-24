# Измерения по готовой модели: стопы (пол, скольжение), кисти/снаряды в ногах, гриф, колено
import sys, numpy as np
from lib import *
from scipy.spatial import cKDTree
class M:
    def __init__(s,p):
        s.g=g=GLTF2().load(p); s.b=g.binary_blob(); s.rig=Rig(g)
        node=[n for n in g.nodes if n.skin is not None][0]; ps=g.meshes[node.mesh].primitives; sk=g.skins[0]
        s.V=np.concatenate([s.rd(q.attributes.POSITION) for q in ps]); s.Nn=np.concatenate([s.rd(q.attributes.NORMAL) for q in ps])
        s.J=np.concatenate([s.rd(q.attributes.JOINTS_0) for q in ps]).astype(int); w=np.concatenate([s.rd(q.attributes.WEIGHTS_0) for q in ps]).astype(float); s.W=w/w.sum(1,keepdims=True)
        s.ibm=s.rd(sk.inverseBindMatrices).reshape(-1,4,4).transpose(0,2,1); s.names=[short(g.nodes[j].name) for j in sk.joints]
        s.an={a.name:a for a in g.animations}
    def rd(s,i):
        a=s.g.accessors[i]; bv=s.g.bufferViews[a.bufferView]; n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a.type]
        dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a.componentType]); o=(bv.byteOffset or 0)+(a.byteOffset or 0); st=bv.byteStride or dt.itemsize*n
        return np.ndarray((a.count,n),dt,s.b[o:o+st*(a.count-1)+dt.itemsize*n],0,(st,dt.itemsize)).copy()
    def clip(s,name):
        c={}; N=0
        for ch in s.an[name].channels:
            sm=s.an[name].samplers[ch.sampler]; v=s.rd(sm.output).astype(float); c.setdefault(short(s.g.nodes[ch.target.node].name),{})[ch.target.path]=v
            if ch.target.path=='rotation': N=max(N,len(v))
        return c,N
    def reg(s,*q):
        ids=[i for i,n in enumerate(s.names) if any(n.endswith(k) or n.startswith(k) for k in q)]
        return (s.W*np.isin(s.J,ids)).sum(1)>0.5
    def skin(s,W,sel,norm=False):
        A=np.stack([W(n) for n in s.names])@s.ibm; B=np.einsum('nk,nkij->nij',s.W[sel],A[s.J[sel]])
        P=np.einsum('nij,nj->ni',B[:,:3,:3],s.V[sel])+B[:,:3,3]
        if not norm: return P
        n=np.einsum('nij,nj->ni',B[:,:3,:3],s.Nn[sel]); return P,n/np.linalg.norm(n,axis=1,keepdims=True)
    def prop(s,node):
        n=[x for x in s.g.nodes if x.name==node][0]; return np.concatenate([s.rd(p.attributes.POSITION) for p in s.g.meshes[n.mesh].primitives])
def depth(P,n,q):
    d,i=cKDTree(P).query(q,distance_upper_bound=0.12); ok=np.isfinite(d); i=i[ok]
    dd=-np.einsum('ij,ij->i',q[ok]-P[i],n[i]); near=d[ok]
    return dd.max() if ok.any() else -1    # >0 — внутри, м; <0 — зазор
def lateral(P,q,sg):
    V=P[P[:,0]*sg>0]; t=cKDTree(V[:,1:]); m=-1
    for p,i in zip(q,t.query_ball_point(q[:,1:],.012)):
        if i: m=max(m,(V[i,0]*sg).max()-p[0]*sg)
    return m
def report(path,anims):
    m=M(path); legs=m.reg('UpLeg'); trunkleg=m.reg('UpLeg','Hips','Leg')
    foot={k:m.reg(k+'Foot',k+'Toe') for k in('Left','Right')}; hand={k:m.reg(k+'Hand') for k in('Left','Right')}
    for a in anims:
        c,N=m.clip(a); lo={k:[] for k in foot}; cen={k:[] for k in foot}; hd={k:[] for k in foot}; pd={k:[] for k in foot}; kn={k:[] for k in foot}; bar=[]; 
        for f in range(N):
            W=m.rig.world(c,f); P,n=m.skin(W,trunkleg,True)
            for k in foot:
                F=m.skin(W,foot[k]); lo[k].append(F[:,1].min()); s=F[F[:,1]<F[:,1].min()+.01]; cen[k].append([W(k+'ToeBase')[0,3],W(k+'ToeBase')[2,3]])
                sg=1 if k=='Left' else -1; H=m.skin(W,hand[k]); hd[k].append(min(depth(P,n,H),lateral(P,H,sg)))
                nd='Dumbbell'+k[0]
                if nd in c: Q=m.prop(nd); Q=Q@qmat(c[nd]['rotation'][f]).T+c[nd]['translation'][f]; pd[k].append(min(depth(P,n,Q),lateral(P,Q,sg)))
                h,q,an=(W(k+j)[:3,3] for j in('UpLeg','Leg','Foot')); u=h-q; v=an-q; kn[k].append(np.degrees(np.arccos(u@v/np.linalg.norm(u)/np.linalg.norm(v))))
            if 'Barbell' in c:
                x=qmat(c['Barbell']['rotation'][f])[:,0]; bar.append([np.degrees(np.arcsin(x[1])),np.degrees(np.arctan2(x[2],x[0]))])
        print('==',a,N)
        for k in foot:
            l=np.array(lo[k])*1000; q=np.array(cen[k])*1000; print('  %s sole %.1f..%.1f mm  ball drift x%.0f z%.0f mm  hand-in %.0f mm  knee %.0f..%.0f'%(k,l.min(),l.max(),*np.ptp(q,0),max(hd[k])*1000,min(kn[k]),max(kn[k])),'db-in %.0f mm'%(max(pd[k])*1000) if pd[k] else '')
        if bar: b=np.array(bar); b[:,1]=(b[:,1]+90)%180-90; print('   bar tilt %.1f..%.1f  yaw %.1f..%.1f'%(b[:,0].min(),b[:,0].max(),b[:,1].min(),b[:,1].max()))
if __name__=='__main__':
    for p in sys.argv[1].split(','): print('#####',p); report(p,sys.argv[2].split(','))

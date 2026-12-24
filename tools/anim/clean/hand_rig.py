"""Женщина: суставы пальцев на своих местах (как у мужчины), чтобы кулак обхватывал гриф.  hand_rig.py вход.glb выход.glb"""
import sys; sys.path.insert(0,'/home/claude/mx')
from check import *
src,dst=sys.argv[1:3]; m=M(src); g=m.g; b=bytearray(g.binary_blob()); rig=m.rig; W=rig.world({},0); names=m.names; sk=g.skins[0]
def ss(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def view(i,dt,n):
    a=g.accessors[i]; bv=g.bufferViews[a.bufferView]; sz=np.dtype(dt).itemsize; return np.ndarray((a.count,n),dt,b,(bv.byteOffset or 0)+(a.byteOffset or 0),(bv.byteStride or sz*n,sz))
pr=g.meshes[0].primitives[0].attributes; dtj={5121:'u1',5123:'<u2'}[g.accessors[pr.JOINTS_0].componentType]; JV=view(pr.JOINTS_0,dtj,4); WV=view(pr.WEIGHTS_0,'<f4',4); IB=view(sk.inverseBindMatrices,'<f4',16)
P=m.skin(W,np.ones(len(m.V),bool)); jid={n:i for i,n in enumerate(names)}; new={}
for sd in('Left','Right'):
    h0=W(sd+'Hand')[:3,3]; hand=m.reg(sd+'Hand'); th=np.isin(m.J,[jid[sd+f'HandThumb{i}'] for i in(1,2,3)]); tw=(m.W*th).sum(1); sel=hand&(tw<.35)
    Q=P[sel]; far=Q[np.linalg.norm(Q-h0,axis=1)>np.percentile(np.linalg.norm(Q-h0,axis=1),85)].mean(0); ax=far-h0; ax/=np.linalg.norm(ax); t=(P-h0)@ax; L=np.percentile(t[sel],99.7); print(sd,'hand length %.3f'%L)
    jt=np.array([.515,.605,.755])*L; tr=np.array([[.495,.10],[.625,.07],[.755,.06]])*L
    cen=[P[sel&(np.abs(t-x)<.008)] for x in jt]; cen=[(c.max(0)+c.min(0))/2 for c in cen]; pos=[h0+ax*x+((c-h0)-ax*((c-h0)@ax)) for x,c in zip(jt,cen)]
    f=[ss((t-c)/w+.5) for c,w in tr]; w4=np.stack([1-f[0],f[0]*(1-f[1]),f[1]*(1-f[2]),f[2]],1); ids=[jid[sd+'Hand']]+[jid[sd+f'HandIndex{i}'] for i in(1,2,3)]
    q=np.where(sel&(t>.30*L))[0]; keepf=np.isin(m.J[q],[jid[sd+'ForeArm']])
    JV[q]=np.array(ids); WV[q]=w4[q]/w4[q].sum(1,keepdims=True)
    for i,p in enumerate(pos): new[sd+f'HandIndex{i+1}']=p
    new[sd+'HandIndex4']=h0+ax*L*.98+((cen[2]-h0)-ax*((cen[2]-h0)@ax))
# новые положения костей: повороты прежние
Wn={}
def world(i):
    if i in Wn: return Wn[i]
    n=g.nodes[i]; nm=short(n.name); Pm=world(rig.parent[i]) if i in rig.parent else np.eye(4)
    if nm in new: n.translation=(np.linalg.inv(Pm)@np.r_[new[nm],1])[:3].tolist()
    t,r,s=rig.rest(i); Wn[i]=Pm@trs(t,r,s); return Wn[i]
order=[sk.joints[k] for k in range(len(names))]
for i in range(len(g.nodes)): world(i)
A0=W('Hand' if False else 'Hips')@m.ibm[names.index('Hips')]            # масштаб привязки (общий для всех костей)
for k,i in enumerate(order):
    if names[k] in new: IB[k]=(np.linalg.inv(Wn[i])@A0).T.ravel()
g.set_binary_blob(bytes(b)); g.save(dst)
m2=M(dst); P2=m2.skin(m2.rig.world({},0),np.ones(len(m2.V),bool)); print('rest pose diff mm',np.abs(P2-P).max()*1000)

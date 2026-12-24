# Зазоры опорной ладони и голени над скамьёй в тяге гантели — по вершинам готовой модели (настоящая сетка скамьи)
import sys
from check import *
def topz(B,x,z):   # высота верхней поверхности под точкой: треугольники
    A=B[:,0];u=B[:,1]-A;v=B[:,2]-A; out=np.full(len(x),-1.)
    den=u[:,0]*v[:,2]-v[:,0]*u[:,2]; k=np.abs(den)>1e-9;A,u,v,den=A[k],u[k],v[k],den[k]
    for i in range(len(x)):
        px,pz=x[i]-A[:,0],z[i]-A[:,2]; s=(px*v[:,2]-v[:,0]*pz)/den; t=(u[:,0]*pz-px*u[:,2])/den; q=(s>=-1e-4)&(t>=-1e-4)&(s+t<=1.0002)
        if q.any(): out[i]=(A[q,1]+s[q]*u[q,1]+t[q]*v[q,1]).max()
    return out
def run(fn):
    m=M(fn); c,N=m.clip('dumbbell_row'); n=[x for x in m.g.nodes if x.name=='FlatBenchRow'][0]; T=[]
    for p in m.g.meshes[n.mesh].primitives: V=m.rd(p.attributes.POSITION).astype(float); T.append(V[m.rd(p.indices).astype(int).reshape(-1,3)])
    T=np.concatenate(T)+np.array(n.translation); print(fn,'bench',T.reshape(-1,3).min(0).round(3),T.reshape(-1,3).max(0).round(3),'node',n.translation,{k:(v[0].round(3).tolist()) for k,v in c.get('FlatBenchRow',{}).items()})
    sel={'hand':m.reg('LeftHand'),'shin':m.reg('LeftLeg'),'foot':m.reg('LeftFoot','LeftToe')}
    for f in range(0,N,10):
        W=m.rig.world(c,f); o=[]
        for k,s in sel.items():
            P=m.skin(W,s); h=topz(T,P[:,0],P[:,2]); ok=h>0.3; g=(P[ok,1]-h[ok])*1000; z=P[ok,2]
            if not len(g): o.append(k+' off'); continue
            e=np.linspace(z.min(),z.max(),7); o.append(k+' z%.2f..%.2f gap '%(z.min(),z.max())+' '.join('%.0f'%g[(z>=a)&(z<=b)].min() for a,b in zip(e[:-1],e[1:]) if ((z>=a)&(z<=b)).any()))
        if f%6==0: print(f,' | '.join(o),'knee',W('LeftLeg')[:3,3].round(3),'ank',W('LeftFoot')[:3,3].round(3),'wr',W('LeftHand')[:3,3].round(3))
for q in sys.argv[1:]: run(q)

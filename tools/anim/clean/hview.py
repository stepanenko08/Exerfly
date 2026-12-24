import sys; sys.path.insert(0,'/home/claude/mx')
from check import *
import cv2
def frame(m,sd,P):
    """локальная система кисти: d — к кончикам, w — поперёк ладони (к большому пальцу), n — нормаль ладони (из ладони наружу)"""
    W=m.rig.world({},0); h=W(sd+'Hand')[:3,3]; hand=m.reg(sd+'Hand'); Q=P[hand]-h
    r=np.linalg.norm(Q,axis=1); far=Q[r>np.percentile(r,90)].mean(0); d=far/np.linalg.norm(far)
    U,S,Vt=np.linalg.svd(Q-Q.mean(0),full_matrices=False); n=Vt[2]-d*(Vt[2]@d); n/=np.linalg.norm(n)
    if n[1]>0: n=-n
    w=np.cross(d,n); 
    if w[2]<0: w=-w
    return h,d,w,n,hand
def draw(m,P,F,hand,h,R,size=700,scale=3300*1,flip=1,col=None,org=(.05,.0)):
    im=np.full((size,size,3),255,np.uint8); X=(P-h)@R.T
    f=F[hand[F].any(1)]; T=X[f]; N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
    o=np.argsort(T[:,:,2].mean(1)*flip)
    for i in o:
        if N[i,2]*flip<0: continue
        c=70+180*abs(N[i]@[.3,-.3,.9]); cc=(c,c,c) if col is None else tuple(float(x)*c/255 for x in col[f[i]].mean(0))
        p=np.c_[60+T[i,:,0]*scale,size/2+T[i,:,1]*scale*flip].astype(np.int32); cv2.fillConvexPoly(im,p,cc,cv2.LINE_AA)
    return im
if __name__=='__main__':
    out=[]
    for f in('../fix/char_m.glb','../fix/char_f2.glb'):
        m=M(f); W=m.rig.world({},0); m.S=100.; P=m.skin(W,np.ones(len(m.V),bool)); ps=m.g.meshes[0].primitives; F=m.rd(ps[0].indices).astype(int).reshape(-1,3); print(len(ps))
        for sd in('Left','Right'):
            h,d,w,n,hand=frame(m,sd,P); R=np.stack([d,w,n]); L=((P[hand]-h)@d).max(); print(f,sd,'L',L,'d',d.round(2),'n',n.round(2))
            out.append(np.hstack([draw(m,P,F,hand,h,R,scale=560/L),draw(m,P,F,hand,h,R,scale=560/L,flip=-1),draw(m,P,F,hand,h,np.stack([d,n,w]),scale=560/L)]))
    cv2.imwrite('/tmp/h.png',np.vstack(out))

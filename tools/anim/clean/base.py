import sys,os,numpy as np
sys.path.insert(0,'/home/claude/mx')
from check import M
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix,csr_matrix
from scipy.sparse.csgraph import maximum_flow,breadth_first_order
CFG=dict(m=('tm.glb','/home/claude/ath/ath.glb','/home/claude/hy/tex_final'),f=('tf.glb','/home/claude/hyf/tex_hem/ath.glb','/home/claude/hyf/tex_hem'))
class T:
    def __init__(s,k):
        glb,s.char,s.tex=CFG[k]; s.k=k; m=s.m=M('/home/claude/thumbs/'+glb); p=m.g.meshes[0].primitives[0]
        s.UV=m.rd(p.attributes.TEXCOORD_0).astype(float); s.F=m.rd(p.indices).astype(int).reshape(-1,3)
        W=m.rig.world({},0); s.W=W; s.P,s.N=m.skin(W,np.ones(len(m.V),bool),True); s.J={n:W(n)[:3,3] for n in m.names}
        key=np.round(s.P/1e-6).astype(np.int64); _,s.first,s.grp=np.unique(key,axis=0,return_index=True,return_inverse=True); s.grp=s.grp.ravel()
        s.Q=s.P[s.first]; s.FQ=s.grp[s.F]
        s.col=np.asarray(Image.open(s.tex+'/texture_pbr_20250901.png').convert('RGB')); s.nrm=np.asarray(Image.open(s.tex+'/texture_pbr_20250901_normal.png').convert('RGB')); s.S=s.col.shape[0]
    def w(s,*q): return s.m.reg(*q) # по вершинам
    def raster(s):
        c=f'/home/claude/fix/r_{s.k}.npz'
        if os.path.exists(c): z=np.load(c); s.tri,s.bc=z['tri'],z['bc']; return
        S=s.S; tri=np.full((S,S),-1,np.int32); bc=np.zeros((S,S,3),np.float32)
        for eps in(1e-6,-0.0):
          for i,f in enumerate(s.F):
            x,y=(s.UV[f]*S-.5).T; pad=1 if eps else 0
            x0,x1=max(int(np.floor(x.min()))-pad,0),min(int(np.ceil(x.max()))+pad,S-1); y0,y1=max(int(np.floor(y.min()))-pad,0),min(int(np.ceil(y.max()))+pad,S-1)
            d=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
            if abs(d)<1e-12: continue
            gx,gy=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); a=((y[1]-y[2])*(gx-x[2])+(x[2]-x[1])*(gy-y[2]))/d; b=((y[2]-y[0])*(gx-x[2])+(x[0]-x[2])*(gy-y[2]))/d; c_=1-a-b
            if eps:   # с запасом ~0.7 px за край (пиксели шва)
                h=np.array([np.hypot(x[1]-x[2],y[1]-y[2]),np.hypot(x[2]-x[0],y[2]-y[0]),np.hypot(x[0]-x[1],y[0]-y[1])])/abs(d)*0.75; mk=(a>=-h[0])&(b>=-h[1])&(c_>=-h[2])
            else: mk=(a>=0)&(b>=0)&(c_>=0)
            tri[gy[mk],gx[mk]]=i; bc[gy[mk],gx[mk]]=np.stack([a[mk],b[mk],c_[mk]],1)
        s.tri,s.bc=tri,bc; np.savez(c,tri=tri,bc=bc)
    def at(s,val):            # значение по вершинам → по пикселям (плоский массив покрытых)
        return np.einsum('nk,nk...->n...',s.b,val[s.F[s.t]])
    def flat(s):
        s.raster(); s.iy,s.ix=np.where(s.tri>=0); s.t=s.tri[s.iy,s.ix]; s.b=s.bc[s.iy,s.ix]; s.X=s.at(s.P).astype(np.float32); s.XN=s.at(s.N).astype(np.float32); s.C=s.col[s.iy,s.ix].astype(np.float32); s.NM=s.nrm[s.iy,s.ix].astype(np.float32)
    def adj(s):
        F=s.FQ; E=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); fi=np.tile(np.arange(len(F)),3); E=np.sort(E,1); o=np.lexsort((E[:,1],E[:,0])); E=E[o]; fi=fi[o]
        same=(E[1:]==E[:-1]).all(1); i=np.where(same)[0]; s.ea,s.eb,s.ee=fi[i],fi[i+1],E[i]
        a,b,c=s.Q[F[:,0]],s.Q[F[:,1]],s.Q[F[:,2]]; n=np.cross(b-a,c-a); s.area=np.linalg.norm(n,axis=1)/2; s.fn=n/np.maximum(2*s.area,1e-12)[:,None]; s.fc=(a+b+c)/3
        na,nb=s.fn[s.ea],s.fn[s.eb]; d=s.fc[s.eb]-s.fc[s.ea]; conc=np.einsum('ij,ij->i',na-nb,d)<0  # вогнутое ребро
        ang=np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i',na,nb),-1,1))); s.conc=np.where(conc,ang,0); s.el=np.linalg.norm(s.Q[s.ee[:,0]]-s.Q[s.ee[:,1]],axis=1)
    def cut(s,ua,ub,mask,crease=22.0,floor=0.06):
        """минимальный разрез по граням: ua/ub — цена метки 0/1; граница тянется в складки"""
        idx=np.full(len(s.F),-1); idx[mask]=np.arange(mask.sum()); n=mask.sum(); e=(idx[s.ea]>=0)&(idx[s.eb]>=0); a,b=idx[s.ea[e]],idx[s.eb[e]]
        w=s.el[e]*np.maximum(floor,np.exp(-(s.conc[e]/crease)**2)); K=2e6; w=(w*K).astype(np.int64)+1; A=(np.minimum(ua[mask],1e2)*K).astype(np.int64); B=(np.minimum(ub[mask],1e2)*K).astype(np.int64)
        s_,t_=n,n+1; r=np.concatenate([a,b,np.full(n,s_),np.arange(n)]); c=np.concatenate([b,a,np.arange(n),np.full(n,t_)]); v=np.concatenate([w,w,B,A])
        v=np.minimum(v,2**30).astype(np.int32); G=coo_matrix((v,(r,c)),shape=(n+2,n+2)).tocsr(); f=maximum_flow(G,s_,t_); R=G-f.flow; R.data[R.data<0]=0; R.eliminate_zeros()
        reach=np.zeros(n+2,bool); reach[breadth_first_order(R,s_,return_predecessors=False)]=True
        out=np.zeros(len(s.F),bool); out[mask]=reach[:n]; return out    # True = метка 1 (сторона источника)
    def facecol(s):
        n=len(s.F); cnt=np.bincount(s.t,minlength=n); s.FC=np.stack([np.bincount(s.t,s.C[:,i],n)/np.maximum(cnt,1) for i in range(3)],1); return s.FC
    def lap(s,v,it=6):
        F=s.FQ; n=len(s.Q); r=np.concatenate([F[:,0],F[:,1],F[:,2],F[:,1],F[:,2],F[:,0]]); c=np.concatenate([F[:,1],F[:,2],F[:,0],F[:,0],F[:,1],F[:,2]]); A=csr_matrix((np.ones(len(r)),(r,c)),shape=(n,n)); A.data[:]=1; d=np.asarray(A.sum(1)).ravel()
        for _ in range(it): v=0.5*v+0.5*(A@v)/np.maximum(d,1)
        return v
    def soft(s,lab,it=4):      # метка граней → гладкое поле по вершинам
        n=len(s.Q); w=np.repeat(s.area,3); v=np.bincount(s.FQ.ravel(),np.repeat(lab.astype(float),3)*w,n)/np.maximum(np.bincount(s.FQ.ravel(),w,n),1e-12); return s.lap(v,it)[s.grp]

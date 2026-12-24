"""Кисти с пятью отдельными пальцами (по 3 сустава) и хват, рассчитанный по коже.
hand_rig5.py вход.glb готовая_модель.glb(для масштаба) выход.glb   → выход.glb + выход.hand.json"""
import sys,json; sys.path.insert(0,'/home/claude/mx')
from hview import *
from pygltflib import Node
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.optimize import minimize
src,ref,dst=sys.argv[1:4]; R_BAR=0.0145
def ss(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def nz(v): return np.asarray(v,float)/np.linalg.norm(v)
def rot(ax,a): ax=nz(ax); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
m=M(src); g=m.g; W=m.rig.world({},0); mr=M(ref); Wr=mr.rig.world({},0)
S=np.linalg.norm(Wr('LeftForeArm')[:3,3]-Wr('LeftHand')[:3,3])/np.linalg.norm(W('LeftForeArm')[:3,3]-W('LeftHand')[:3,3]); print('scale',S)
P=m.skin(W,np.ones(len(m.V),bool)); F=m.rd(g.meshes[0].primitives[0].indices).astype(int).reshape(-1,3)
_,first,grp=np.unique(np.round(P/1e-7).astype(np.int64),axis=0,return_index=True,return_inverse=True); grp=grp.ravel(); Q=P[first]*S; FQ=grp[F]; nQ=len(Q)
E=np.unique(np.sort(np.r_[FQ[:,[0,1]],FQ[:,[1,2]],FQ[:,[0,2]]],1),axis=0); E=E[E[:,0]!=E[:,1]]
FN=['Index','Middle','Ring','Pinky']; newW={}; NODES={}; OUT={}
fullW=np.zeros((len(m.V),len(m.names))); 
for k in range(4): np.add.at(fullW,(np.arange(len(m.V)),m.J[:,k]),m.W[:,k])
dbg=[]; CUT=[]
for sd in('Left','Right'):
    h0,d,w,n,hand=frame(m,sd,P); h0=h0*S; R=np.stack([d,w,n]); X=(Q-h0)@R.T
    hq=np.zeros(nQ,bool); hq[grp[hand]]=True; hids=[i for i,x in enumerate(m.names) if x.startswith(sd+'Hand')]; share=fullW[:,hids].sum(1)
    L=X[hq][:,0].max(); near=hq&(X[:,0]>-.02)
    e=E[near[E].all(1)]; ln=np.linalg.norm(Q[e[:,0]]-Q[e[:,1]],axis=1); G=coo_matrix((np.r_[ln,ln],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(nQ,nQ)).tocsr()
    src_=np.where(near&(np.abs(X[:,0]-.01)<.008))[0]; geo=dijkstra(G,indices=src_,min_only=True); geo[~near]=-1; geo[~np.isfinite(geo)]=-1
    # кончики — самые дальние точки; суставы у ладони заданы по анатомии (мм от запястья)
    male=S*0+(L>.21); MC=dict(zip(FN,(.126,.128,.124,.117) if male else (.088,.090,.088,.080)))
    ks=[v for v in np.where(near)[0] if X[v,0]>.45*L and len(G.indices[G.indptr[v]:G.indptr[v+1]]) and (X[G.indices[G.indptr[v]:G.indptr[v+1]],0]<=X[v,0]).all()]
    ks=sorted(ks,key=lambda v:-X[v,1]); assert len(ks)==5,len(ks); tth=ks[0]; tf=dict(zip(FN,ks[1:]))
    J={}; mem=np.full(nQ,-1); g5=dijkstra(G,indices=tth); mem[(g5<.030)&near]=4
    # осевые линии: w как функция d, уточняются по своим вершинам
    mid0=np.array([X[tf[f]][1] for f in FN]); web={f:MC[f]+.020 for f in FN}; ln_={f:(X[tf[f]][1],(X[tf[f]][1]*.18) if not male else 0) for f in FN}
    ln_={f:(X[tf[f]][1]-(0 if male else 0),0.) for f in FN}
    if not male: 
        ln_['Pinky']=(X[tf['Pinky']][1],(X[tf['Pinky']][1]+.030)/.045*1.)
    fz=np.where(near&(mem<0)&(X[:,0]>min(web.values())))[0]
    for it in range(8):
        D=np.stack([np.abs(X[fz][:,1]-(ln_[f][0]+ln_[f][1]*(X[fz][:,0]-X[tf[f]][0])))+100*(X[fz][:,0]>X[tf[f]][0]+.002) for f in FN],1); lb=D.argmin(1)
        for k,f in enumerate(FN):
            q=X[fz[(lb==k)&(X[fz][:,0]>web[f])]]; bn=np.linspace(web[f],X[tf[f]][0]-.006,6); cx=[];cy=[]
            for u,v in zip(bn[:-1],bn[1:]):
                z=q[(q[:,0]>=u)&(q[:,0]<v)]
                if len(z)>4: cx.append((u+v)/2); cy.append((np.percentile(z[:,1],3)+np.percentile(z[:,1],97))/2)
            pf=np.polyfit(np.array(cx)-X[tf[f]][0],cy,1); ln_[f]=(pf[1],pf[0])
    for k,f in enumerate(FN): mem[fz[(lb==k)&(X[fz][:,0]>web[f])]]=k
    print(sd,'L %.3f'%L,[(mem==k).sum() for k in range(5)],{f:np.degrees(np.arctan(v[1])).round(0) for f,v in ln_.items()})
    def axis_of(ids):
        V=X[ids]; c=V.mean(0); _,_,vt=np.linalg.svd(V-c,full_matrices=False); a=vt[0]*np.sign(vt[0]@c); return c,a
    def center(sel,p,a,half):
        q=X[sel]; q=q[np.abs((q-p)@a)<half]; r=q-np.outer((q-p)@a,a); lo,hi=(r-p)@w0,(r-p)@n0; return p+w0*(lo.max()+lo.min())/2+n0*(hi.max()+hi.min())/2
    for k,f in enumerate(FN):
        ids=np.where(mem==k)[0]; c,a=axis_of(ids); t=(X[ids]-c)@a; tip=c+a*t.max(); tot=(tip[0]-MC[f])/a[0]
        w0=nz(np.array([0,1.,0])-a*a[1]); n0=np.cross(a,w0); n0*=np.sign(n0[2])
        pip=center(ids,tip-a*tot*.52,a,.005); dip=center(ids,tip-a*tot*.255,a,.005); mc=tip-a*tot
        pal=np.where(near&(np.abs(X[:,1]-mc[1])<.009)&(np.abs(X[:,0]-mc[0])<.009)&(mem<0))[0]; z=X[pal][:,2]; mc[2]=z.min()+(z.max()-z.min())*.40; J[f]=[mc,pip,dip,tip-a*.002]
    ids=np.where((g5<.032)&near)[0]; c,a=axis_of(ids); t=(X[ids]-c)@a; tip=c+a*t.max(); w0=nz(np.array([0,1.,0])-a*a[1]); n0=np.cross(a,w0)
    ip=center(ids,tip-a*.029,a,.005); q=X[near&(np.abs(X[:,0]-(MC['Index']-.075))<.007)]; e_=q[q[:,1]>np.percentile(q[:,1],80)]; cmc=np.array([MC['Index']-.075,e_[:,1].max()-.012,e_[:,2].mean()+.002])
    m0=ip-a*.033; q=X[near&(np.abs((X-m0)@a)<.006)&(np.linalg.norm(X-m0,axis=1)<.024)&(X[:,1]>m0[1]-.014)]; J['Thumb']=[cmc,m0,ip,tip-a*.002]
    # веса
    Wt=np.zeros((nQ,16)); allf=FN+['Thumb']                       # 0 — кисть, дальше по 3 на палец
    def chain(ps,x,wd):
        ps=np.array(ps); out=[]; 
        for j in range(3):
            t0=ps[j]; ax_=nz(ps[j+1]-ps[j]); 
            if j: ax_=nz(ax_+nz(ps[j]-ps[j-1]))
            out.append(ss(((x-t0)@ax_)/wd[j]+.5))
        f1,f2,f3=out; f2=f2*(f1>.5); f3=f3*(f2>.5); return np.stack([f1*(1-f2),f1*f2*(1-f3),f1*f2*f3],1)
    sel=np.where(near)[0]; x=X[sel]; ch=[chain(J[f],x,(.020,.011,.009)) for f in FN]
    mw=np.array([J[f][0][1] for f in FN]); sp=np.abs(np.diff(mw)).mean(); lam=np.stack([np.exp(-((x[:,1]-(J[f][0]+(J[f][1]-J[f][0])*np.clip((x[:,0]-J[f][0][0])/(J[f][1][0]-J[f][0][0]),0,1)[:,None])[:,1])/(.55*sp))**2) for f in FN],1); lam/=lam.sum(1,keepdims=True)+1e-9
    for k in range(4):
        me=mem[sel]==k; Wt[np.ix_(sel[me],range(1+3*k,4+3*k))]=ch[k][me]
        pm=mem[sel]<0; c_=ch[k][pm]; c_=np.c_[c_.sum(1),0*c_[:,0],0*c_[:,0]]; Wt[np.ix_(sel[pm],range(1+3*k,4+3*k))]=c_*lam[pm][:,k:k+1]
    ct=chain(J['Thumb'],x,(.034,.026,.012)); a0,a1=J['Thumb'][0],J['Thumb'][1]; tt=np.clip((x-a0)@(a1-a0)/((a1-a0)@(a1-a0)),0,1.0); sdv=lambda a_,b_: np.linalg.norm(x-(a_+np.outer(np.clip((x-a_)@(b_-a_)/((b_-a_)@(b_-a_)),0,1),b_-a_)),axis=1); ds=sdv(a0,a1); dt=np.minimum(sdv(a1,J['Thumb'][2]),sdv(J['Thumb'][2],J['Thumb'][3])); th_in=np.maximum(ss((.030-ds)/.018),ss((.0225-dt)/.008))
    me=mem[sel]==4; pm=mem[sel]<0
    Wt[np.ix_(sel[me],range(13,16))]=np.where((ct.sum(1)>.5)[:,None],ct,np.array([[1.,0,0]]))[me]
    sp_=sel[pm]; tw=ct[pm]*th_in[pm][:,None]; Wt[np.ix_(sp_,range(1,13))]*=(1-tw.sum(1))[:,None]; Wt[np.ix_(sp_,range(13,16))]=tw
    Wt[:,0]=1-Wt[:,1:].sum(1); Wt[:,0]=np.clip(Wt[:,0],0,1)
    A=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(nQ,nQ)).tocsr(); ok=(mem[e[:,0]]==mem[e[:,1]])|(mem[e[:,0]]<0)|(mem[e[:,1]]<0); e=e[ok]; A=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(nQ,nQ)).tocsr(); dg=np.maximum(np.asarray(A.sum(1)).ravel(),1)
    for _ in range(2): Wt=np.where(near[:,None],.5*Wt+.5*(A@Wt)/dg[:,None],Wt)
    Wt/=Wt.sum(1,keepdims=True)
    x4=mem[FQ]; br=near[FQ].all(1)&(x4.min(1)>=0)&(x4.max(1)<4)&(x4.min(1)!=x4.max(1)); CUT.append(np.zeros(0,int)); F=F[~np.isin(np.arange(len(F)),CUT[-1])] if 0 else F; print('  bridging faces',br.sum()); Fd=F
    # хват: гриф лежит в углу между ладонью и основанием пальцев
    k_=J['Index'][0]-J['Pinky'][0]; a=nz([.8*k_[0],k_[1],0])
    fl=lambda q_: np.cross(q_,[0,0,1.])*1.0                       # ось сгиба к ладони (+n)
    vs=np.where(near&(share[first]>.5))[0]; Xs=X[vs]; Ws=Wt[vs]
    def pose(ang,thumb=None):
        """ang[f]=(приведение, сгиб1, сгиб2, сгиб3) → матрицы суставов (в системе кисти)"""
        T=[np.eye(4)]
        for f in FN:
            ps=J[f]; dr=nz(ps[1]-ps[0]); q0,q1,q2,q3=ang[f]; M_=np.eye(4); ax1=nz(np.cross(dr*[1,1,0],[0,0,1.])); ax1=-ax1 if np.cross(ax1,dr)[2]<0 else ax1
            Rb=rot([0,0,1.],q0); axc=ax1
            for j,(p,r) in enumerate(zip(ps[:3],(Rb@rot(axc,q1),rot(axc,q2),rot(axc,q3)))):
                K=np.eye(4); K[:3,:3]=r; K[:3,3]=p-r@p; M_=M_@K; T.append(M_)
        ps=J['Thumb']; M_=np.eye(4); tq=np.zeros(5) if thumb is None else thumb
        dr=nz(ps[2]-ps[1]); 
        for p,r in zip(ps[:3],(rot([1.,0,0],tq[0])@rot([0,1.,0],tq[1])@rot([0,0,1.],tq[2]),TH_R(tq[3]),TH_R(tq[4]))):
            K=np.eye(4); K[:3,:3]=r; K[:3,3]=p-r@p; M_=M_@K; T.append(M_)
        return np.stack(T)
    # палец сгибается вокруг своей оси: перпендикуляр к плоскости «ноготь — фаланги»
    d1=nz(J['Thumb'][3]-J['Thumb'][2]); tn=nz(np.cross(d1,nz([.75,.0,.66]))) if 1 else 0
    # сгиб большого пальца ведёт кончик к ладони и мизинцу
    want=nz([0,-.75,.66]); tax=nz(np.cross(d1,want)); TH_R=lambda q_: rot(tax,q_)
    def skinv(T,ids=slice(None)): B=np.einsum('nk,kij->nij',Ws[ids],T); return np.einsum('nij,nj->ni',B[:,:3,:3],Xs[ids])+B[:,:3,3]
    dist=lambda V,C: np.linalg.norm((V-C)-np.outer((V-C)@a,a),axis=1)
    def dirw(f): v=J[f][1]-J[f][0]; return np.arctan2(v[1],v[0])
    base=np.arctan2(a[1],a[0])-np.pi/2; add={f:.85*(base-dirw(f)) for f in FN}
    th1=np.radians(64); ang={f:[add[f],th1,0,0] for f in FN}
    mcp=np.mean([J[f][0] for f in FN],0); e1=nz(np.cross(a,[0,0,1.])); e1*=np.sign(e1[0]); ez=np.array([0,0,1.])
    # половина толщины пальцев (по сетке) и ладони
    def half(ids,p,q_): v=nz(q_-p); x_=X[ids]; t=(x_-p)@v; k_=(t>.2*np.linalg.norm(q_-p))&(t<.8*np.linalg.norm(q_-p)); u=x_[k_]-p; pd=nz(np.cross(v,np.cross([0,0,1.],v))); z=u@pd; return (np.percentile(z,95)-np.percentile(z,5))/2
    HT={f:[half(np.where(mem==k)[0],J[f][1],J[f][2]),half(np.where(mem==k)[0],J[f][2],J[f][3])] for k,f in enumerate(FN)}; h1=np.mean([HT[f][0] for f in FN])+.001; hT=half(ids,J['Thumb'][2],J['Thumb'][3])
    q=X[near&(mem<0)&(np.abs(X[:,0]-(mcp[0]-.012))<.010)&(X[:,1]<J['Index'][0][1])&(X[:,1]>J['Pinky'][0][1])]; pn=np.percentile(q[q[:,2]>mcp[2]][:,2],70)
    nc=pn+R_BAR-.006-mcp[2]; dc=-(R_BAR+h1-nc*np.cos(th1))/np.sin(th1); C=mcp+e1*dc+ez*nc
    print('  half thickness mm',{f:(np.array(HT[f])*1000).round(1).tolist() for f in FN},'thumb %.1f'%(hT*1000),'palm %.0f'%((pn-mcp[2])*1000),'bar centre rel. MCP d %.0f n %.0f'%(dc*1000,nc*1000))
    def sdist(p,q_,C):                                             # расстояние кости до оси грифа (в плоскости ⟂ грифу)
        u=np.array([(p-C)@e1,(p-C)@ez]); v=np.array([(q_-C)@e1,(q_-C)@ez])-u; t=np.clip(-(u@v)/(v@v),0,1); return np.linalg.norm(u+t*v)
    lim=(np.radians(80),np.radians(108),np.radians(75))
    for k,f in enumerate(FN):
        for j in range(3):
            tk=[h1,HT[f][0],HT[f][1]][j]; lo=np.radians(30) if j==0 else 0; best_=lo; seen=False
            for q_ in np.arange(lo,lim[j],np.radians(1.)):
                ang[f][1+j]=q_; T=pose(ang); d_=sdist((T[1+3*k+j]@np.r_[J[f][j],1])[:3],(T[1+3*k+j]@np.r_[J[f][j+1],1])[:3],C)-(R_BAR+tk-.001)
                if d_<0 and q_>lo+np.radians(12 if j else 0): break
                best_=q_
            ang[f][1+j]=best_
        print('  ',f,np.degrees(ang[f]).round(0))
    Tf=pose(ang); segs=[((Tf[1+3*k+j]@np.r_[J[f][j],1])[:3],(Tf[1+3*k+j]@np.r_[J[f][j+1],1])[:3],[h1,HT[f][0],HT[f][1]][j]) for k,f in enumerate(FN) for j in range(3)]
    def segd(V,s_): v=s_[1]-s_[0]; t=np.clip((V-s_[0])@v/(v@v),0,1); return np.linalg.norm(V-s_[0]-np.outer(t,v),axis=1)
    TJ=J['Thumb']; ts=np.linspace(0,1,9)[:,None]
    lane=max((s_[0]-C)@a for s_ in segs[:3])+HT['Index'][0]+hT-.004; ta=np.radians(115); rT=R_BAR+hT
    tgt=C+a*(lane-.004)+(e1*np.cos(ta)+ez*np.sin(ta))*rT
    def cost(q,full=False):
        T=pose(ang,q); B=[(T[13+j]@np.r_[p,1])[:3] for j,p in ((0,TJ[1]),(1,TJ[2]),(2,TJ[3]))]; b0=np.array(TJ[0])
        V=np.concatenate([B[0]+(B[1]-B[0])*ts,B[1]+(B[2]-B[1])*ts]); V0=b0+(B[0]-b0)*ts
        rd=lambda V: np.linalg.norm((V-C)-np.outer((V-C)@a,a),axis=1); dc_=rd(V); d0=rd(V0)
        pen=np.clip(rT-dc_,0,None).max(); pen0=np.clip(R_BAR+.012-d0,0,None).max(); pf=max(np.clip(s_[2]+hT-.001-segd(V,s_),0,None).max() for s_ in segs)
        rel=B[2]-tgt; c=rel@rel*1e4*.35+(pen**2*2+pen0**2+pf**2*2)*1e4*3+np.clip(rd(B[1][None])[0]-rT-.001,0,None)**2*1e4
        c+=.35*np.sum((q/np.array([.6,.9,.5,1.1,1.5]))**2)+8*np.sum(np.clip(np.abs(q)-np.array([.55,1.0,.45,.6,.95]),0,None)**2)+8*np.clip(-q[3],0,None)**2+8*np.clip(-q[4],0,None)**2
        return (c,pen,pf,rel) if full else c
    bq=None; rng=np.random.RandomState(1)
    for s0 in range(10):
        r_=minimize(cost,np.radians([6,-20,10,25,15])+rng.uniform(-.12,.12,5),method='L-BFGS-B',bounds=[(-.35,.35),(-.75,.1),(-.35,.45),(0,.75),(0,.9)])
        if bq is None or r_.fun<bq.fun: bq=r_
    c_,p1,p2,rel=cost(bq.x,True); print('  thumb',np.degrees(bq.x).round(0),'cost %.3f in bar %.1f in fingers %.1f mm off %s'%(c_,p1*1000,p2*1000,(rel*1000).round(0)))
    # данные
    names=[sd+'Hand'+f+str(j+1) for f in allf for j in range(3)]
    def rel_rot(T): 
        o=[]; 
        for k in range(5):
            pr=np.eye(3)
            for j in range(3): r=T[1+3*k+j][:3,:3]; o.append(pr.T@r); pr=r
        return o
    def uni(a1,a2,a3,thq,sp_=.3): return pose({f:[add[f]*sp_,*np.radians([a1*(1+.12*k),a2*(1+.08*k),a3])] for k,f in enumerate(FN)},np.radians(thq))
    poses=dict(fist=pose(ang,bq.x),relax=uni(16,22,12,[0,0,0,8,10]),flat=uni(2,3,2,[0,0,0,0,0],0))
    Rw=wR=W(sd+'Hand')[:3,:3]; Rw=Rw/np.linalg.norm(Rw,axis=0); B=Rw.T@R.T                # система кисти (d,w,n) → кость
    OUT[sd]=dict(axis=(B@a).tolist(),palm=(B@[0,0,1.]).tolist(),dir=(B@[1.,0,0]).tolist(),poses={k:{nm:mat2q(B@r@B.T).tolist() for nm,r in zip(names,rel_rot(T))} for k,T in poses.items()})
    iW=np.linalg.inv(W(sd+'Hand')); 
    loc=lambda x_: (iW@np.r_[(h0+R.T@x_)/S,1])[:3]
    NODES[sd]=(names,[[loc(p) for p in J[f]] for f in allf],loc(C)); newW[sd]=(near,Wt,share)
    print('  joints mm',{f:[(p*1000).round(0).astype(int).tolist() for p in J[f]] for f in ('Index','Thumb')})
    for q in ('flat','relax','fist'):
        V=X.copy(); V[vs]=skinv(poses[q]); bar=[]
        for flip in(1,-1): dbg.append(draw(m,(V)[grp],Fd,hand,np.zeros(3),np.eye(3),scale=520/L,flip=flip))
        sc=520/L
        for im_,fl_ in((dbg[-2],1),(dbg[-1],-1)):
            if q=='fist':
                y=[C+a*t for t in(-.09,-.055,.055,.09)]
                for u,v in((0,1),(2,3)): cv2.line(im_,tuple(int(z) for z in(60+y[u][0]*sc,350+y[u][1]*sc*fl_)),tuple(int(z) for z in(60+y[v][0]*sc,350+y[v][1]*sc*fl_)),(0,0,255),int(2*R_BAR*sc))
        sidev=draw(m,V[grp],Fd,hand,np.zeros(3),np.array([[1.,0,0],[0,0,1.],[0,1.,0]]),scale=520/L); 
        cv2.circle(sidev,(int(60+C[0]*520/L),int(350+C[2]*520/L)),int(R_BAR*520/L),(0,0,255),2); dbg.append(sidev)
rows=[np.hstack(dbg[i:i+3]) for i in range(0,len(dbg),3)]; cv2.imwrite(dst+'.png',np.vstack([np.hstack(rows[i:i+3]) for i in range(0,len(rows),3)]))
# ---- запись: новые кости, веса, матрицы привязки
sk=g.skins[0]; old=[i for i,x in enumerate(m.names) if 'HandIndex' in x or 'HandThumb' in x]; keep=[i for i in range(len(m.names)) if i not in old]
hs=W('LeftHand'); joints=[sk.joints[i] for i in keep]; ibm=[m.ibm[i] for i in keep]; nm2=[m.names[i] for i in keep]; Wh_ibm={}
fw=fullW[:,keep]; Wn=np.zeros((len(m.V),len(keep)+30)); Wn[:,:len(keep)]=fw; pre='mixamorig:'
for si,sd in enumerate(('Left','Right')):
    hi=[i for i,x in enumerate(g.nodes) if x.name and short(x.name)==sd+'Hand'][0]; hn=g.nodes[hi]
    def drop(i):
        for c in list(g.nodes[i].children or []): drop(c)
        g.nodes[i].name='old_'+str(i); g.nodes[i].children=[]
    for c in list(hn.children or []): drop(c)
    hn.children=[]; nms,pos,cl=NODES[sd]; hb=m.ibm[m.names.index(sd+'Hand')]
    for k in range(5):
        par_=hi; pp=np.zeros(3)
        for j in range(4):
            g.nodes.append(Node(name=pre+(nms[3*k+j] if j<3 else nms[3*k][:-1]+'4'),translation=(pos[k][j]-pp).tolist(),rotation=[0,0,0,1],scale=[1,1,1],children=[])); ni=len(g.nodes)-1
            g.nodes[par_].children.append(ni); par_=ni; pp=pos[k][j]
            if j<3: T=np.eye(4); T[:3,3]=-pos[k][j]; joints.append(ni); ibm.append(T@hb); nm2.append(nms[3*k+j])
    g.nodes.append(Node(name=pre+sd+'HandGrip',translation=cl.tolist(),rotation=[0,0,0,1],scale=[1,1,1])); hn.children.append(len(g.nodes)-1)
    near,Wt,share=newW[sd]; v=np.where(near[grp]&(share>0))[0]; w16=Wt[grp[v]]*share[v][:,None]; col=nm2.index(sd+'Hand'); Wn[v,col]=w16[:,0]; b0=len(keep)+15*si; Wn[v,b0:b0+15]=w16[:,1:]
# вершины, у которых был вес старых пальцев вне near
lost=1-Wn.sum(1); Wn[:,0]+=0; bad=np.where(lost>1e-3)[0]; print('weight fix',len(bad))
for v in bad: Wn[v,nm2.index(('Left' if P[v,0]>0 else 'Right')+'Hand')]+=lost[v]
o=np.argsort(-Wn,1)[:,:4]; w4=np.take_along_axis(Wn,o,1); w4/=w4.sum(1,keepdims=True)
b=bytearray(g.binary_blob()); pr=g.meshes[0].primitives[0].attributes
def view(i,dt,k):
    a=g.accessors[i]; bv=g.bufferViews[a.bufferView]; sz=np.dtype(dt).itemsize; return np.ndarray((a.count,k),dt,b,(bv.byteOffset or 0)+(a.byteOffset or 0),(bv.byteStride or sz*k,sz))
view(pr.JOINTS_0,{5121:'u1',5123:'<u2'}[g.accessors[pr.JOINTS_0].componentType],4)[:]=o; view(pr.WEIGHTS_0,'<f4',4)[:]=w4
ix=g.accessors[g.meshes[0].primitives[0].indices]; I_=view(g.meshes[0].primitives[0].indices,{5123:'<u2',5125:'<u4'}[ix.componentType],1); cf=np.concatenate(CUT)
for q in range(3): I_[cf*3+q]=I_[cf*3]
from pygltflib import Accessor,BufferView
while len(b)%4: b+=b'\0'
arr=np.array([x.T.ravel() for x in ibm],'<f4'); g.bufferViews.append(BufferView(buffer=0,byteOffset=len(b),byteLength=arr.nbytes)); b+=arr.tobytes()
g.accessors.append(Accessor(bufferView=len(g.bufferViews)-1,componentType=5126,count=len(arr),type='MAT4')); sk.inverseBindMatrices=len(g.accessors)-1; sk.joints=joints; g.buffers[0].byteLength=len(b)
g.set_binary_blob(bytes(b)); g.save(dst); json.dump(OUT,open(dst.replace('.glb','.hand.json'),'w'))
m2=M(dst); P2=m2.skin(m2.rig.world({},0),np.ones(len(m2.V),bool)); print('joints',len(joints),'rest diff mm',np.abs(P2-P).max()*S*1000)

from seg import *
import cairosvg
OR=np.array([255,96,60.])
def ss(x): x=np.clip(x,0,1); return x*x*(3-2*x)
class Field:              # гладкое поле цвета в 3D по «хорошим» пикселям
    def __init__(f,X,C,N=None,vox=0.0025):
        k=np.floor(X/vox).astype(np.int64); _,i,c=np.unique(k,axis=0,return_inverse=True,return_counts=True); i=i.ravel(); n=len(c); f.c=c
        f.X=np.stack([np.bincount(i,X[:,j],n)/c for j in range(3)],1); f.C=np.stack([np.bincount(i,C[:,j],n)/c for j in range(3)],1); f.t=cKDTree(f.X); f.vox=vox
    def __call__(f,Q,sig,k=48,vox=None):
        v=vox or max(0.002,sig/3); key=np.floor(Q/v).astype(np.int64); _,i,c=np.unique(key,axis=0,return_inverse=True,return_counts=True); i=i.ravel(); n=len(c)
        q=np.stack([np.bincount(i,Q[:,j],n)/c for j in range(3)],1); d,j=f.t.query(q,k=k,workers=-1); sg=np.maximum(sig,d[:,3:4]); w=np.exp(-.5*(d/sg)**2)+1e-12; val=(f.C[j]*w[...,None]).sum(1)/w.sum(1,keepdims=True)
        t=cKDTree(q); d,j=t.query(Q,k=min(6,n),workers=-1); w=1/(d+v*.15)**2; return (val[j]*w[...,None]).sum(1)/w.sum(1,keepdims=True)
FACE=dict(m=(-1,1.682,1.618,1.657),f=(1,1.629,1.553,1.585))
def geom(s,shoe,cloth):
    """Сгладить кожу рук и ног (бороздки, царапины), не меняя толщину; края одежды и обуви не трогаем"""
    from pygltflib import GLTF2
    n=len(s.Q); lab=(shoe*2+cloth); skinf=lab==0; bad=np.zeros(n,bool); bad[s.FQ[~skinf&~((np.abs(s.hem[s.F].mean(1)+.022)<.072) if s.k=='f' else np.zeros(len(s.F),bool))].ravel()]=True; hh=s.w('LeftHand','RightHand','Head'); bad[s.grp[hh]]=True
    d=cKDTree(s.Q[bad]).query(s.Q)[0]; w=ss(d/np.where(s.Q[:,1]>.4,.004,.012))[:,None]; w[s.Q[:,1]>s.J['Neck'][1]+.02]*=0
    if s.k=='f':
        ax_=np.abs(s.Q[:,0]); fr=np.zeros(n); np.maximum.at(fr,s.grp,s.N[:,2]); ex=ss((ax_-.075)/.015)*ss((.168-ax_)/.015)*ss((s.Q[:,1]-1.33)/.02)*ss((1.475-s.Q[:,1])/.015)*(fr>.05); 
    else:
        bk0=np.zeros(n); np.minimum.at(bk0,s.grp,s.N[:,2]); ex=ss((.13-np.abs(s.Q[:,0]))/.03)*ss((s.Q[:,1]-1.08)/.04)*ss((1.32-s.Q[:,1])/.04)*(bk0<-.3)*~s.w('LeftForeArm','RightForeArm','LeftHand','RightHand')[s.first]
    F=s.FQ; r=np.concatenate([F[:,0],F[:,1],F[:,2],F[:,1],F[:,2],F[:,0]]); c=np.concatenate([F[:,1],F[:,2],F[:,0],F[:,0],F[:,1],F[:,2]]); A=csr_matrix((np.ones(len(r)),(r,c)),shape=(n,n)); A.data[:]=1; D=np.maximum(np.asarray(A.sum(1)),1); q=s.Q.astype(float).copy()
    for _ in range(16):
        q=q+w*.5*((A@q)/D-q); q=q-w*.52*((A@q)/D-q)
    if s.k=='f':
        hq=s.hem[s.first]; hz=ss((.072-np.abs(hq+.022))/.02)[:,None]
    n0=np.zeros((n,3)); f0=np.cross(s.Q[F[:,1]]-s.Q[F[:,0]],s.Q[F[:,2]]-s.Q[F[:,0]])
    for i in range(3): np.add.at(n0,F[:,i],f0)
    n0/=np.maximum(np.linalg.norm(n0,axis=1,keepdims=True),1e-12); dq=q-s.Q; tg=ss((d-.008)/.012)[:,None]*(s.Q[:,1:2]<s.J['Neck'][1])
    if s.k=='f': tg=np.maximum(tg,(hz>0)*1.)
    dq=dq*tg+n0*np.einsum('ij,ij->i',dq,n0)[:,None]*(1-tg); ln=np.linalg.norm(dq,axis=1,keepdims=True); print('  moved >4mm:',int((ln>.004).sum()),s.Q[ln[:,0]>.004][:6].round(3).tolist()); cl_=np.full((n,1),.004)
    if s.k=='f': cl_+=hz*.010
    q=s.Q+dq*np.minimum(1,cl_/np.maximum(ln,1e-9))
    for _ in range(40):                                 # складки ткани: только вдоль нормали
        dl=(A@q)/D-q; q=q+ex[:,None]*.5*n0*np.einsum('ij,ij->i',dl,n0)[:,None]
    # лицо: вторая половина — зеркало удачной
    good,ye,ym,yl=FACE[s.k]; X=s.X; hw=s.w('Head'); a=(np.abs(X[:,0])<.075)&(X[:,2]>-.01)&(X[:,1]>ym-.07)&(X[:,1]<ye+.06)&(X[:,0]*good>-.002); tr=cKDTree(X[a]); on=np.zeros(n,bool); on[s.grp[hw]]=True; vi=np.where(on&(np.abs(q[:,0])<.066)&(q[:,2]>-.01)&(q[:,1]>ym-.06)&(q[:,1]<ye+.05)&(q[:,0]*good<.0015))[0]
    v=q[vi]; wm=ss((.0015-v[:,0]*good)/.004)*ss((.064-np.abs(v[:,0]))/.014)*ss((v[:,1]-ym+.055)/.015)*ss((ye+.045-v[:,1])/.012)*ss((v[:,2]+.01)/.015); d,j=tr.query(v*[-1,1,1]); tgt=X[a][j]*[-1,1,1]; print('  face half: max shift %.1f mm'%(d*wm).max().__mul__(1000)); q[vi]=v+(tgt-v)*wm[:,None]; w=w.copy(); w[vi]=np.maximum(w[vi],wm[:,None])
    print('  geometry: max move %.1f mm'%(np.linalg.norm(q-s.Q,axis=1).max()*1000)); mv=np.linalg.norm(q-s.Q,axis=1)>1e-6
    fn=np.cross(q[F[:,1]]-q[F[:,0]],q[F[:,2]]-q[F[:,0]]); vn=np.zeros((n,3))
    for i in range(3): np.add.at(vn,F[:,i],fn)
    vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12)
    g=GLTF2().load(s.char); b=bytearray(g.binary_blob()); pr=g.meshes[0].primitives[0]; V=s.m.V.astype(float); L,_,_,_=np.linalg.lstsq(np.c_[V,np.ones(len(V))],s.P,rcond=None); err=np.abs(np.c_[V,np.ones(len(V))]@L-s.P).max(); R=L[:3].T; print('  bind fit err %.2g'%err)
    Pn=np.linalg.solve(R,(q[s.grp]-L[3]).T).T; No=s.m.Nn.astype(float); Rn=R/np.cbrt(np.linalg.det(R)); Nw=vn[s.grp]; wt=w[s.grp]; Nn=np.linalg.solve(Rn,Nw.T).T; Nn=No*(1-wt)+Nn*wt; Nn/=np.linalg.norm(Nn,axis=1,keepdims=True); keep=~mv[s.grp]; Pn[keep]=V[keep]
    for ai,arr in((pr.attributes.POSITION,Pn),(pr.attributes.NORMAL,Nn)):
        a=g.accessors[ai]; bv=g.bufferViews[a.bufferView]; st=bv.byteStride or 12; o=(bv.byteOffset or 0)+(a.byteOffset or 0); np.ndarray((a.count,3),'<f4',b,o,(st,4))[:]=arr.astype('<f4')
    a=g.accessors[pr.attributes.POSITION]; a.min=Pn.min(0).tolist(); a.max=Pn.max(0).tolist(); s.Pnew=q[s.grp]; g.set_binary_blob(bytes(b)); g.save(f'/home/claude/fix/char_{s.k}.glb'); return f'/home/claude/fix/char_{s.k}.glb'
def run(k):
    s=T(k); shoe,cloth=segment(s); char=geom(s,shoe,cloth); s.X=s.at(s.Pnew).astype(np.float32); X=s.X; C=s.C.copy(); NM=s.NM.copy(); lum=C.mean(1); sat=C[:,0]-C[:,2]
    ls=s.at(s.soft(shoe,7)); lc=s.at(s.soft(cloth,3))
    if k=='f': s.hem=hemf(s,s.Pnew); h=s.at(s.hem); near=(h<.5)&(h>-.1)&(s.at((s.hem>5).astype(float))<.01); lc=np.where(near,.5-h/0.02,lc)
    for sd in('Left','Right'):
        a_,b_=s.J[sd+'Arm'],s.J[sd+'ForeArm']; ax=b_-a_; L=np.linalg.norm(ax); ax=ax/L; mi=np.where(s.at(s.w(sd+'Arm',sd+'ForeArm').astype(float))>.5)[0]; v=X[mi]-a_; tm=v@ax; r=v-np.outer(tm,ax); e1=np.cross(ax,[0,0,1.]); e1/=np.linalg.norm(e1); e2=np.cross(ax,e1); B_=30; b=(np.arctan2(r@e2,r@e1)+np.pi)/(2*np.pi)*B_; ib=np.floor(b).astype(int)%B_; cl=(lc[mi]>.5)&(tm<.2)
        rim=np.array([np.percentile(tm[(ib==q)&cl],99.) if ((ib==q)&cl).sum()>50 else np.nan for q in range(B_)]); md=np.nanmedian(rim); rim=np.nan_to_num(rim,nan=md); med=ndimage.median_filter(rim,11,mode='wrap'); rim=np.minimum(rim,med+.002); rim=np.minimum(rim,.1095) if k=='f' else rim; rim=ndimage.gaussian_filter1d(rim,1.2,mode='wrap'); print(' sleeve rim',sd,rim.round(3)[::4]); bb=b-.5; i0=np.floor(bb).astype(int); fr=bb-i0; tr_=rim[i0%B_]*(1-fr)+rim[(i0+1)%B_]*fr; cu=np.clip(.5-(tm-(tr_+(.0 if k=='f' else .002)))/.02,0,1); lc[mi]=np.minimum(lc[mi],cu); q_=(tm>.03)&(k=='f'); lc[mi[q_]]=cu[q_]
    if k=='m':
        for sd in('Left','Right'):
            h_,kn=s.J[sd+'UpLeg'],s.J[sd+'Leg']; ax=kn-h_; L=np.linalg.norm(ax); ax=ax/L; mi=np.where((X[:,0]*h_[0]>0)&(X[:,1]>.45)&(X[:,1]<.86)&(np.abs(X[:,0])<.30))[0]; mi=mi[s.at(s.w('LeftUpLeg','RightUpLeg','LeftLeg','RightLeg','Hips').astype(float))[mi]>.5]
            v=X[mi]-h_; tm=v@ax*1.0; r=v-np.outer(tm,ax); an=np.arctan2(r[:,2],r[:,0]); B_=36; b=((an+np.pi)/(2*np.pi)*B_); ib=np.floor(b).astype(int)%B_; rr=np.linalg.norm(r,axis=1); cl=lc[mi]>.5
            rim=np.array([np.percentile(tm[(ib==q)&cl],99.0) if ((ib==q)&cl).sum()>50 else np.nan for q in range(B_)]); med=ndimage.median_filter(np.nan_to_num(rim,nan=np.nanmedian(rim)),9,mode='wrap'); rim=ndimage.gaussian_filter1d(np.minimum(np.nan_to_num(rim,nan=np.nanmedian(rim)),med+.002),1.4,mode='wrap'); print(' rim',sd,(rim/L).round(3)[::4])
            bb=b-.5; i0=np.floor(bb).astype(int); fr=bb-i0; tr_=rim[i0%B_]*(1-fr)+rim[(i0+1)%B_]*fr
            inn=.5-(tm-(tr_-.005))/.02; lc[mi]=np.maximum(lc[mi],np.where(tm>.15*L,np.clip(inn,0,1),0)); out_=.5-(tm-(tr_+.003))/.02; lc[mi]=np.minimum(lc[mi],np.clip(out_,0,1))
    head=s.at(s.w('Head').astype(float)); hand=s.at(s.w('LeftHand','RightHand').astype(float)); 
    for sd in('Left','Right'):                             # запястье — как кожа руки, без швов
        a_=s.J[sd+'Hand']; ax=s.J[sd+'HandIndex1']-a_; ax/=np.linalg.norm(ax); m=(hand>0)&(X[:,0]*a_[0]>0); hand[m]*=ss(((X[m]-a_)@ax-.040)/.025)
    ks=ss((ls-.5)/.12+.5); kc=ss((lc-.5)/.12+.5); kc=np.where(X[:,1]<.35,0,kc)
    bnd=((np.abs(ls-.5)<.08)|(np.abs(lc-.5)<.08))&(head<.5); bt=cKDTree(X[bnd][::3]); db=bt.query(X,workers=-1,distance_upper_bound=.05)[0]; db=np.where(np.isfinite(db),db,.05)
    red=(C[:,0]>C[:,1]+22)&(C[:,0]>C[:,2]+18)
    isC=lc>.5; isS=ls>.5; isK=~isC&~isS&(head<.5)
    # --- ткань
    okC=isC&(lum<72)&~red; bad=isC&~okC; zone=np.zeros(len(X),bool)
    def box(x0,x1,y0,y1,back): return isC&(X[:,0]>x0)&(X[:,0]<x1)&(X[:,1]>y0)&(X[:,1]<y1)&((s.XN[:,2]<-.1) if back else (s.XN[:,2]>.05))
    if k=='m': zone|=box(-.17,-.03,1.34,1.475,False)|box(.02,.18,1.31,1.475,False)|box(-.08,.08,1.42,1.535,True)
    else: zone|=box(-.08,.08,1.33,1.45,False)|box(.04,.155,1.28,1.41,False)|box(-.07,.07,1.37,1.47,True)
    if bad.any(): t=cKDTree(X[bad][::2]); db2=t.query(X,workers=-1,distance_upper_bound=.02)[0]
    fixC=isC&((db2<.0035)|zone|(db<.004)); src=okC&~fixC&(lum>8)
    if k=='f':   # пунктир на левой штанине
        th=isC&(h<0)&(h>-.085)&near; fixC|=th; src&=~th|((lum>14)&(lum<45)); zone|=th
    F=Field(X[src],C[src]); C[fixC]=F(X[fixC],.006)
    if zone.any(): d=cKDTree(X[isC&~zone][::4]).query(X[zone],workers=-1)[0]; a=ss(d/.02)[:,None]; C[zone]=C[zone]*(1-a)+F(X[zone],.016,k=120)*a
    if k=='f': a=ss((h[th]+.085)/.045)[:,None]; C[th]=C[th]*(1-a)+F(X[th],.014)*a
    if k=='m': bk=isC&(s.XN[:,2]<0)&(np.abs(X[:,0])<.14)&(X[:,1]>1.07)&(X[:,1]<1.33); a=(ss((.14-np.abs(X[bk,0]))/.04)*ss((X[bk,1]-1.07)/.04)*ss((1.33-X[bk,1])/.04))[:,None]; Fc=Field(X[src&~bk|(src&(np.arange(len(X))%7==0))],C[src&~bk|(src&(np.arange(len(X))%7==0))],vox=.007); C[bk]=C[bk]*(1-a)+Fc(X[bk],.035,k=200)*a; bkw=a[:,0]
    if k=='f': cr=isC&(X[:,0]>.03)&(X[:,0]<.175)&(X[:,1]>1.33)&(X[:,1]<1.475)&(s.XN[:,2]>0); Fc=Field(X[src],C[src],vox=.006); a=(ss((X[cr,0]-.03)/.02)*ss((.175-X[cr,0])/.02)*ss((X[cr,1]-1.33)/.02)*ss((db[cr]-.004)/.01))[:,None]; C[cr]=C[cr]*(1-a)+Fc(X[cr],.022,k=150)*a
    # --- кожа рук, ног, шеи
    okK=isK&(sat>38)&(lum>88)&(db>.006)&(hand<.5)&(C[:,0]>C[:,1])&(C[:,1]>C[:,2]); G=Field(X[okK],C[okK]); limb=isK&(hand<.5)
    G2=Field(X[okK],C[okK],vox=.005); bk_=ss((.15-s.XN[limb,2])/.3)[:,None]; hl=ss(hand[limb]/.5)[:,None]; keepC=C[limb].copy(); base=G2(X[limb],.013,k=150)*(1-bk_)+G2(X[limb],.021,k=150)*bk_; w=ss((.5-hand[limb])/.5+0)[:,None] if False else 1.0; C[limb]=base*(1-hl)+keepC*hl
    fing=(hand>=.5)&~isC&((lum<95)|(sat<35)); hk=(hand>=.5)&(lum>105)&(sat>40); H=Field(X[hk],C[hk],vox=.0015)
    t=cKDTree(X[fing]) if fing.any() else None
    if t is not None: d=t.query(X,workers=-1,distance_upper_bound=.004)[0]; fx=(hand>=.5)&(d<.0025); C[fx]=H(X[fx],.004)
    # --- обувь
    okS=isS&(lum>185)&(sat<22)&(db>.004); B=Field(X[okS],C[okS]); fixS=isS&(~okS|(db<.005)); C[fixS]=B(X[fixS],.005); toe=isS&(X[:,1]>.025)&(s.XN[:,1]>.15)&(X[:,2]>s.J['LeftToeBase'][2]-.05); C[toe]=B(X[toe],.010,k=96)
    # --- смешивание у границ (сглаженный край ~2 мм)
    e=(db<.006)&(head<.5)
    skinE=G(X[e],.009); clE=F(X[e],.006); shE=B(X[e],.005); a=kc[e][:,None]; b=ks[e][:,None]; C[e]=(skinE*(1-a)+clE*a)*(1-b)+shE*b
    # --- рельеф: плоско там, где перекрасили
    flat=np.array([128,128,255.]); fl=np.zeros(len(X)); fl[zone]=1; fl=np.maximum(fl,np.where(isK|isS,ss((.010-db)/.006),0)); fl=np.maximum(fl,np.where(bad|(isC&(db2<.004)),1,0))
    fl[toe]=1; fl[limb]=1
    if k=='m': fl[bk]=np.maximum(fl[bk],bkw)
    else: fl[cr]=np.maximum(fl[cr],ss((X[cr,0]-.03)/.02)*ss((X[cr,1]-1.33)/.02))
    if zone.any():  # мягкий край у зон
        t=cKDTree(X[isC&~zone][::4]); d=t.query(X[zone],workers=-1)[0]; fl[zone]=np.maximum(ss(d/.022),0)
        if k=='f': fl[th]=ss((h[th]+.085)/.045)
    NM=NM*(1-fl[:,None])+flat*fl[:,None]
    # --- полоски на шортах: одна ровная линия снаружи каждой штанины
    def line(d,half): return ss((half+.0005-d)/.001)[:,None]
    for sd,sg in(('Left',1),('Right',-1)):
        h,kn=s.J[sd+'UpLeg'],s.J[sd+'Leg']; ax=kn-h; L=np.linalg.norm(ax); ax=ax/L; tt=(X-h)@ax/L; r=X-h-np.outer((X-h)@ax,ax); ang=np.degrees(np.arctan2(r[:,2]*1.0,r[:,0]*sg))
        t0=.485 if k=='m' else .40; m=isC&(X[:,0]*sg>0)&(np.abs(tt-t0)<.05)&(db>.003); rad=np.linalg.norm(r,axis=1); u=np.maximum(np.abs(np.radians(ang))*rad-.032,0); d=np.hypot(u,(tt-t0)*L); a=line(d[m],.0016); C[m]=C[m]*(1-a)+OR*a; q=np.where(m)[0][d[m]<.003]; NM[q]=flat
    X3_=s.at(s.Pnew)
    # --- кант реглана (женщина)
    if k=='f':
        rough=dict(back=[(.040,1.487,-.100),(.075,1.455,-.112),(.105,1.425,-.128),(.135,1.375,-.135),(.150,1.335,-.128),(.158,1.31,-.120)],front=[(.075,1.46,-.018),(.105,1.44,-.005),(.130,1.405,.012),(.155,1.355,.016),(.163,1.33,.012),(.166,1.312,.0)])
        t=cKDTree(s.Q)
        rd=(s.C[:,0]>s.C[:,1]+30)&(s.C[:,0]>s.C[:,2]+30)&isC
        for nm,p in rough.items():
            p=np.array(p); q=np.concatenate([np.linspace(p[i],p[i+1],12,endpoint=False) for i in range(len(p)-1)]+[p[-1:]]); Y=X[rd].copy(); Y[:,0]=np.abs(Y[:,0]); d,j=cKDTree(q).query(Y,distance_upper_bound=.014); o=np.isfinite(d); n=len(q)
            sm=lambda v: ndimage.gaussian_filter1d(v,3,axis=0,mode='nearest'); num=np.stack([np.bincount(j[o],Y[o][:,c]-q[j[o],c],n) for c in range(3)],1); den=np.bincount(j[o],minlength=n)[:,None].astype(float)
            off=sm(num/np.maximum(den,1)*(den>5))/np.maximum(sm((den>5).astype(float)),.05); q=q+off; tt_=np.linspace(-1,1,n); q=np.stack([np.polyval(np.polyfit(tt_,q[:,c],4,w=.15+np.minimum(den[:,0]/30,1)),tt_) for c in range(3)],1); print(k,nm,'pts',int(o.sum()),'coverage %.2f'%(den>5).mean())
            fine=np.stack([np.interp(np.linspace(0,n-1,600),np.arange(n),q[:,c]) for c in range(3)],1)
            for sg in(1,-1):
                z=fine*[sg,1,1]; X3=X3_; m=isC&(X[:,0]*sg>.02)&(X[:,1]>1.29)&(X[:,1]<1.50); m&=(s.XN[:,2]>.0) if nm=='front' else (s.XN[:,2]<.0); mi=np.where(m)[0]; tz=cKDTree(X3[mi][:,:2]); dd,ii=tz.query(z[:,:2],k=20); zz=X3[mi][ii,2]; ok_=np.abs(zz-z[:,2:3])<.04; z=z.copy(); z[:,2]=np.where(ok_.any(1),(zz*ok_).sum(1)/np.maximum(ok_.sum(1),1),z[:,2]); z[:,2]=ndimage.gaussian_filter1d(z[:,2],5,mode='nearest')
                d,j=cKDTree(z).query(X3[mi],workers=-1,distance_upper_bound=.016); o=np.isfinite(d)&(j>10)&(j<len(z)-14); mi,d=mi[o],d[o]; a=ss((.014-d)/.006)[:,None]; C[mi]=C[mi]*(1-a)+F(X[mi],.012)*a; NM[mi]=NM[mi]*(1-a)+flat*a
                a=line(d,.0013)*ss((db[mi]-.003)/.001)[:,None]; C[mi]=C[mi]*(1-a)+OR*a
    # --- логотип сайта: проекция спереди
    cx,cy,w=(.102,1.397,.086) if k=='m' else (.103,1.345,.072); im=np.asarray(Image.open('mark.png').convert('RGBA')).astype(float)[...,3]/255; im=ndimage.gaussian_filter(im,1.2); n=im.shape[0]
    m=isC&(np.abs(X[:,0]-cx)<w/2)&(np.abs(X[:,1]-cy)<w/2)&(s.XN[:,2]>.05); u=((X[m,0]-cx)/w+.5)*(n-1); v=(.5-(X[m,1]-cy)/w)*(n-1); a=ndimage.map_coordinates(im,[v,u],order=1)[:,None]; C[m]=C[m]*(1-a)+OR*a
    # --- лицо: удачная половина зеркально на вторую, швы сглажены
    good,ye,ym,yl=FACE[k]; X2=s.at(s.Pnew)
    fz=(head>.5)&(X[:,2]>-.01)&(np.abs(X[:,0])<.075)&(X[:,1]>ym-.06)&(X[:,1]<ye+.05); fi=np.where(fz)[0]; Xf=X[fi]; tf=cKDTree(Xf); sub=Xf[::40]
    x0=0.0
    side=(Xf[:,0]-x0)*good; wm=ss((.0015-side)/.003)*ss((.064-np.abs(Xf[:,0]-x0))/.010); q=wm>0; mir=X2[fi[q]]*[-1,1,1]; d,j=tf.query(mir,k=4,workers=-1); w=1/(d+.0002)**2; Cm=(C[fi][j]*w[...,None]).sum(1)/w.sum(1,keepdims=True); C[fi[q]]=C[fi[q]]*(1-wm[q][:,None])+Cm*wm[q][:,None]
    ax_=np.abs(X[:,0]-x0); y=X[:,1]; sk=(C[:,0]-C[:,2]>38)&(C.mean(1)>85); hs=(head>.5)&(X[:,2]>-.06)&(y>ym-.075)&(y<ye+.07); hair=hs&~sk&(y>ym+.02)&((ax_>.05)|(y>ye+.035)); dh=cKDTree(X[hair]).query(X,workers=-1,distance_upper_bound=.03)[0]
    def el(cx_,cy_,rx,ry): return np.sqrt(((ax_-cx_)/rx)**2+((y-cy_)/ry)**2)
    feat=np.minimum.reduce([el(.032,ye+.008,.032,.026),el(0,ym,.040,.015),el(0,(ye+ym)/2+.004,.022,.030),el(.078,ye-.02,.016,.04)]); ws=ss((feat-1)/.35)*ss((dh-.006)/.010)*hs*sk; band=hs*ss((.006-np.abs(y-yl))/.003)*ss((ax_-.021)/.004)*ss((.086-ax_)/.004); ok=hs&sk&(np.abs(y-yl)>.0045)&(feat>1.0)&(dh>.006); FF=Field(X[ok],C[ok]); m=(ws>0)|(band>0); w=np.maximum(ws,band)[m][:,None]; C[m]=C[m]*(1-w)+FF(X[m],.0065,k=96)*w
    nz_=(head>.5)&(X[:,2]>0)&(ax_>.007)&(ax_<.024)&(y>(ye+ym)/2-.006)&(y<ye-.004); wn=ss(((el(.0155,(ye*.62+ym*.38),.0095,.024)<1)|(el(.0145,ye-.004,.006,.010)<1)).astype(float)); mm=nz_&(wn>0); C[mm]=Field(X[nz_],C[nz_])(X[mm],.0045,k=96)
    ff=(head>.5)&(X[:,2]>-.03)&(ax_<.068)&(dh>.004); NM[ff]=flat
    # --- запись
    col=s.col.copy(); nr=s.nrm.copy(); col[s.iy,s.ix]=C.clip(0,255).round(); nr[s.iy,s.ix]=NM.clip(0,255).round()
    un=s.tri<0; near=ndimage.binary_dilation(~un,iterations=12)&un; _,(a,b)=ndimage.distance_transform_edt(un,return_indices=True); col[near]=col[a[near],b[near]]; nr[near]=nr[a[near],b[near]]
    out=f'/home/claude/fix/out_{k}'; os.makedirs(out,exist_ok=True); Image.fromarray(col).save(out+'/texture_pbr_20250901.png'); Image.fromarray(nr).save(out+'/texture_pbr_20250901_normal.png')
    os.system(f'python3 /home/claude/mx/mk.py {char} {out} /home/claude/thumbs/n{k}.glb'); print(k,'done')
if __name__=='__main__': run(sys.argv[1])

from base import *
def hemf(s,P):
    h_=np.full(len(P),9.)
    for sd in('Left','Right'):
        h,kn=s.J[sd+'UpLeg'],s.J[sd+'Leg']; ax=kn-h; L=np.linalg.norm(ax); ax=ax/L; m=s.w(sd+'UpLeg',sd+'Leg')&(P[:,0]*h[0]>0); h_[m]=((P[m]-h)@ax/L-0.556)*L
    return h_
def segment(s):
    s.flat(); s.adj(); C=s.facecol(); lum=C.mean(1); y=s.fc[:,1]; sat=C[:,0]-C[:,2]
    fw=lambda *q: s.w(*q)[s.F].mean(1)>0.4
    hand=fw('LeftHand','RightHand'); head=fw('Head'); feet=y<0.30; or_=(C[:,0]>C[:,1]+60)&(C[:,0]>120)&(sat>75)&(C[:,1]<130)&(C[:,0]-C[:,1]>1.2*(C[:,1]-C[:,2]))
    lam=300.; A=s.area*lam
    # обувь / кожа
    white=(lum>170)&(sat<35); skin=(sat>55); k=np.zeros(len(s.F))
    upf=s.fn[:,1]>0.55; ua=np.where(white|(upf&(y<0.2)&(lum>120)),A,0); ub=np.where(skin&(y>0.06),A,0); ub[y>0.24]=50; ua[y<0.055]=50; ub[y<0.055]=0
    ub[upf&(y<0.2)]=0; shoe=feet&~s.cut(ua,ub,feet)
    # ткань / кожа
    neck=s.J['Neck'][1]; body=(~hand)&(y>0.3)&~head
    dark=(lum<75)|or_; ua=np.where(dark,A,0); ub=np.where((lum>95)&~or_,A,0)
    up=y>neck+0.09; ub[up]=50; ua[up]=0
    tl=s.J['LeftLeg'][1]; ub[(y<tl+0.03)]=50; ua[y<tl+0.03]=0
    if s.k=='m':                                           # изнанка края шорт (смотрит вниз) — тоже ткань
        for sd in('Left','Right'):
            h,kn=s.J[sd+'UpLeg'],s.J[sd+'Leg']; ax=kn-h; L=np.linalg.norm(ax); ax=ax/L; t=(s.fc-h)@ax/L; m=(s.fc[:,0]*h[0]>0)&(t>0.4)&(t<0.70)&(s.fn@ax>0.45); ub[m]=0; ua[m]=3*A[m]
    cloth=body&~s.cut(ua,ub,body)
    for sd in('Left','Right'):                             # ниже края рукава — только кожа
        a_,b_=s.J[sd+'Arm'],s.J[sd+'ForeArm']; ax=b_-a_; L=np.linalg.norm(ax); ax=ax/L; t=(s.fc-a_)@ax; m=(s.w(sd+'Arm',sd+'ForeArm').astype(float)[s.F].mean(1)>.5); e=(cloth[s.ea]!=cloth[s.eb])&m[s.ea]&m[s.eb]&(t[s.ea]>.05); T5=np.percentile(t[s.ea[e]],30); print(' sleeve',sd,'%.3f of %.3f'%(T5,L),np.percentile(t[s.ea[e]],[10,90]).round(3)); q=m&(t>T5+.012); ua[q]=0; ub[q]=50
    cloth=body&~s.cut(ua,ub,body)
    if s.k=='m':
        for sd in('Left','Right'):                         # случайный «язычок» ниже края — кожа
            h,kn=s.J[sd+'UpLeg'],s.J[sd+'Leg']; ax=kn-h; L=np.linalg.norm(ax); ax=ax/L; t=(s.fc-h)@ax/L; m=(s.fc[:,0]*h[0]>0)&(s.fc[:,1]>0.3)&(t>.3)&~hand; e=(cloth[s.ea]!=cloth[s.eb])&m[s.ea]&m[s.eb]; tb=t[s.ea[e]]; print(' hem t',sd,np.percentile(tb,[5,25,50,75,95]).round(3)); T5=np.percentile(tb,50); pass
    if s.k=='f':                                           # шорты в обтяжку: ровная плоскость поперёк бедра
        s.hem=hemf(s,s.P)
        hf=s.hem[s.F].mean(1); hx=s.hem[s.F].max(1)<5; cloth[hx&(hf>0)&(y>0.3)]=False; cloth[hx&(hf<=0)&(hf>-0.4)]=True; hip=(y>.80)&(y<1.2)&~fw('LeftArm','RightArm','LeftForeArm','RightForeArm')&~hand; cloth[hip]=True
    return shoe,cloth
if __name__=='__main__':
    for k in 'mf':
        s=T(k); shoe,cloth=segment(s); np.savez(f'seg_{k}.npz',shoe=shoe,cloth=cloth)
        a=s.at(s.soft(shoe))>.5; b=s.at(s.soft(cloth))>.5; print(k,shoe.sum(),cloth.sum())
        o=np.full((s.S,s.S,3),(200,140,100),np.uint8); o[s.iy[a],s.ix[a]]=(235,235,235); o[s.iy[b],s.ix[b]]=(60,90,200); d=f'/home/claude/fix/lab_{k}'; os.makedirs(d,exist_ok=True)
        Image.fromarray(o).save(d+'/texture_pbr_20250901.png'); Image.new('RGB',(64,64),(128,128,255)).save(d+'/texture_pbr_20250901_normal.png')
        os.system(f'python3 /home/claude/mx/mk.py {s.char} {d} /home/claude/thumbs/l{k}.glb')

"""Логотип и подпись под воротником сзади: back_logo.py m|f <персонаж.glb> <папка текстур> <куда>. Повторный запуск — от текстур БЕЗ нашивки (папка out_*)."""
from base import *
k,char,tex,out=sys.argv[1:5]; TOP,WID=dict(m=(1.516,.078),f=(1.462,.068))[k]       # верх рисунка (м), ширина (м)
s=T(k); s.raster(); m=M(char) if False else None
os.system(f'python3 /home/claude/mx/mk.py {char} {tex} /tmp/b_{k}.glb'); m=M(f'/tmp/b_{k}.glb'); P,N=m.skin(m.rig.world({},0),np.ones(len(m.V),bool),True); s.P,s.N=P,N
iy,ix=np.where(s.tri>=0); t=s.tri[iy,ix]; b=s.bc[iy,ix]; near=(P[s.F[t,0],1]>TOP-.16)&(P[s.F[t,0],1]<TOP+.05)&(np.abs(P[s.F[t,0],0])<.12)&(P[s.F[t,0],2]<0); iy,ix,t,b=iy[near],ix[near],t[near],b[near]
X=np.einsum('nk,nkj->nj',b,P[s.F[t]]); XN=np.einsum('nk,nkj->nj',b,N[s.F[t]])
# знак + подпись, чуть ближе друг к другу
im=Image.open('lock.png'); im=im.crop(im.getbbox()); a=np.asarray(im).astype(float); row=a[...,3].max(1)>0; g=np.where(~row)[0]; mk_,tx=a[:g[0]],a[g[-1]+1:]; Wd=a.shape[1]                      # значок и подпись отдельно
TXT,GREY,MARK=.70,(122,127,134),.84                          # размер подписи, её цвет, размер значка
mk_=np.asarray(Image.fromarray(mk_.astype(np.uint8)).resize((round(Wd*MARK),round(len(mk_)*MARK)),Image.LANCZOS)).astype(float); q_=(Wd-mk_.shape[1])//2; mk_=np.pad(mk_,((0,0),(q_,Wd-mk_.shape[1]-q_),(0,0)))
tx=np.asarray(Image.fromarray(tx.astype(np.uint8)).resize((round(Wd*TXT),round(len(tx)*TXT)),Image.LANCZOS)).astype(float); tx[...,:3]=GREY; pad=(Wd-tx.shape[1])//2; tx=np.pad(tx,((0,0),(pad,Wd-tx.shape[1]-pad),(0,0))); a=np.concatenate([mk_,np.zeros((68,Wd,4)),tx]); H,Wd=a.shape[:2]; print('art',Wd,H)
c=(np.abs(X[:,0])<.012)&(XN[:,2]<-.1); ys=np.linspace(TOP+.01,TOP-.12,53); zs=ndimage.gaussian_filter1d(np.array([np.median(X[c&(np.abs(X[:,1]-y)<.003),2]) for y in ys]),2); arc=np.r_[0,np.cumsum(np.hypot(np.diff(ys),np.diff(zs)))]      # высота по поверхности спины
v=np.interp(-X[:,1],-ys,arc)-np.interp(-TOP,-ys,arc); px=Wd/WID; u=(-X[:,0])*px+Wd/2; vv=v*px; ok=(u>=-2)&(u<=Wd+1)&(vv>=-2)&(vv<=H+1)&(XN[:,2]<-.05); print('height mm',H/px*1000,'texels',ok.sum())
sg=px*.00025; al=ndimage.gaussian_filter(np.pad(a[...,3],4)/255,sg); pre=[ndimage.gaussian_filter(np.pad(a[...,i]*a[...,3]/255,4),sg) for i in range(3)]; q=[vv[ok]+4,u[ok]+4]; A=ndimage.map_coordinates(al,q,order=1)[:,None]; RGB=np.stack([ndimage.map_coordinates(p,q,order=1) for p in pre],1)
col=np.asarray(Image.open(tex+'/texture_pbr_20250901.png').convert('RGB')).copy(); c0=col[iy[ok],ix[ok]].astype(float); 
RGB=RGB*np.array([1,1.0,1.0]); col[iy[ok],ix[ok]]=(c0*(1-A)+RGB).clip(0,255).round(); os.makedirs(out,exist_ok=True); Image.fromarray(col).save(out+'/texture_pbr_20250901.png')
import shutil; shutil.copy(tex+'/texture_pbr_20250901_normal.png',out)

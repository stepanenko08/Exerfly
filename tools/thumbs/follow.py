"""Карточка с «живой» камерой: пока человек на полу, кадр плавно приближается, к прыжку отъезжает (бёрпи — высокий прыжок и низкая планка).
Кадры — out_loop/ (loopfast.py, лучше 1280x1120). python3 follow.py burpee 24 [наибольшее приближение 1.5]  → webp/<id>-<m|f>.anim.webp и .poster.webp"""
import glob,os,sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d,minimum_filter1d
id_,fps=sys.argv[1],int(sys.argv[2]); ZMAX=float(sys.argv[3]) if len(sys.argv)>3 else 1.5; W,H,PAD=480,360,.035
os.makedirs('webp',exist_ok=True)
for who in 'mf':
    ims=[Image.open(f).convert('RGBA') for f in sorted(glob.glob(f'out_loop/{id_}-{who}-*.png'))]; B=[]
    for im in ims: ys,xs=np.where(np.array(im)[:,:,3]>200); B.append((xs.min(),ys.min(),xs.max()+1,ys.max()+1))
    B=np.array(B,float); x0,y0,x1,y1=B[:,0].min(),B[:,1].min(),B[:,2].max(),B[:,3].max(); s0=min(W*(1-2*PAD)/(x1-x0),H*(1-2*PAD)/(y1-y0)); cx=(x0+x1)/2
    fit=np.clip(H*(1-2*PAD)/(y1-B[:,1])/s0,1,ZMAX)                          # во сколько раз можно приблизить, чтобы голова и руки остались в кадре
    z=gaussian_filter1d(minimum_filter1d(fit,int(.50*fps),mode='wrap'),.20*fps,mode='wrap'); z=np.minimum(z,fit); out=[]
    for im,k in zip(ims,z):
        s=s0*k; w,h=W/s,H/s; b=y1+H*PAD/s; out.append(im.convert('RGBa').transform((W*2,H*2),Image.EXTENT,(cx-w/2,b-h,cx+w/2,b),Image.BICUBIC).resize((W,H),Image.LANCZOS).convert('RGBA'))
    out[0].save(f'webp/{id_}-{who}.poster.webp','WEBP',quality=86,method=6)
    out[0].save(f'webp/{id_}-{who}.anim.webp','WEBP',save_all=True,append_images=out[1:],duration=round(1000/fps),loop=0,quality=74,method=4)
    print(who,len(out),'приближение %.2f–%.2f'%(z.min(),z.max()),'наибольший шаг за кадр %.3f'%np.abs(np.diff(np.r_[z,z[:1]])).max(),os.path.getsize(f'webp/{id_}-{who}.anim.webp'))

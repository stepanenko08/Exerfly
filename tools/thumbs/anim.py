# петля кадров -> анимированный webp + статичный кадр с той же обрезкой (по объединённому силуэту)
import sys,glob,os
from PIL import Image
import numpy as np
id_,fps=sys.argv[1],int(sys.argv[2]); W,H,PAD=480,360,0.07
os.makedirs('webp',exist_ok=True)
for who in 'mf':
    fs=sorted(glob.glob(f'out_loop/{id_}-{who}-*.png')); ims=[Image.open(f).convert('RGBA') for f in fs]
    x0=y0=10**9; x1=y1=0
    for im in ims:
        ys,xs=np.where(np.array(im)[:,:,3]>200)
        x0,y0,x1,y1=min(x0,xs.min()),min(y0,ys.min()),max(x1,xs.max()+1),max(y1,ys.max()+1)
    s=min(W*(1-2*PAD)/(x1-x0),H*(1-2*PAD)/(y1-y0)); cx,cy=(x0+x1)/2,(y0+y1)/2; cw,ch=W/s,H/s
    box=(int(cx-cw/2),int(cy-ch/2),int(cx+cw/2),int(cy+ch/2))
    out=[im.crop(box).resize((W,H),Image.LANCZOS) for im in ims]
    out[0].save(f'webp/{id_}-{who}.webp','WEBP',quality=82,method=6)
    out[0].save(f'webp/{id_}-{who}.anim.webp','WEBP',save_all=True,append_images=out[1:],duration=round(1000/fps),loop=0,quality=72,method=6,minimize_size=True)
    print(who,len(out),os.path.getsize(f'webp/{id_}-{who}.webp'),os.path.getsize(f'webp/{id_}-{who}.anim.webp'))

# обрезка по силуэту (без тени) и вписывание в 480x360 с полями, webp
import sys,glob,os
from PIL import Image
import numpy as np
os.makedirs('webp',exist_ok=True)
W,H,PAD=480,360,0.07
for f in sorted(glob.glob('out/*.png')):
    im=Image.open(f).convert('RGBA'); a=np.array(im)[:,:,3]
    ys,xs=np.where(a>200)          # тень полупрозрачная — по ней не режем
    box=[xs.min(),ys.min(),xs.max()+1,ys.max()+1]
    bw,bh=box[2]-box[0],box[3]-box[1]
    s=min(W*(1-2*PAD)/bw,H*(1-2*PAD)/bh)
    cx,cy=(box[0]+box[2])/2,(box[1]+box[3])/2
    # кадр вокруг центра силуэта в исходном масштабе
    cw,ch=W/s,H/s
    crop=im.crop((int(cx-cw/2),int(cy-ch/2),int(cx+cw/2),int(cy+ch/2))).resize((W,H),Image.LANCZOS)
    name=os.path.basename(f)[:-4]
    crop.save(f'webp/{name}.webp','WEBP',quality=82,method=6)
    print(name, os.path.getsize(f'webp/{name}.webp'))

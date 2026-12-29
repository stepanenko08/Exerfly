"""Фото для карточек каталога: img/ex/<id>-m.webp и <id>-f.webp (480x360, прозрачный фон).
Рядом: m.glb, f.glb (= models/exercises*.glb), model-viewer.min.js, photos.html; в этой папке запустить `python3 -m http.server 8790`.
python3 photos.py <путь к js/data.js> [id ...]  → webp/. Ракурс — model.orbit из data.js, момент и поправки — MOMENT."""
import asyncio,base64,io,json,os,subprocess,sys
import numpy as np
from PIL import Image
from playwright.async_api import async_playwright
# доля петли, самый понятный момент движения; при необходимости свой угол камеры
MOMENT={'squat':.47,'back-squat':.55,'deadlift':.42,'romanian-deadlift':.50,'lunge':.23,'bulgarian-split-squat':.45,'hip-thrust':.43,'leg-press':.50,'calf-raise':.57,'overhead-squat':.48,'pistol-squat':.51,'kettlebell-deadlift':.05,
 'pullup':.35,'lat-pulldown':.42,'barbell-row':.40,'dumbbell-row':.41,'back-extension':.42,'pushup':.20,'bench-press':.45,'incline-dumbbell-press':.25,'dumbbell-fly':.42,'dips':.52,'overhead-press':.33,'lateral-raise':.41,'face-pull':.43,
 'barbell-curl':.30,'hammer-curl':(.17,'62deg'),'skull-crusher':.42,'triceps-pushdown':.30,'dumbbell-curl':(.17,'55deg'),'plank':.5,'crunch':.40,'hanging-leg-raise':.41,'bicycle-crunch':0.,'clean-and-jerk':.52,'treadmill-run':.34,'burpee':.80,'stationary-bike':.03}
W,H,PAD=480,360,.06
CUT={'lat-pulldown':.27,'triceps-pushdown':.17,'face-pull':.17}      # высокая стойка уходит за верхний край кадра — человек крупнее
def fit(im,name,cut=0):
    a=np.array(im)[:,:,3]; ys,xs=np.where(a>200); h,w=a.shape                      # тень полупрозрачная — по ней не режем
    if xs.min()<3 or ys.min()<3 or xs.max()>w-4 or ys.max()>h-4: print('  ! обрезано краем кадра:',name)
    if cut:
        y0=ys.min()+cut*np.ptp(ys); bw,bh=np.ptp(xs)+1,ys.max()+1-y0; s=min(W*(1-2*PAD)/bw,H*(1-PAD)/bh); cx,cw,ch=(xs.min()+xs.max()+1)/2,W/s,H/s; box=[int(round(v)) for v in (cx-cw/2,y0,cx+cw/2,y0+ch)]
        im.crop(box).convert('RGBa').resize((W,H),Image.LANCZOS).convert('RGBA').save(f'webp/{name}.webp','WEBP',quality=86,method=6); return 1/s
    bw,bh=np.ptp(xs)+1,np.ptp(ys)+1; s=min(W*(1-2*PAD)/bw,H*(1-2*PAD)/bh); cx,cy=(xs.min()+xs.max()+1)/2,(ys.min()+ys.max()+1)/2; cw,ch=W/s,H/s
    box=[int(round(v)) for v in (cx-cw/2,cy-ch/2,cx+cw/2,cy+ch/2)]
    im.crop(box).convert('RGBa').resize((W,H),Image.LANCZOS).convert('RGBA').save(f'webp/{name}.webp','WEBP',quality=86,method=6); return 1/s
async def main():
    os.makedirs('webp',exist_ok=True); D=json.loads(subprocess.check_output(['node','-e',f"global.window=global;require({json.dumps(os.path.abspath(sys.argv[1]))});console.log(JSON.stringify(EXERFLY.EXERCISES))"])); ids=sys.argv[2:] or list(MOMENT)
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']); pg=await b.new_page(viewport={'width':1280,'height':1120}); await pg.goto('http://localhost:8790/photos.html'); await pg.wait_for_function('!!window.shot&&!!customElements.get("model-viewer")')
        for who in 'mf':
            print(who,await pg.evaluate('s=>load(s)',who+'.glb'))
            for e in D:
                if e['id'] not in ids: continue
                q=MOMENT[e['id']]; f,az=q if isinstance(q,tuple) else (q,None); o=e['model']['orbit'].split(); r=float(o[2][:-1])*1.15
                u=await pg.evaluate('a=>shot(...a)',[e['model']['variants'][0]['anim'],f,f"{az or o[0]} {o[1]} {r:.2f}m",e['model']['target'],'30deg'])
                k=fit(Image.open(io.BytesIO(base64.b64decode(u.split(',')[1]))).convert('RGBA'),f"{e['id']}-{who}",CUT.get(e['id'],0)); print(' ',e['id'],'уменьшение %.2f'%k,flush=True)
        await b.close()
asyncio.run(main())

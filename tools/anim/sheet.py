# sheet.py job.json : [{out, src:[m,f], anim, fr:[..], cams:[[orbit,target,fov]..]}]  строки = модель x камера, столбцы = фазы
import asyncio,base64,json,sys,io,time
from PIL import Image,ImageDraw
from playwright.async_api import async_playwright
jobs=json.load(open(sys.argv[1])); W,H=(int(x) for x in (sys.argv[2] if len(sys.argv)>2 else '360x340').split('x'))
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        pg=await b.new_page(viewport={'width':W,'height':H}); await pg.goto('http://localhost:8790/sheet.html'); await pg.add_style_tag(content=f'model-viewer{{width:{W}px!important;height:{H}px!important}}')
        await pg.wait_for_function('!!window.shot'); ims={}
        for s in sorted({s for j in jobs for s in j['src']},reverse=True):
            await pg.evaluate('s=>load(s)',s)
            for k,j in enumerate(jobs):
                if s not in j['src']: continue
                d=await pg.evaluate('a=>anim(a)',j['anim'])
                for c,cam in enumerate(j['cams']):
                    for i,f in enumerate(j['fr']):
                        u=await pg.evaluate('a=>shot(...a)',[f,*cam]); im=Image.open(io.BytesIO(base64.b64decode(u.split(',')[1]))).convert('RGBA'); bg=Image.new('RGBA',im.size,(196,202,210,255)); bg.alpha_composite(im); im=bg.convert('RGB'); ImageDraw.Draw(im).text((4,3),f"{s[0]} {j['anim']} {f:.2f} ({d:.1f}s)",fill=(180,0,0)); ims[k,s,c,i]=im
        for k,j in enumerate(jobs):
            n=len(j['cams']); S=Image.new('RGB',(W*len(j['fr']),H*n*len(j['src'])))
            for a,s in enumerate(j['src']):
                for c in range(n):
                    for i in range(len(j['fr'])): S.paste(ims[k,s,c,i],(i*W,(a*n+c)*H))
            S.save(j['out'],quality=88)
        await b.close()
asyncio.run(main())

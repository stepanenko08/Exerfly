# петля анимации кадрами: out_loop/<id>-<who>-NNN.png, старт с доли start (= статичный кадр)
import asyncio,sys,json
from playwright.async_api import async_playwright
id_,anim,orbit,target,fov,start,fps=sys.argv[1:8]; start=float(start); fps=int(fps)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        pg=await b.new_page(viewport={'width':640,'height':560})
        await pg.goto('http://localhost:8790/r.html'); await pg.wait_for_timeout(1500)
        for who in ('m','f'):
            dur=await pg.evaluate("a=>shot(...a)",[f'{who}.glb',anim,start,orbit,target,fov])
            n=round(dur*fps)
            for k in range(n):
                fr=(start+k/n)%1
                await pg.evaluate("f=>{const mv=document.getElementById('mv');mv.currentTime=mv.duration*f;}",fr)
                await pg.wait_for_timeout(260)
                await pg.screenshot(path=f'out_loop/{id_}-{who}-{k:03d}.png',omit_background=True)
            print(who,round(dur,2),n,flush=True)
        await b.close()
asyncio.run(main())

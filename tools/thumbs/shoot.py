import asyncio,re,json,sys
from playwright.async_api import async_playwright
data=open('../../js/data.js').read()
br=dict(re.findall(r"^  (\w+): '([^']*)'",data.split('EXERFLY.BREATH')[1],re.M))
EX=json.loads(sys.argv[1])  # [[id, anim, orbit, target, fov, frac|null]]
def frac(anim):
    ph=[(s[0],float(s[1:] or 0)) for s in br[anim].split()]
    for i,(k,a) in enumerate(ph):
        if k=='e' and a>0: return a+0.01
    return 0.5
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        pg=await b.new_page(viewport={'width':640,'height':560},device_scale_factor=1)
        await pg.goto('http://localhost:8790/r.html'); await pg.wait_for_timeout(1500)
        for who in ('m','f'):
            for id_,anim,orbit,target,fov,fr in EX:
                f=fr if fr is not None else frac(anim)
                print('..',who,id_,flush=True)
                await pg.evaluate("a=>shot(...a)",[f'{who}.glb',anim,f,orbit,target,fov])
                print('  shot ok',flush=True)
                await pg.screenshot(path=f'out/{id_}-{who}.png',omit_background=True,animations='allow',timeout=60000)
                print(who,id_,round(f,3),flush=True)
        await b.close()
asyncio.run(main())

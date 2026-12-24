# быстрая съёмка петель: кадры берутся прямо из canvas model-viewer (в разы быстрее скриншотов)
# из этой папки при запущенном http.server 8790:  python3 loopfast.py 24 calf-raise:0.6 pullup ...   (id[:доля старта])
import asyncio,base64,json,os,subprocess,sys,time
from playwright.async_api import async_playwright
js="global.window=global;require(process.argv[1]);process.stdout.write(JSON.stringify(EXERFLY))"
D=json.loads(subprocess.check_output(['node','-e',js,os.path.abspath('../../js/data.js')]))
fps=int(sys.argv[1]); os.makedirs('out_loop',exist_ok=True)
def start_of(anim):
    for s in D['BREATH'][anim].split():
        if s[0]=='e' and float(s[1:] or 0)>0: return float(s[1:])+0.01
    return 0.5
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        pg=await b.new_page(viewport={'width':640,'height':560})
        await pg.goto('http://localhost:8790/r.html'); await pg.wait_for_function('!!window.shot')
        for who in os.environ.get('WHO','mf'):
            for arg in sys.argv[2:]:
                id_,_,fr=arg.partition(':'); ex=next(e for e in D['EXERCISES'] if e['id']==id_); m=ex['model']; anim=m['variants'][0]['anim']
                az,el,r=m['orbit'].split(); orbit=f"{az} {el} {float(r[:-1])+1.0}m"; start=float(fr) if fr else start_of(anim); t=time.time()
                await pg.evaluate("a=>shot(...a)",[f'{who}.glb',anim,start,orbit,m['target'],'30deg']); await pg.wait_for_timeout(800)
                dur=await pg.evaluate("a=>shot(...a)",[f'{who}.glb',anim,start,orbit,m['target'],'30deg'])
                n=round(dur*fps)
                for k in range(n):
                    url=await pg.evaluate("""async f=>{const mv=document.getElementById('mv');mv.currentTime=mv.duration*f;
                        for(let i=0;i<3;i++)await new Promise(requestAnimationFrame);return mv.toDataURL('image/png')}""",(start+k/n)%1)
                    open(f'out_loop/{id_}-{who}-{k:03d}.png','wb').write(base64.b64decode(url.split(',')[1]))
                print(who,id_,n,'frames',round(time.time()-t),'s',flush=True)
        await b.close()
asyncio.run(main())

# Картинка для пульта велотренажёра (экран + кнопки) → bike_ui.jpg. Запускать только при смене дизайна; обороты должны совпадать с BK_RPM в bike_ex.py.
import json,os,math
from PIL import Image,ImageDraw,ImageFont
S=2; W,H=1024,1024; im=Image.new('RGB',(W*S,H*S),(5,6,8)); d=ImageDraw.Draw(im)
F='/usr/share/fonts/opentype/inter/'; f=lambda n,s:ImageFont.truetype(F+n+'.otf',int(s*S))
OR,WH,GR,DK,MD=(255,92,38),(240,243,247),(135,144,156),(24,27,32),(44,49,57)
q=lambda *a:[v*S for v in a]
def rr(x0,y0,x1,y1,r,fill=None,outline=None,w=1): d.rounded_rectangle(q(x0,y0,x1,y1),r*S,fill=fill,outline=outline,width=int(w*S))
def tx(x,y,s,font,fill=WH,a='mm'): d.text((x*S,y*S),s,font=font,fill=fill,anchor=a)
def mark(cx,cy,w,fill=OR):
    for m in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'logo_mark.json'))):
        p=[((cx+a*w)*S,(cy-b*w)*S) for a,b in m['p']]
        for t in m['t']: d.polygon([p[i] for i in t],fill=fill)
def arc(cx,cy,r,a0,a1,w,fill):
    d.arc(q(cx-r,cy-r,cx+r,cy+r),a0,a1,fill=fill,width=int(w*S))
    for a in (a0,a1): x,y=cx+(r-w/2)*math.cos(math.radians(a)),cy+(r-w/2)*math.sin(math.radians(a)); d.ellipse(q(x-w/2,y-w/2,x+w/2,y+w/2),fill=fill)
# ---- экран 1024 x 600 ----
rr(0,0,1023,599,26,fill=(9,11,14))
mark(62,46,52); tx(966,46,'18:24',f('Inter-Medium',28),GR,'rm')
for i,c in enumerate((WH,MD,MD)): d.ellipse(q(486+i*26-5,41,486+i*26+5,51),fill=c)
cx,cy=252,282; arc(cx,cy,178,135,405,20,MD); arc(cx,cy,178,135,135+270*80/120,20,OR)       # обороты: 80 из 120 в минуту
tx(cx,cy-8,'80',f('InterDisplay-Bold',140)); tx(cx,cy+80,'RPM',f('Inter-Medium',34),GR)
def clock(x,y): d.ellipse(q(x-15,y-15,x+15,y+15),outline=OR,width=4*S//1); d.line(q(x,y-8,x,y,x+6,y+4),fill=OR,width=3*S)
def heart(x,y):
    d.ellipse(q(x-15,y-13,x+1,y+3),fill=OR); d.ellipse(q(x-1,y-13,x+15,y+3),fill=OR); d.polygon(q(x-14,y-1,x+14,y-1,x,y+15),fill=OR)
def gauge(x,y):
    arc(x,y+4,15,180,360,4,OR); d.line(q(x,y+4,x+9,y-6),fill=OR,width=3*S); d.ellipse(q(x-3,y+1,x+3,y+7),fill=OR)
def flame(x,y):                                                              # гладкий контур пламени
    c=[(1,-18),(4,-10),(10,-4),(12,5),(8,13),(0,16),(-8,13),(-12,5),(-10,-2),(-6,-5),(-4,-1),(-2,-9)]; n=len(c); p=[]
    for i in range(n):
        a,b,e,g=(c[(i+k)%n] for k in (-1,0,1,2))
        for t in (j/8 for j in range(8)): p.append(tuple(S*(o+.5*((2*b[k])+(e[k]-a[k])*t+(2*a[k]-5*b[k]+4*e[k]-g[k])*t*t+(3*b[k]-a[k]-3*e[k]+g[k])*t**3)) for k,o in ((0,x),(1,y))))
    d.polygon(p,fill=OR)
for (x,y),ic,v,u in zip(((484,104),(738,104),(484,262),(738,262)),(clock,gauge,heart,flame),('18:40','25.6','132','214'),('','km/h','bpm','kcal')):
    rr(x,y,x+236,y+140,18,fill=DK); ic(x+36,y+38); tx(x+24,y+94,v,f('InterDisplay-SemiBold',62),WH,'lm')
    if u: tx(x+214,y+38,u,f('Inter-Medium',26),GR,'rm')
hs=[3,3,4,5,5,6,7,7,6,6,8,8,7,6,6,7,8,8,6,5,4,4,3,3]; x0,x1=60,964; bw=(x1-x0)/len(hs)                         # уровень нагрузки по ходу тренировки: пройдено — оранжевым
for i,h in enumerate(hs): rr(x0+i*bw+4,562-h*8.5,x0+(i+1)*bw-4,562,5,fill=OR if i<15 else MD)
d.line(q(x0+15*bw,470,x0+15*bw,566),fill=WH,width=3*S)
# ---- кнопки: 1024 x 300, начало y = 640 ----
Y=640; rr(0,Y,1023,Y+299,30,fill=(12,13,16)); rr(10,Y+10,1013,Y+289,24,outline=(38,42,49),w=2)
def key(x,y,s,r=52,on=False,fs=54): d.ellipse(q(x-r,y-r,x+r,y+r),fill=(22,24,29),outline=OR if on else (74,81,92),width=3*S); tx(x,y-4,s,f('Inter-SemiBold',fs),OR if on else WH)
key(150,Y+150,'–'); key(874,Y+150,'+')
rr(300,Y+70,724,Y+230,22,fill=DK); tx(512,Y+118,'LEVEL',f('Inter-Medium',30),GR)
for i in range(10): rr(338+i*36,Y+160,338+i*36+26,Y+200,6,fill=OR if i<6 else MD)
im.resize((W,H),Image.LANCZOS).save(os.path.join(os.path.dirname(os.path.abspath(__file__)),'bike_ui.jpg'),quality=90,subsampling=0)

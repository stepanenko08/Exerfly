# Картинка для пульта беговой дорожки (экран + панель кнопок) → console_ui.jpg. Запускать только при смене дизайна; скорость должна совпадать с RUN_KMH в run_ex.py.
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
cx,cy=252,282; arc(cx,cy,178,135,405,20,MD); arc(cx,cy,178,135,135+270*.50,20,OR)       # скорость: 10 из 20 км/ч
tx(cx,cy-8,'10.0',f('InterDisplay-Bold',124)); tx(cx,cy+76,'km/h',f('Inter-Medium',34),GR)
def clock(x,y): d.ellipse(q(x-15,y-15,x+15,y+15),outline=OR,width=4*S//1); d.line(q(x,y-8,x,y,x+6,y+4),fill=OR,width=3*S)
def heart(x,y):
    d.ellipse(q(x-15,y-13,x+1,y+3),fill=OR); d.ellipse(q(x-1,y-13,x+15,y+3),fill=OR); d.polygon(q(x-14,y-1,x+14,y-1,x,y+15),fill=OR)
def pin(x,y): d.ellipse(q(x-11,y-15,x+11,y+7),fill=OR); d.polygon(q(x-10,y+1,x+10,y+1,x,y+16),fill=OR); d.ellipse(q(x-4,y-8,x+4,y),fill=DK)
def flame(x,y):                                                              # гладкий контур пламени
    c=[(1,-18),(4,-10),(10,-4),(12,5),(8,13),(0,16),(-8,13),(-12,5),(-10,-2),(-6,-5),(-4,-1),(-2,-9)]; n=len(c); p=[]
    for i in range(n):
        a,b,e,g=(c[(i+k)%n] for k in (-1,0,1,2))
        for t in (j/8 for j in range(8)): p.append(tuple(S*(o+.5*((2*b[k])+(e[k]-a[k])*t+(2*a[k]-5*b[k]+4*e[k]-g[k])*t*t+(3*b[k]-a[k]-3*e[k]+g[k])*t**3)) for k,o in ((0,x),(1,y))))
    d.polygon(p,fill=OR)
for (x,y),ic,v,u in zip(((484,104),(738,104),(484,262),(738,262)),(clock,pin,heart,flame),('24:36','4.10','148','318'),('','km','bpm','kcal')):      # 10 км/ч x 24:36 = 4,10 км
    rr(x,y,x+236,y+140,18,fill=DK); ic(x+36,y+38); tx(x+24,y+94,v,f('InterDisplay-SemiBold',62),WH,'lm')
    if u: tx(x+214,y+38,u,f('Inter-Medium',26),GR,'rm')
hs=[2,2,3,4,4,6,5,7,7,5,8,8,6,5,7,7,9,8,6,6,4,3,2,2]; x0,x1=60,964; bw=(x1-x0)/len(hs)                         # план тренировки: пройдено — оранжевым
for i,h in enumerate(hs): rr(x0+i*bw+4,562-h*8.5,x0+(i+1)*bw-4,562,5,fill=OR if i<14 else MD)
d.line(q(x0+14*bw,470,x0+14*bw,566),fill=WH,width=3*S)
# ---- панель кнопок: 1024 x 366, начало y = 640 ----
Y=640; rr(0,Y,1023,Y+365,30,fill=(12,13,16)); rr(10,Y+10,1013,Y+355,24,outline=(38,42,49),w=2)
def key(x,y,s,r=38,on=False): d.ellipse(q(x-r,y-r,x+r,y+r),fill=(22,24,29),outline=OR if on else (74,81,92),width=3*S); tx(x,y,s,f('Inter-SemiBold',30),OR if on else WH)
for sx,vals,act,u in ((-1,('0','2','4','6'),0,'%'),(1,('6','8','10','12'),2,'km/h')):
    c=512+sx*304
    for i,v in enumerate(vals): key(c-138+i*92,Y+82,v,on=i==act)
    arc(c,Y+236,84,140,400,7,(60,66,76)); arc(c,Y+236,84,140,140+260*(.5 if sx>0 else .04),7,OR)                     # шкала вокруг поворотной ручки
    tx(c-134,Y+236,'–',f('Inter-SemiBold',50)); tx(c+134,Y+236,'+',f('Inter-SemiBold',50)); tx(c,Y+326,u,f('Inter-Medium',26),GR)
tx(512,Y+60,'STOP',f('InterDisplay-Bold',44),(255,70,60)); arc(512,Y+196,92,0,359.9,6,(255,70,60))
im.resize((W,H),Image.LANCZOS).save(os.path.join(os.path.dirname(os.path.abspath(__file__)),'console_ui.jpg'),quality=90,subsampling=0)

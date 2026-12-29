# Разметка дыхания для плеера: по движению модели находит фазы «усилие» (выдох) и «возврат» (вдох).
# Запуск: python3 breath.py models/exercises.glb  → печатает блок EXERFLY.BREATH для js/data.js.
# Новое упражнение — добавить его сигнал в SIG (растёт = фаза усилия) или в STEADY (ровное дыхание).
import sys,json,struct,numpy as np
from scipy.spatial.transform import Rotation as R
def load(p):
    b=open(p,'rb').read(); off=12; js=None; bin_=None
    while off<len(b):
        l,t=struct.unpack('<II',b[off:off+8]); c=b[off+8:off+8+l]
        if t==0x4E4F534A: js=json.loads(c)
        else: bin_=c
        off+=8+l
    return js,bin_
CT={5126:('f',4),5123:('H',2),5125:('I',4),5121:('B',1),5122:('h',2),5120:('b',1)}
NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def acc(js,bn,i):
    a=js['accessors'][i]; bv=js['bufferViews'][a['bufferView']]; f,s=CT[a['componentType']]; n=NC[a['type']]
    o=bv.get('byteOffset',0)+a.get('byteOffset',0); cnt=a['count']; st=bv.get('byteStride',s*n)
    arr=np.ndarray((cnt,n),dtype=np.dtype('<'+f),buffer=bn,offset=o,strides=(st,s)).astype(float)
    if a.get('normalized'): arr/= {5121:255,5123:65535,5120:127,5122:32767}[a['componentType']]
    return arr
js,bn=load(sys.argv[1])
nodes=js['nodes']; N=len(nodes); par=[-1]*N
for i,n in enumerate(nodes):
    for c in n.get('children',[]): par[c]=i
idx={n.get('name'):i for i,n in enumerate(nodes)}
def interp(t,ts,vs,rot):
    if t<=ts[0]: return vs[0]
    if t>=ts[-1]: return vs[-1]
    j=np.searchsorted(ts,t)-1; a=(t-ts[j])/(ts[j+1]-ts[j])
    if rot:
        q0,q1=vs[j],vs[j+1]
        if np.dot(q0,q1)<0: q1=-q1
        q=q0*(1-a)+q1*a; return q/np.linalg.norm(q)
    return vs[j]*(1-a)+vs[j+1]*a
order=[]; seen=set()
def visit(i):
    if i in seen: return
    if par[i]>=0: visit(par[i])
    seen.add(i); order.append(i)
for i in range(N): visit(i)
def world(chan,t,want):
    W={}
    for i in order:
        n=nodes[i]; T=np.array(n.get('translation',[0,0,0]),float); Q=np.array(n.get('rotation',[0,0,0,1]),float); S=np.array(n.get('scale',[1,1,1]),float)
        if i in chan:
            for p,(ts,vs) in chan[i].items():
                v=interp(t,ts,vs,p=='rotation')
                if p=='translation':T=v
                elif p=='rotation':Q=v
                elif p=='scale':S=v
        M=np.eye(4); M[:3,:3]=R.from_quat(Q).as_matrix()*S; M[:3,3]=T
        W[i]=W[par[i]]@M if par[i]>=0 else M
    return {k:W[idx['mixamorig:'+k] if 'mixamorig:'+k in idx else idx[k]][:3,3] for k in want}
JO=['Hips','Spine2','Head','LeftHand','RightHand','LeftFoot','RightFoot']
out={}
for a in js['animations']:
    chan={}
    for c in a['channels']:
        s=a['samplers'][c['sampler']]; ts=acc(js,bn,s['input'])[:,0]; vs=acc(js,bn,s['output'])
        chan.setdefault(c['target']['node'],{})[c['target']['path']]=(ts,vs)
    T=max(v[0][-1] for d in chan.values() for v in d.values())
    fr=[]
    for k in range(int(round(T*60))+1):
        w=world(chan,k/60,JO); fr.append({j:w[j].tolist() for j in JO})
    out[a['name']]={'T':T,'fr':fr}
y=lambda j:lambda f:f[j][1]
def dist(a,b): return lambda f: float(np.linalg.norm(np.subtract(f[a],f[b])))
SIG={ # сигнал растёт = фаза усилия (выдох)
 'pushup':y('Spine2'),'squat':y('Hips'),'squat_arms_forward':y('Hips'),'back_squat':y('Hips'),'overhead_squat':y('Hips'),
 'pistol_squat':y('Hips'),'bulgarian_split_squat':y('Hips'),'lunge':y('Hips'),'lunge_bodyweight':y('Hips'),'deadlift':y('Head'),'romanian_deadlift':y('Head'),
 'kettlebell_deadlift':y('Head'),'bench_press':lambda f:(f['LeftHand'][1]+f['RightHand'][1])/2,
 'incline_dumbbell_press':lambda f:(f['LeftHand'][1]+f['RightHand'][1])/2,'pullup':y('Hips'),
 'lat_pulldown':lambda f:-(f['LeftHand'][1]+f['RightHand'][1])/2,'barbell_row':lambda f:(f['LeftHand'][1]+f['RightHand'][1])/2,
 'dumbbell_row':lambda f:max(f['LeftHand'][1],f['RightHand'][1]),'face_pull':lambda f:-(f['LeftHand'][2]+f['RightHand'][2]),
 'barbell_curl':lambda f:(f['LeftHand'][1]+f['RightHand'][1])/2,'dumbbell_curl':lambda f:max(f['LeftHand'][1],f['RightHand'][1]),
 'hammer_curl':lambda f:max(f['LeftHand'][1],f['RightHand'][1]),'overhead_press':lambda f:(f['LeftHand'][1]+f['RightHand'][1])/2,
 'lateral_raise':lambda f:(f['LeftHand'][1]+f['RightHand'][1])/2,'crunch':y('Head'),'dumbbell_fly':lambda f:(f['LeftHand'][1]+f['RightHand'][1])/2,
 'skull_crusher':lambda f:(f['LeftHand'][1]+f['RightHand'][1])/2,'hip_thrust':y('Hips'),'triceps_pushdown':lambda f:-(f['LeftHand'][1]+f['RightHand'][1])/2,
 'dips':y('Hips'),'hanging_leg_raise':lambda f:(f['LeftFoot'][1]+f['RightFoot'][1])/2,'calf_raise':y('Hips'),
 'leg_press':lambda f:dist('Hips','LeftFoot')(f)+dist('Hips','RightFoot')(f),'back_extension':y('Head'),
 'clean_and_jerk':lambda f:(f['LeftHand'][1]+f['RightHand'][1])/2,
}
STEADY=['treadmill_run','stationary_bike','plank','plank_forearm','bicycle_crunch']
MANUAL={'clean_and_jerk':'e0 i.18 e.236 i.35 e.44 i.55 e.72 i.86','burpee':'i0 e.213 i.315 e.433 i.559 e.676 i.841'}      # толчок: выдох — подрыв, подъём из седа, выталкивание; вдох — в седе и перед подседом; бёрпи: выдох — прыжок назад, жим вверх, выпрыгивание
res={}
for name,d in out.items():
    if name in STEADY: res[name]='s'; continue
    if name in MANUAL: res[name]=[[float(x[1:]),x[0]] for x in MANUAL[name].split()]; continue
    s=np.array([SIG[name](f) for f in d['fr']]); n=len(s)
    rng=s.max()-s.min(); p=(s-s.min())/rng
    v=np.gradient(np.convolve(np.r_[p[-3:],p,p[:3]],np.ones(5)/5,'same')[3:-3])*60   # 1/с, петля
    th=0.15
    lab=np.where(v>th,1,np.where(v<-th,-1,0))
    # паузы — продолжают прошлую фазу (по петле)
    # пауза в крайней точке — уже следующая фаза (вдох перед опусканием и т.п.)
    nxt=next((x for x in lab if x),1)
    cur=nxt; L=[]
    for x in lab[::-1]:
        if x: cur=x
        L.append(cur)
    L=L[::-1]
    # убрать короткие всплески < 0.12 с
    L=np.array(L)
    ch=[(0,L[0])]+[(i,L[i]) for i in range(1,n) if L[i]!=L[i-1]]
    segs=[]
    for k,(i,l) in enumerate(ch):
        j=ch[k+1][0] if k+1<len(ch) else n
        if segs and (j-i)<7: continue
        if segs and segs[-1][1]==l: continue
        segs.append((i,l))
    o=[[round(i/(n-1),3),'e' if l>0 else 'i'] for i,l in segs]
    if o[0][0]!=0: o.insert(0,[0,o[-1][1]])
    # короткие куски (< 0.3 с) — склеиваем с соседними, чтобы надпись не мигала
    mn=0.3/d['T']; ok=False
    while not ok:
        ok=True; b=[x[0] for x in o]+[1]
        for k in range(len(o)):
            if b[k+1]-b[k]<mn and len(o)>1:
                o.pop(k); ok=False; break
        m=[o[0]]
        for x in o[1:]:
            if x[1]!=m[-1][1]: m.append(x)
        o=m
    o[0][0]=0
    res[name]=o
def fmt(v):
    if v=='s': return "'s'"
    return "'"+' '.join(f"{l}{('%g'%p).lstrip('0') or '0'}" for p,l in v)+"'"
print('EXERFLY.BREATH = {\n'+',\n'.join(f"  {k}: {fmt(v)}" for k,v in res.items())+'\n};')

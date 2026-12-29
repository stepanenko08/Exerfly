# Упражнения, собранные из поз (см. proc.py)
import numpy as np

def mid_shoulder_rel(P):
    """Середина плечевых суставов относительно таза для данного наклона корпуса."""
    Q = {k: v for k, v in P.items() if not k.startswith(('hand', 'grip'))}
    Q['hips'] = np.zeros(3); Q.setdefault('footL', (0.12, 0.0)); Q.setdefault('footR', (-0.12, 0.0))
    n = len(WARN); c, _ = solve(Q); W = rig.world(c, 0); del WARN[n:]
    return (W('LeftArm')[:3, 3]+W('RightArm')[:3, 3])/2

FIST_D = np.linalg.norm(np.mean([RP['LeftHand'+g] for g in GRIP], 0)-RP['LeftHand'])
_c, _ = solve({**dict(hips=(0, RP['Hips'][1], 0), footL=(0.12, 0), footR=(-0.12, 0)), 'handL': np.array([0.2, -1.0, 0.0]), 'elbowL': (0, 0, -1), 'palmL': (0, 0, -1)})
_W = rig.world(_c, 0)
REACH = np.linalg.norm(np.mean([_W('LeftHand'+g)[:3, 3] for g in GRIP], 0)-_W('LeftArm')[:3, 3])
print('  fist offset %.3f, straight reach to fist %.3f' % (FIST_D, REACH)); WARN.clear()
STAND = dict(hips=(0, RP['Hips'][1], 0), pelvis=(0, 0, 0), spine=(0, 0, 0), neck=0, head=0, toe=8)
FL, FR = (0.11, 0.06), (-0.11, 0.06)

def body_W(P):
    n = len(WARN); c, _ = solve({k: v for k, v in P.items() if not k.startswith(('hand', 'grip'))}); del WARN[n:]
    return rig.world(c, 0)

# ---------------- штанги и блины ----------------
MARK = __import__('json').load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logo_mark.json')))
def wings(g, c, w, ex, ey):
    """Логотип сайта (три крыла) шириной w, плоско в точке c; ex, ey — «вправо» и «вверх» для зрителя."""
    ex, ey = nz(ex), nz(ey); n = np.cross(ex, ey)
    for m_ in MARK:
        p = np.array(m_['p'])*w; P3 = np.asarray(c, float)+np.outer(p[:, 0], ex)+np.outer(p[:, 1], ey); I = []
        for t in m_['t']: I += t if np.dot(np.cross(P3[t[1]]-P3[t[0]], P3[t[2]]-P3[t[0]]), n) > 0 else [t[0], t[2], t[1]]
        g._add(P3, [n]*len(P3), I)
M_KNURL = mat('Knurled steel', (0.24, 0.245, 0.255), 0.8, 0.5); M_BUMP = mat('Bumper rubber', (0.030, 0.030, 0.033), 0.0, 0.70); M_HUB = mat('Hub steel', (0.55, 0.56, 0.58), 0.95, 0.32); M_LOCK = mat('Lock collar', (0.05, 0.052, 0.058), 0.5, 0.4)
def lathe(g, x0, pts, seg=56, sharp=38):
    """Тело вращения вокруг оси X: pts — профиль (x, радиус) слева направо; мягкие переходы сглажены, острые грани — чёткие."""
    p = np.array(pts, float); p[:, 0] += x0; t = np.diff(p, axis=0); n = np.stack([-t[:, 1], t[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); m = len(t); cs = np.cos(np.radians(sharp))
    th = np.linspace(0, 2*np.pi, seg, endpoint=False); c, q = np.cos(th), np.sin(th); P, N, I, last = [], [], [], None
    def ring(pt, nn): P.append(np.stack([np.full(seg, pt[0]), pt[1]*c, pt[1]*q], 1)); N.append(np.stack([np.full(seg, nn[0]), nn[1]*c, nn[1]*q], 1)); return (len(P)-1)*seg
    for i in range(m):                                                  # на гладких переходах кольцо вершин общее
        A_ = last if last is not None else ring(p[i], n[i]); sm = i < m-1 and n[i]@n[i+1] > cs; B_ = ring(p[i+1], nz(n[i]+n[i+1]) if sm else n[i]); last = B_ if sm else None
        for j in range(seg):
            k = (j+1) % seg
            for tr, rad in (((A_+j, A_+k, B_+j), p[i][1]), ((A_+k, B_+k, B_+j), p[i+1][1])):
                if rad > 1e-6: I += tr
    P, N, I = np.vstack(P), np.vstack(N), np.array(I).reshape(-1, 3); kr = np.cross(P[I[:, 1]]-P[I[:, 0]], P[I[:, 2]]-P[I[:, 0]]); fl = np.einsum('ij,ij->i', kr, N[I].sum(1)) < 0; I[fl] = I[fl][:, [0, 2, 1]]; g._add(P, N, I.ravel())
def rim(w, R, b, k=4):
    """Скруглённый обод: дуга радиуса b на левом и правом краю."""
    A = np.linspace(0, np.pi/2, k+1); return [(-w/2+b-b*np.cos(t), R-b+b*np.sin(t)) for t in A], [(w/2-b+b*np.sin(t), R-b+b*np.cos(t)) for t in A]
def bumper(gr, x, w, R, hub=0.0255, faces=(-1, 1)):
    """Обрезиненный блин: скруглённый обод, утопленное поле, стальная втулка, оранжевая кромка и крылья логотипа на видимых сторонах faces."""
    rub, steel, acc = gr; k = R/0.225; d = min(0.007*k+0.001, w*0.22); a_, b_ = rim(w, R, min(0.010*k+0.001, w*0.3)); r1, r2, rh = R-0.026*k, R-0.033*k, max(0.078*k, hub+0.018); r3 = rh+0.008*k; rs = hub+(rh-hub)*0.62
    L = [(-w/2, rs), (-w/2, rh), (-w/2+d, r3), (-w/2+d, r2), (-w/2, r1)]; lathe(rub, x, L+a_+b_+[(-q[0], q[1]) for q in L[::-1]], seg=56 if R > 0.2 else 40)
    lathe(steel, x, [(-w/2-0.0015, hub), (-w/2-0.0015, rs-0.002), (-w/2, rs), (w/2, rs), (w/2+0.0015, rs-0.002), (w/2+0.0015, hub)], seg=40)
    lathe(acc, x, [(-0.0008, R+0.0004), (0.0008, R+0.0004)] if w < 0.03 else [(-0.0022, R+0.0004), (0.0022, R+0.0004)])                                  # тонкая линия по ободу
    for sg in faces:
        f = sg*(w/2-d+0.0006); ring = [(f, r2-0.007*k), (f, r2-0.0025*k)]; lathe(acc, x, ring if sg < 0 else ring[::-1])
        for up in (-1, 1): wings(acc, [x+f+sg*0.0004, up*(r3+r2-0.008*k)/2, 0], 0.092*k, (0, 0, -sg*up), (0, up, 0))
def olympic_bar():
    """Олимпийский гриф 2,2 м: насечка, втулки с буртиком и проточками, два блина 45 см с каждой стороны и замок."""
    ch, kn, hb, rub, acc, lk = (Geo() for _ in range(6)); ch.cyl([0, 0, 0], [1, 0, 0], BAR_R, 1.32, seg=24)
    kn.cyl([0, 0, 0], [1, 0, 0], BAR_R+0.0004, 0.12, seg=24)
    for sg in (-1, 1):
        for x0, x1 in ((0.165, 0.452), (0.460, 0.630)): kn.cyl([sg*(x0+x1)/2, 0, 0], [1, 0, 0], BAR_R+0.0004, x1-x0, seg=24)
        S = [(0.650, 0.014), (0.650, 0.032), (0.653, 0.036), (0.671, 0.036), (0.674, 0.033), (0.676, 0.025), (0.900, 0.025), (0.901, 0.0238), (0.907, 0.0238), (0.908, 0.025), (1.030, 0.025), (1.031, 0.0238), (1.037, 0.0238), (1.038, 0.025), (1.095, 0.025), (1.100, 0.021), (1.100, 0.0)]
        lathe(ch, 0, S if sg > 0 else [(-x, q) for x, q in S[::-1]], seg=36)
        cap = [(1.1006, 0.0195), (1.1006, 0.0165)]; lathe(acc, 0, cap if sg > 0 else [(-x, q) for x, q in cap[::-1]], seg=32); wings(acc, [sg*1.1006, 0, 0], 0.021, (0, 0, -sg), (0, 1, 0))
        bumper((rub, hb, acc), sg*0.7265, 0.053, 0.225, faces=(-sg,)); bumper((rub, hb, acc), sg*0.7765, 0.043, 0.225, faces=(sg,))
        K = [(-0.015, 0.0255), (-0.015, 0.040), (-0.012, 0.043), (0.012, 0.043), (0.015, 0.040), (0.015, 0.0255)]; lathe(lk, sg*0.817, K, seg=36); lathe(acc, sg*0.817, [(-0.004, 0.0434), (0.004, 0.0434)], seg=36)
    return add_mesh([(mid['Chrome'], ch), (M_KNURL, kn), (M_HUB, hb), (M_BUMP, rub), (M_ACCENT, acc), (M_LOCK, lk)])
dst.nodes[BAR].mesh = olympic_bar()

# ---------------- фирменные гантели ----------------
DB_SIZES = {'S': (0.047, 0.066, 0.140), 'M': (0.061, 0.066, 0.153), 'L': (0.067, 0.070, 0.170), 'XL': (0.078, 0.070, 0.176)}      # радиус головки, начало и конец головки по X
def brand_dumbbell(R, x0, x1):
    """Обрезиненная круглая головка с оранжевой линией, стальная чаша с крыльями логотипа на торце, рукоять с утолщением под ладонь и насечкой."""
    ch, kn, rub, acc, st = (Geo() for _ in range(5)); k = R/0.067; w = x1-x0; mir = lambda q: [(-x, y) for x, y in q[::-1]]
    H = [(x, 0.0132+0.0024*np.cos(np.pi/2*min(1, abs(x)/(x0*0.86)))**2) for x in np.linspace(-x0, x0, 15)]; lathe(ch, 0, H, seg=24)      # рукоять чуть толще в середине
    g = np.linspace(-0.043, 0.043, 9); lathe(kn, 0, [(x, 0.0136+0.0024*np.cos(np.pi/2*min(1, abs(x)/(x0*0.86)))**2) for x in g], seg=24)       # насечка
    for sg in (-1, 1):
        put = lambda G_, q, seg=32: lathe(G_, 0, q if sg > 0 else mir(q), seg=seg)
        put(ch, [(x0-0.009, 0.0134), (x0-0.009, 0.0195), (x0-0.0065, 0.0225), (x0+0.002, 0.0225)], 28)                                      # втулка у рукояти
        b = 0.013*k; A = np.linspace(0, np.pi/2, 5); rf = R*0.70; gx = x0+w*0.30; d = 0.0032
        inn = [(x0+b-b*np.cos(t), R-b+b*np.sin(t)) for t in A]; out = [(x1-b+b*np.sin(t), R-b+b*np.cos(t)) for t in A]
        put(rub, [(x0, 0.020)]+inn+[(gx-0.0032, R), (gx-0.0020, R-0.0016), (gx+0.0020, R-0.0016), (gx+0.0032, R)]+out+[(x1, rf+0.002), (x1-d, rf)], 40)
        put(acc, [(gx-0.0020, R-0.0011), (gx+0.0020, R-0.0011)], 40)                                                                        # линия по ободу
        put(st, [(x1-d, rf), (x1-0.0006, rf-0.0012), (x1-0.0006, rf-0.0042), (x1-0.0036, rf-0.0072), (x1-0.0036, 0.0)])                     # торцевая чаша
        f = sg*(x1-0.0032); q = [(x1-0.0032, rf-0.0098), (x1-0.0032, rf-0.0112)]; put(acc, q)
        wings(acc, [f, 0, 0], 1.22*(rf-0.012), (0, 0, -sg), (0, 1, 0))
    return add_mesh([(mid['Chrome'], ch), (M_KNURL, kn), (M_BUMP, rub), (M_ACCENT, acc), (M_LOCK, st)])
def db_pts(R, x0, x1):
    """Точки поверхности для проверки, что гантель не входит в тело."""
    t = np.radians(np.arange(0, 360, 30)); return np.array([[sg*x, q*np.cos(a), q*np.sin(a)] for sg in (-1, 1) for x, q in ((x0, R*0.86), (x0+0.012, R), ((x0+x1)/2, R), (x1-0.012, R), (x1, R*0.86)) for a in t])
DBH = [add_node(n, 0) for n in ('DumbbellHeavyL', 'DumbbellHeavyR')]
for _pair, _sz in ((DB, 'S'), (MDB, 'M'), (DBH, 'L'), (BDB, 'XL')):
    _m = brand_dumbbell(*DB_SIZES[_sz])
    for _n in _pair: dst.nodes[_n].mesh = _m                             # левая и правая — одна сетка
DB_PTS, MDB_PTS, HDB_PTS, BDB_PTS = (db_pts(*DB_SIZES[q]) for q in ('S', 'M', 'L', 'XL'))
def dumbbell_track(clip, N, nodes=None, up=-1):
    """Гантель жёстко держится в кисти: поворот берётся от ладони (не перескакивает). up — куда смотрит верх логотипа: -1 к предплечью, 1 к пальцам."""
    G = grips(clip, N); out = []
    for node, sd in zip(nodes or DB, ('Left', 'Right')):
        k = sd[0].lower(); r = [look(g['a'+k], wrot(rig.world(clip, f)(sd+'Hand'))@np.array(HANDS[sd]['dir'])*up) for f, g in enumerate(G)]
        out += [(node, 'show', None), (node, 'translation', [g['g'+k] for g in G]), (node, 'rotation', fix_sign(r))]
    return out

# ---------------- становая тяга ----------------
DL_TOPB = 0.0
DL_GRIP = 0.25                        # половина ширины хвата
PLATE_R = 0.225
DL_FEET = dict(footL=(0.13, 0.17), footR=(-0.13, 0.17), toe=10)
DL_BAR_Z = 0.11                       # гриф над серединой стопы
SH_YAW = float(np.degrees(np.arctan2(RP['LeftArm'][2]-RP['RightArm'][2], RP['LeftArm'][0]-RP['RightArm'][0])))    # плечевые суставы в скелете чуть не на одной линии — при наклоне руки выходили разной длины
print('  shoulder yaw fix %.2f' % SH_YAW)
def dl_pose(s, th, P=None, back=0.0):
    P = dict(P or {}); P['s'] = s
    P.update(pelvis=(th*0.85, 0, 0), spine=(th*0.15+3*(1-s), SH_YAW, 0), neck=-th*0.3, head=-th*0.25, kneeout=6, **DL_FEET)
    rel = mid_shoulder_rel(P)
    hang = REACH*0.99
    dx = DL_GRIP-abs(RP['LeftArm'][0])
    dz = 0.05-0.17*s**1.6-back                                     # внизу плечи чуть впереди грифа, вверху — гриф у бёдер
    sh_stand = mid_shoulder_rel({**STAND, **DL_FEET})+np.array(STAND['hips'])
    top = sh_stand[1]-np.sqrt(hang**2-dx**2-(0.12+DL_TOPB)**2)   # DL_TOPB — отвод корпуса вверху, чтобы колени выпрямлялись
    by = PLATE_R+(top-PLATE_R)*s
    bar = np.array([0, by, DL_BAR_Z])
    sh = np.array([0, by+np.sqrt(hang**2-dx**2-dz**2), DL_BAR_Z+dz])
    P['hips'] = sh-rel
    P.update(gripL=bar+[DL_GRIP, 0, 0], gripR=bar-[DL_GRIP, 0, 0], elbowL=(0.3, 0, -1), elbowR=(-0.3, 0, -1),
             palmL=(0, 0, -1), palmR=(0, 0, -1), axisL=(1, 0, 0), axisR=(1, 0, 0))
    return P, bar
def seg_dist(p, a, b):
    ab = b-a; t = np.clip(np.dot(p-a, ab)/np.dot(ab, ab), 0, 1); return np.linalg.norm(p-(a+t*ab))
def dl_clear(s, th):
    """Насколько гриф отстоит от голени/колена/бедра (в плоскости YZ), минус нужный зазор."""
    P, bar = dl_pose(s, th); c, _ = solve(P); W = rig.world(c, 0); m = 1
    yz = lambda v: np.array([v[1], v[2]])
    for sd in ('Left', 'Right'):
        h, k, a = (yz(W(sd+b)[:3, 3]) for b in ('UpLeg', 'Leg', 'Foot'))
        m = min(m, seg_dist(yz(bar), k, a)-0.055*BODY, np.linalg.norm(yz(bar)-k)-0.075*BODY)
        if s < 0.8: m = min(m, seg_dist(yz(bar), h, k)-0.08*BODY)
    return m
DL_S = np.linspace(0, 1, 26)
BODY = REACH/0.661                                           # толщина конечностей ~ пропорциональна росту
def dl_need():
    need = []
    for s_ in DL_S:
        th = 50*(1-s_**1.35)
        while dl_clear(s_, th) < 0 and th < 80: th += 1.0
        need.append(th)
    return need
# гриф над серединой стопы; если корпус внизу получается почти горизонтальным — чуть вперёд (для другой анатомии)
while True:
    need = dl_need()
    if max(need[:4]) <= 60 or DL_BAR_Z > 0.16: break
    DL_BAR_Z += 0.01
print('  deadlift bar z %.2f' % DL_BAR_Z)
need = np.array(need)
need = np.maximum.accumulate(need[::-1])[::-1]+1.0           # монотонно: чем выше гриф, тем прямее корпус
need = np.convolve(np.r_[need[0], need, need[-1]], [1/3, 1/3, 1/3], 'valid')
print('  deadlift trunk angle by height:', need[::5].round(1))
WARN.clear()
# гриф не проходит сквозь бёдра: по коже считаем, сколько не хватает, и отводим корпус назад (гриф идёт вертикально)
def dl_touch(s, back):
    P, bar = dl_pose(s, float(np.interp(s, DL_S, need)) if s < 1 else 0.0, back=back)
    V = skin(body_W(P), R_LEGS | R_TRUNK); return touch(V, bar, (0, 0, 1), 0.30)
DL_BACK = np.zeros(len(DL_S))
for _ in range(6):
    DL_BACK = np.maximum(0, DL_BACK+[dl_touch(s_, b_) for s_, b_ in zip(DL_S, DL_BACK)]); DL_TOPB = DL_BACK[-1]
DL_BACK = np.maximum(DL_BACK, np.convolve(np.pad(DL_BACK, 2, 'edge'), np.ones(5)/5, 'valid'))
print('  deadlift body back by height:', DL_BACK[::5].round(3)); WARN.clear()
def deadlift_fn(P):
    s = P['s']; th = float(np.interp(s, DL_S, need)) if s < 1 else 0.0
    P, _ = dl_pose(s, th, P, back=float(np.interp(s, DL_S, DL_BACK)))
    return P

animate('deadlift', [(0, dict(s=1)), (0.4, dict(s=1)), (1.7, dict(s=0)), (2.0, dict(s=0)), (3.1, dict(s=1)), (3.4, dict(s=1))],
        props_fn=bar_track, grip=True, fn=deadlift_fn)

def shoulder(P, side='Left'):
    Q = dict(P); Q.setdefault('footL', FL); Q.setdefault('footR', FR)
    Q = {k: v for k, v in Q.items() if not k.startswith(('hand', 'grip'))}
    c, _ = solve(Q); return rig.world(c, 0)(side+'Arm')[:3, 3]

# ---------------- выпады вперёд (поочерёдно) ----------------
def arms_relaxed(P):
    """Руки свободно висят вдоль тела, чуть согнуты; P['swing'] — лёгкий мах (+ левая вперёд)."""
    sw = P.get('swing', 0)
    for k, sd, sg in (('L', 'Left', 1), ('R', 'Right', -1)):
        S = shoulder(P, sd)
        d = nz(np.array([sg*0.10, -1, 0.06+sg*sw]))
        P['grip'+k] = S+d*REACH*0.95
        P['elbow'+k] = np.array([sg*0.25, 0, -1.0])
        P['palm'+k] = np.array([-sg*1.0, 0, -0.15])
    return P
from scipy.interpolate import PchipInterpolator as _PC
from scipy.ndimage import gaussian_filter1d as _gf
LG_K = RP['Hips'][1]/0.9606; LG_T = 2.8                             # рост; длительность одного шага, с
def _lg(pts, smooth=0.0):
    """Плавная кривая по точкам (время, значение): скорость не обнуляется в каждой точке, как у обычных ключей."""
    t, v = np.array(pts, float).T; u = np.linspace(0, LG_T, 281); y = _PC(t, v)(u)
    if smooth: y = _gf(y, smooth/(u[1]-u[0]), mode='nearest')
    return lambda s: float(np.interp(s, u, y))
_Hy = RP['Hips'][1]-0.006*LG_K; _ST = 0.71*LG_K
K_ = LG_K
LG = dict(                                                            # фазы: перенос веса → мах коленом → пятка на пол → вниз → толчок → мах назад → стойка
    y=_lg([(0, _Hy), (0.20, _Hy-0.012*K_), (0.42, _Hy-0.030*K_), (0.66, _Hy-0.120*K_), (0.82, _Hy-0.205*K_), (1.02, _Hy-0.325*K_), (1.22, 0.556*K_), (1.36, 0.558*K_), (1.60, _Hy-0.265*K_), (1.80, _Hy-0.130*K_), (2.00, _Hy-0.040*K_), (2.28, _Hy-0.012*K_), (2.60, _Hy), (LG_T, _Hy)], 0.04),
    z=_lg([(0, 0), (0.18, 0.006), (0.34, 0.050*K_), (0.52, 0.165*K_), (0.68, 0.262*K_), (0.90, 0.328*K_), (1.20, 0.358*K_), (1.36, 0.355*K_), (1.58, 0.310*K_), (1.78, 0.218*K_), (1.98, 0.095*K_), (2.18, 0.008*K_), (2.34, -0.012*K_), (2.62, 0), (LG_T, 0)], 0.045),
    x=_lg([(0, 0), (0.06, 0), (0.28, -0.052), (0.46, -0.050), (0.78, -0.008), (1.2, 0.006), (1.6, -0.010), (1.90, -0.046), (2.12, -0.048), (2.50, 0), (LG_T, 0)], 0.05),
    fz=_lg([(0, 0), (0.20, 0), (0.34, 0.14), (0.50, 0.55), (0.62, 0.86), (0.74, 1), (1.70, 1), (1.83, 0.89), (2.00, 0.49), (2.14, 0.16), (2.30, 0), (LG_T, 0)], 0.045),
    fy=_lg([(0, 0), (0.18, 0), (0.32, 0.105), (0.44, 0.145), (0.57, 0.100), (0.70, 0.022), (0.79, 0), (1.68, 0), (1.80, 0.050), (1.96, 0.130), (2.10, 0.105), (2.24, 0.025), (2.34, 0), (LG_T, 0)], 0.03),
    fp=_lg([(0, 0), (0.08, 0), (0.22, 20), (0.34, 26), (0.46, 8), (0.60, -11), (0.71, -15), (0.87, 0), (1.56, 0), (1.72, -12), (1.86, -2), (2.02, 20), (2.16, 16), (2.32, 3), (2.46, 0), (LG_T, 0)], 0.05),
    heel=_lg([(0, 0), (0.36, 0), (0.56, 14), (0.74, 32), (1.02, 50), (1.22, 57), (1.36, 57), (1.60, 44), (1.82, 22), (2.02, 5), (2.20, 0), (LG_T, 0)], 0.035),
    lean=_lg([(0, 0), (0.30, 1.5), (0.60, 3.5), (0.80, 7), (1.10, 8), (1.36, 9), (1.58, 10), (1.85, 4), (2.12, -1.5), (2.45, 0), (LG_T, 0)], 0.05),
    yaw=_lg([(0, 0), (0.35, 3), (0.66, 8), (1.2, 7), (1.4, 7), (1.9, 3), (2.3, 0), (LG_T, 0)], 0.05),
    roll=_lg([(0, 0), (0.12, 0), (0.32, 3.0), (0.55, 2.0), (0.80, 0), (1.72, 0), (1.95, 3.0), (2.15, 2.0), (2.42, 0), (LG_T, 0)], 0.05))
_u = np.linspace(0, LG_T, 281); _az = _gf(np.gradient(np.gradient([LG['z'](u_) for u_ in _u], _u), _u), 9)      # ускорение таза вперёд — гантели чуть отстают
def lunge_fn(P):
    t = P['t'] % (2*LG_T); left = t < LG_T; u = t if left else t-LG_T; sg = 1 if left else -1; F, B = ('L', 'R') if left else ('R', 'L'); v = {k: f(u) for k, f in LG.items()}
    P['foot'+F] = (sg*0.105, 0.06+_ST*v['fz'], v['fp'], v['fy']); P['foot'+B] = (-sg*0.105, 0.06, v['heel'], 0.0); P['toefollow'+F] = v['fy'] > 0.004 or v['fp'] < 0
    P.update(hips=(sg*v['x'], v['y'], v['z']), pelvis=(v['lean'], -sg*v['yaw'], -sg*v['roll']), spine=(-0.45*v['lean'], sg*1.1*v['yaw'], sg*1.3*v['roll']), neck=-0.45*v['lean'], head=0, toe=7, kneeout=2)
    Q_ = {k: x for k, x in P.items() if not k.startswith(('hand', 'grip', 'elbow', 'palm', 'axis'))}
    for _ in range(2):                                               # подошва не уходит в пол (по коже)
        W_ = body_W(Q_)
        for k, sd in (('L', 'Left'), ('R', 'Right')):
            low = skin(W_, R_FOOT[sd])[:, 1].min(); f_ = list(P['foot'+k]); f_[3] += max(0, 0.0005-low); P['foot'+k] = Q_['foot'+k] = tuple(f_)
    sw = -0.045*float(np.interp(u, _u, _az))                          # руки висят под весом гантелей и слегка отстают от корпуса
    for k, sd, s_ in (('L', 'Left', 1), ('R', 'Right', -1)):
        S = shoulder(P, sd); P['grip'+k] = S+REACH*0.972*nz(np.array([s_*0.10, -1, 0.035+sw])); P['elbow'+k] = np.array([s_*0.25, 0, -1.0])
        P['palm'+k] = np.array([-s_*1.0, 0, 0]); P['axis'+k] = nz(np.array([-s_*0.10, sw, 1.0]))
    return P
animate('lunge', [(0, dict(_u=0.0)), (LG_T, dict(_u=1.0)), (2*LG_T, dict(_u=0.0))], props_fn=lambda c, N: dumbbell_track(c, N, MDB), grip=True, fn=lunge_fn, clear='mid', live=True)
def lunge_bw_fn(P):                                                  # тот же шаг без гантелей: руки на поясе
    P = lunge_fn(P); H = np.array(P['hips'], float)
    for k, sg in (('L', 1), ('R', -1)):
        for q in ('grip', 'axis'): P.pop(q+k, None)
        P['hand'+k] = H+[sg*0.22, 0.10, 0.0]; P['elbow'+k] = np.array([sg*1.0, -0.15, -0.55]); P['palm'+k] = np.array([-sg*1.0, 0, 0])
    return P
animate('lunge_bodyweight', [(0, dict(_u=0.0)), (LG_T, dict(_u=1.0)), (2*LG_T, dict(_u=0.0))], hand=RELAX, fn=lunge_bw_fn, clear=hands_on_hips, live=True)

# ---------------- жим штанги стоя ----------------
def arm_fk(P, k, u, l):
    """Рука по направлениям: u — плечо (от плеча к локтю), l — предплечье; кисть и локоть получаются сами."""
    sd = 'Left' if k == 'L' else 'Right'; Lm = LIMB[(sd, 'arm')]; u, l = nz(u), nz(l); S = shoulder(P, sd)
    P['hand'+k] = S+Lm['la']*u+Lm['lb']*l; P['elbow'+k] = nz(u-l); P.pop('grip'+k, None); return S, u, l
def hips_for_knee(P, side, ang):
    """Высота таза, при которой колено ноги side согнуто на заданный угол (180 — прямая)."""
    h = np.array(P['hips'], float); Lm = LIMB[(side, 'leg')]; a, b = Lm['la'], Lm['lb']; L = np.sqrt(a*a+b*b-2*a*b*np.cos(np.radians(ang)))
    n = len(WARN); c, po = solve({k: v for k, v in P.items() if not k.startswith(('hand', 'grip'))}); del WARN[n:]
    hj = rig.world(c, 0)(side+'UpLeg')[:3, 3]; f = P['foot'+side[0]]; sg = 1 if side == 'Left' else -1
    an = np.array([f[0], BALL_Y+(f[3] if len(f) > 3 else 0), f[1]])-Ry(P.get('toe', 8)*sg)@Rx(f[2] if len(f) > 2 else 0)@(RP[side+'ToeBase']-RP[side+'Foot'])
    h[1] += an[1]+np.sqrt(L*L-(hj[0]-an[0])**2-(hj[2]-an[2])**2)-hj[1]; return tuple(h)
def smooth_poles(fn, sig=3.0, n=41):
    """fn(s) → направления локтей (Л, П); сглаженная таблица, чтобы локоть не дёргался."""
    from scipy.ndimage import gaussian_filter1d
    S_ = np.linspace(0, 1, n); T = gaussian_filter1d(np.array([fn(q) for q in S_]), sig, axis=0, mode='nearest'); WARN.clear()
    return lambda s: [nz([np.interp(s, S_, T[:, k, i]) for i in range(3)]) for k in (0, 1)]
_oS = body_W(dict(STAND, footL=(0.18, 0.05), footR=(-0.18, 0.05))); _oX = (_oS('LeftArm')[0, 3]-_oS('RightArm')[0, 3])/2
OHP_FEET = dict(footL=(_oX+0.070, 0.05), footR=(-_oX-0.070, 0.05), toe=14, kneeout=3)      # ноги чуть шире плеч
OHP_GRIP = _oX+0.062                                                 # хват на ширине плеч (по внешнему краю дельт)
_o_lean = _PC([0, 0.12, 0.5, 0.8, 1], [0.8, 1, 0.75, 0.15, 0]); _o_head = _PC([0, 0.1, 0.45, 0.75, 1], [0.9, 1, 0.9, 0.15, 0])
OHP_DC = 0.0                                                            # плечевые суставы скелета чуть разной высоты — вверху руки одинаково прямые
def ohp_body(s):
    """Ноги прямые, чуть шире плеч; пока гриф идёт мимо лица, грудь чуть вверх и голова отведена назад, потом голова возвращается под гриф."""
    ln, hd = float(_o_lean(s)), float(_o_head(s)); up = np.clip((s-0.45)/0.55, 0, 1); up = up*up*(3-2*up)
    P = dict(OHP_FEET, hips=(0, 0.9, 0.012*ln), pelvis=(-1.5*ln, 0, 0), spine=(-5*ln, 0, 0), neck=-13*hd+3*up, head=8*hd+2*up, clav=(2+12*up, 2+12*up+OHP_DC*up))
    P['hips'] = hips_for_knee(P, 'Left', 174); return P
OHP_W = (-26, -6); OHP_FWD = 0.170; OHP_LOW = 0.120                                    # запястье внизу / вверху; старт — на 12 см выше плечевых суставов (верх груди, под подбородком)
def _ohp_table(n=41):
    """Гриф: от верха груди почти по прямой вверх в 2–3 см от лица, вверху — над плечами."""
    SS = np.linspace(0, 1, n); R_HT = R_TRUNK | region('Head'); W1 = body_W(ohp_body(1.0)); S1 = (W1('LeftArm')[:3, 3]+W1('RightArm')[:3, 3])/2; W0 = body_W(ohp_body(0.0)); S0 = (W0('LeftArm')[:3, 3]+W0('RightArm')[:3, 3])/2
    dx = OHP_GRIP-_oX; zt = S1[2]+0.045; yt = S1[1]+np.sqrt((REACH*0.998)**2-dx**2-0.045**2); y0 = S0[1]+OHP_LOW; Y = y0+(yt-y0)*SS; need = []
    for s, y in zip(SS, Y): V = skin(body_W(ohp_body(s)), R_HT); need.append(touch(V, [0, y, 0], (0, 0, 1), 0.10) if y < V[:, 1].max()+0.02 else -1.0)
    need = np.array(need); face = max(need.max()+0.024, S1[2]+OHP_FWD); z0 = max(need[0]+0.014, face-0.058); top = SS[need > -1].max()
    w = np.clip(SS/0.16, 0, 1); w = w*w*(3-2*w); q = np.clip((SS-top)/(1-top), 0, 1); q = q*q*(3-2*q); z = z0+(face-z0)*w; z = z+(zt-z)*q; z = np.maximum(z, need+0.010); z = np.r_[z[0], _gf(z, 1.5, mode='nearest')[1:-1], z[-1]]
    print('  overhead press: feet %.3f grip %.3f, bar y %.3f..%.3f z %s, face gap min %.0f mm' % (OHP_FEET['footL'][0], OHP_GRIP, Y[0], Y[-1], z[::5].round(3), (z-need)[need > -1].min()*1000)); WARN.clear()
    return SS, Y, z
OHP_S, OHP_Y, OHP_Z = _ohp_table()
OHP_POLE = None
def elbow_under(S, G, sg):
    """Локоть под грифом: сбоку предплечье вертикально, спереди — насколько позволяет длина плеча."""
    u = nz(G-S); la = LIMB[('Left', 'arm')]['la']; lb = REACH-la-0.010; L = np.clip(np.linalg.norm(G-S), abs(lb-la)+1e-3, (la+lb)*0.9995); ca = np.clip((la*la+L*L-lb*lb)/(2*la*L), -1, 1); C = S+u*la*ca; r = la*np.sqrt(1-ca*ca)
    e1 = nz(np.cross(u, [0, 0, 1.0])); e2 = np.cross(u, e1); T = np.radians(np.arange(0, 360, 2)); D = np.outer(np.cos(T), e1)+np.outer(np.sin(T), e2); E = C+r*D
    c = (E[:, 2]-G[2]-0.012)**2+0.12*(sg*E[:, 0]-sg*G[0])**2+0.02*(E[:, 1]-S[1]+la)**2+10*np.minimum(0, sg*E[:, 0]-abs(S[0])-0.015)**2; return D[c.argmin()]
def ohp_fn(P):
    s = P['s']; P.update(ohp_body(s)); b = np.array([0, np.interp(s, OHP_S, OHP_Y), np.interp(s, OHP_S, OHP_Z)])
    for i, (k, sd, sg) in enumerate((('L', 'Left', 1), ('R', 'Right', -1))):
        P['grip'+k] = b+np.array([sg*OHP_GRIP, 0, 0]); P['axis'+k] = np.array([1.0, 0, 0]); P['palm'+k] = nz(np.array([0, 0.3, 1.0])); P['wrist'+k] = OHP_W[0]+(OHP_W[1]-OHP_W[0])*s
        P['elbow'+k] = OHP_POLE(s)[i] if OHP_POLE else elbow_under(shoulder(P, sd), P['grip'+k], sg)
    return P
OHP_POLE = smooth_poles(lambda q: [ohp_fn(dict(s=q))['elbow'+k] for k in 'LR'], 2.0)
def short_bar():
    """Короткая фиксированная штанга из зала: длина 1,25 м, обрезиненные головки с логотипом. Ось X, центр — середина грифа."""
    ch, kn, hd, ac, hb = (Geo() for _ in range(5)); ch.cyl([0, 0, 0], [1, 0, 0], BAR_R, 1.0, seg=24)
    for sg in (-1, 1):
        kn.cyl([sg*0.25, 0, 0], [1, 0, 0], BAR_R+0.0004, 0.26, seg=24)                          # насечка под ладони
        lathe(hb, sg*0.478, [(-0.013, 0.014), (-0.013, 0.024), (-0.010, 0.027), (0.010, 0.027), (0.013, 0.024)], seg=32)                    # втулка
        a_, b_ = rim(0.130, 0.112, 0.018, 6); H = [(-0.065, 0.0), (-0.065, 0.094)]+a_[1:]+b_[:-1]+[(0.065, 0.094), (0.065, 0.074), (0.061, 0.070), (0.061, 0.0)]
        lathe(hd, sg*0.555, H if sg > 0 else [(-x, q) for x, q in H[::-1]])
        lathe(ac, sg*0.555, [(-0.0022, 0.1124), (0.0022, 0.1124)]); f = sg*0.6164; R_ = [(f, 0.0640), (f, 0.0675)]; lathe(ac, 0, R_[::-1] if sg > 0 else R_); wings(ac, [f, 0, 0], 0.080, (0, 0, -sg), (0, 1, 0))
    return add_node('BarbellShort', add_mesh([(mid['Chrome'], ch), (M_KNURL, kn), (M_BUMP, hd), (M_ACCENT, ac), (M_HUB, hb)]))
SBAR = short_bar()
def sbar_track(clip, N): return [(SBAR,)+q[1:] for q in bar_track(clip, N)]
animate('overhead_press', [(0, dict(s=0)), (0.35, dict(s=0)), (1.5, dict(s=1)), (1.7, dict(s=1)), (3.3, dict(s=0))],
        props_fn=sbar_track, grip=True, fn=ohp_fn)

# ---------------- махи гантелями в стороны ----------------
LAT_FWD = 20                                                       # плоскость лопатки (° вперёд)
def lateral_fn(P):
    """Корпус слегка наклонён, плечи опущены; ведёт локоть: он выше запястья, мизинец выше большого пальца; не выше параллели."""
    a = P['a']; P.update(footL=(0.13, 0.05), footR=(-0.13, 0.05), toe=9, hips=(0, 0.9, -0.030), pelvis=(8, 0, 0), spine=(5, 0, 0), neck=-7, head=-4, clav=(-3, -3))
    P['hips'] = hips_for_knee(P, 'Left', 165)
    th = np.radians(9+82*a); ph = np.radians(LAT_FWD); bd = np.radians(14+8*a)                   # отведение плеча, сгиб локтя
    for k, sg in (('L', 1), ('R', -1)):
        fw = 0.10*(1-a)                                                                        # внизу руки висят чуть впереди бёдер
        u = nz(np.array([sg*np.sin(th)*np.cos(ph), -np.cos(th), np.sin(th)*np.sin(ph)+fw]))
        f = np.array([0, 0, 1.0])-u[2]*u; f = nz(f); l = np.cos(bd)*u+np.sin(bd)*f; l = nz(l+np.array([0, -0.17*a, 0]))      # кисть ниже локтя
        _, u, l = arm_fk(P, k, u, l)
        n = np.array([-sg*np.cos(th), -np.sin(th), -0.35*(1-a)]); n = nz(n-np.dot(n, l)*l)
        x = nz(np.cross(l, n)); x = x*np.sign(x[2]); x = nz(x+np.array([0, 0, 0.6])); P['palm'+k] = n
        P['axis'+k] = nz(np.array([x[0], x[1]*(1-0.6*a)-0.26*a, x[2]]))                        # большой палец ниже мизинца
    return P
animate('lateral_raise', [(0, dict(a=0)), (0.35, dict(a=0)), (1.45, dict(a=1)), (1.65, dict(a=1)), (3.25, dict(a=0))],
        props_fn=dumbbell_track, fn=lateral_fn, clear='dumbbells')

# ---------------- снаряды: общие детали ----------------
def rbox(g, c, size, r, R=np.eye(3), n=6):
    """Коробка со скруглёнными рёбрами (подушки, сиденья)."""
    h = np.asarray(size, float)/2; r = min(r, *(h*0.999)); inner = h-r
    for ax in range(3):
        for sgn in (-1, 1):
            u_ax, v_ax = [i for i in range(3) if i != ax]
            P = []; N = []
            for i in range(n+1):
                for j in range(n+1):
                    p = np.zeros(3); p[ax] = sgn; p[u_ax] = -1+2*i/n; p[v_ax] = -1+2*j/n
                    # плотнее к краям, чтобы скругление было гладким
                    p[u_ax] = np.sign(p[u_ax])*abs(p[u_ax])**0.6; p[v_ax] = np.sign(p[v_ax])*abs(p[v_ax])**0.6
                    q = p*h; cq = np.clip(q, -inner, inner); d = q-cq
                    nn = d/np.linalg.norm(d) if np.linalg.norm(d) > 1e-9 else np.eye(3)[ax]*sgn
                    P.append(R@(cq+r*nn)+c); N.append(R@nn)
            I = []
            for i in range(n):
                for j in range(n):
                    a = i*(n+1)+j; b = a+n+1
                    tri = [a, b, a+1, a+1, b, b+1]
                    # ориентация треугольников наружу
                    if (np.cross(np.array(P[b])-P[a], np.array(P[a+1])-P[a]) @ N[a]) < 0: tri = [a, a+1, b, a+1, b+1, b]
                    I += tri
            g._add(P, N, I)
def rtube(g, p0, p1, w, h, up=(0, 1, 0), r=0.008):
    """Прямоугольная профильная труба от p0 до p1."""
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); d = p1-p0; L = np.linalg.norm(d)
    x = nz(d); y = np.asarray(up, float); y = y-np.dot(y, x)*x
    if np.linalg.norm(y) < 1e-6: y = np.array([0, 0, 1.0])-x[2]*x
    y = nz(y); z = np.cross(x, y)
    rbox(g, (p0+p1)/2, (L, h, w), r, np.stack([x, y, z], 1), n=3)

M_STEEL = mat('Powder steel', (0.05, 0.052, 0.058), 0.55, 0.38)
M_PAD = mat('Vinyl pad', (0.028, 0.028, 0.03), 0.0, 0.62)
M_CHROME2 = mid.get('Chrome', mat('Chrome2', (0.8, 0.8, 0.82), 1.0, 0.18))

# ---------------- жим гантелей на наклонной скамье ----------------
INC = 32                                                     # наклон спинки, градусов от пола
INC_SEAT_Y = 0.45
INC_BASE = dict(hips=(0, 0.585, 0.0), pelvis=(-(90-INC)*0.84, 0, 0), spine=(-(90-INC)*0.16, 0, 0), neck=14, head=10,
                footL=(0.25, 0.66), footR=(-0.25, 0.66), toe=14, kneeout=12)
_c, _ = solve(INC_BASE); _W = rig.world(_c, 0)
HP = _W('Hips')[:3, 3]; S2 = _W('Spine2')[:3, 3]; U = nz(S2-HP); NB = nz(np.cross(U, [1, 0, 0]))   # NB — от спины к скамье
_Vb = skin(_W, region('Spine', 'LeftShoulder', 'RightShoulder')); _bd = ((_Vb-HP)@NB)[np.abs(_Vb[:, 0]) < 0.125].max()
for _n in np.arange(24, -30, -1.0):                                # затылок лежит на спинке
    INC_BASE.update(neck=float(_n)*0.6, head=float(_n)*0.4); _h = skin(body_W(INC_BASE), region('Head'))
    if ((_h-HP)@NB).max() > _bd-0.004: break
print('  incline: neck %.0f' % _n)
print('  incline: trunk angle from floor %.1f' % np.degrees(np.arcsin(U[1])))
def incline_fn(P):
    s = P['s']; P.update(INC_BASE)
    for k, sd, sg in (('L', 'Left', 1), ('R', 'Right', -1)):
        S = shoulder(P, sd)
        de = nz(np.array([sg*0.63, 0, 0])-U*0.70-NB*0.24)          # плечо: ~42° от корпуса, локоть чуть выше линии спины — внизу он согнут ~80°, не острее
        E = S+de*LIMB[(sd, 'arm')]['la']
        bottom = E+np.array([sg*0.035, LIMB[(sd, 'arm')]['lb']+0.07, 0])  # предплечье вертикально, гантель над локтем
        top = S+np.array([0, np.sqrt((REACH*0.992)**2-(0.165-abs(S[0]))**2), 0.0]); top[0] = sg*0.165     # руки перпендикулярно полу, гантели не касаются
        g = bottom+(top-bottom)*s+np.array([sg*0.03, 0, 0])*np.sin(np.pi*s)
        P['grip'+k] = g
        P['elbow'+k] = nz(lerp(tuple(de), (sg*0.8, -0.2, 0.45), s))
        P['palm'+k] = nz(-U+np.array([0, 0.25, 0])); P['axis'+k] = np.array([1.0, 0, 0])
        P['wrist'+k] = -12
    return P

def incline_bench():
    V_ = skin(_W, R_LEGS | region('Hips')); V_ = V_[(np.abs(V_[:, 0]) < 0.135) & (V_[:, 2] > HP[2]-0.02) & (V_[:, 2] < HP[2]+0.24)]; INC_SEAT_Y = V_[:, 1].min()+0.006; print('  incline: seat y %.3f' % INC_SEAT_Y)
    seat, pad, fr, rub, acc = Geo(), Geo(), Geo(), Geo(), Geo()
    # спинка: поверхность — по спине персонажа
    V_ = skin(_W, region('Hips', 'Spine', 'LeftShoulder', 'RightShoulder', 'UpLeg')); V_ = V_[np.abs(V_[:, 0]) < 0.125]; t_ = (V_-HP)@U; BACK_D = ((V_-HP)@NB)[(t_ > 0.04) & (t_ < 0.62)].max()-0.006; L = 0.84; T = 0.065
    Rb = np.stack([np.array([1., 0, 0]), -NB, U], 1)          # x — ширина, y — наружу (к спине), z — вдоль спины
    pad_c = HP+U*(L/2-0.005)+NB*(BACK_D+T/2)                  # снизу просвет для таза
    rbox(pad, pad_c, (0.27, T, L), 0.028, Rb)
    # сиденье
    sz = HP[2]+0.10
    seat_c = np.array([0, INC_SEAT_Y-0.035, sz])
    rbox(seat, seat_c, (0.29, 0.07, 0.33), 0.028)
    # подложки (фанера) под подушками
    rbox(fr, seat_c-[0, 0.045, 0], (0.24, 0.02, 0.29), 0.004)
    rbox(fr, pad_c+NB*(T/2+0.01), (0.22, 0.02, L-0.06), 0.004, Rb)
    # рама: центральная балка, стабилизаторы
    FZ, RZ = 0.42, pad_c[2]-np.cos(np.radians(INC))*L*0.42
    by = 0.13
    rtube(fr, [0, by, FZ], [0, by, RZ], 0.06, 0.09)
    for z, w in ((FZ, 0.56), (RZ, 0.60)):
        tube(fr, [-w/2, 0.045, z], [w/2, 0.045, z], 0.035)
        for sg in (-1, 1):
            rbox(rub, [sg*(w/2-0.02), 0.012, z], (0.06, 0.024, 0.075), 0.01)
            tube(rub, [sg*(w/2+0.004), 0.045, z], [sg*(w/2+0.02), 0.045, z], 0.037)
        rtube(fr, [0, 0.07, z], [0, by, z], 0.06, 0.05, up=(0, 0, 1))
    # колёса спереди
    for sg in (-1, 1): rub.cyl([sg*0.30, 0.05, FZ+0.05], [1, 0, 0], 0.05, 0.035)
    # стойка сиденья
    rtube(fr, [0, by, sz], [0, INC_SEAT_Y-0.09, sz], 0.06, 0.06, up=(0, 0, 1))
    # опора спинки: балка под подушкой + шарнир у сиденья + регулируемый упор
    bb0 = pad_c-U*(L/2-0.05)+NB*(T/2+0.05); bb1 = pad_c+U*(L/2-0.12)+NB*(T/2+0.05)
    rtube(fr, bb0, bb1, 0.06, 0.05, up=-NB)
    hinge = np.array([0, INC_SEAT_Y-0.10, bb0[2]])
    tube(fr, hinge-[0.045, 0, 0], hinge+[0.045, 0, 0], 0.03)
    rtube(fr, hinge, bb0, 0.05, 0.05)
    rtube(fr, [0, by, hinge[2]], hinge, 0.06, 0.06, up=(0, 0, 1))
    strut_top = pad_c+NB*(T/2+0.05)
    strut_bot = np.array([0, by+0.05, strut_top[2]-0.18])
    for sg in (-1, 1): rtube(fr, strut_bot+[sg*0.04, 0, 0], strut_top+[sg*0.04, 0, 0], 0.016, 0.04)
    tube(acc, strut_bot-[0.06, 0, 0], strut_bot+[0.06, 0, 0], 0.013)                # фиксатор
    # «лестница» регулировки
    for i in range(6):
        z = strut_bot[2]+0.05-i*0.055
        rbox(fr, [0, by+0.065, z], (0.07, 0.03, 0.018), 0.004)
    # ручка для перемещения и акцент
    tube(fr, [0, by, RZ], [0, by+0.10, RZ-0.08], 0.017)
    tube(acc, [-0.02, by+0.10, RZ-0.08], [0.02, by+0.10, RZ-0.08], 0.02)
    rbox(acc, [0, by+0.047, (FZ+RZ)/2], (0.062, 0.004, 0.25), 0.002)
    return add_node('InclineBench', add_mesh([(M_PAD, pad), (M_PAD, seat), (M_STEEL, fr), (M_RUBBER, rub), (M_ACCENT, acc)]))
IBENCH = incline_bench()
animate('incline_dumbbell_press', [(0, dict(s=0)), (0.35, dict(s=0)), (1.15, dict(s=1)), (1.4, dict(s=1)), (2.8, dict(s=0))],
        props_fn=lambda c, N: [(IBENCH, 'show', None)]+dumbbell_track(c, N, MDB, up=1), grip=True, fn=incline_fn)

# ================= партия 2: румынская тяга, тяга штанги в наклоне, подъёмы на бицепс, молотки, скручивания =================
def hang_grip(P, half, side):
    """Кулак прямо под плечом (руки висят вертикально), хват на расстоянии half от центра."""
    S = shoulder(P, side); sg = 1 if side == 'Left' else -1
    dx = half-abs(S[0]); dy = np.sqrt(max(1e-6, (REACH*0.985)**2-dx**2))
    return np.array([sg*half, S[1]-dy, S[2]])

def clear_bar(P, bar, side_legs=('Left', 'Right'), clr=0.085):
    """Сдвигает гриф вперёд (по +Z), пока он не отойдёт от бёдер/колен на clr (в плоскости YZ)."""
    W = body_W(P); yz = lambda v: np.array([v[1], v[2]])
    segs = [(yz(W(sd+'UpLeg')[:3, 3]), yz(W(sd+'Leg')[:3, 3])) for sd in side_legs]
    segs += [(yz(W(sd+'Leg')[:3, 3]), yz(W(sd+'Foot')[:3, 3])) for sd in side_legs]
    dz = 0.0
    for _ in range(60):
        q = np.array([bar[1], bar[2]+dz])
        if min(seg_dist(q, a, b) for a, b in segs) >= clr*BODY: break
        dz += 0.004
    return dz

# ---------------- румынская тяга ----------------
RDL_FEET = dict(footL=(0.12, 0.08), footR=(-0.12, 0.08), toe=8)
RDL_TH = 70; RDL_BACK = 0.255; RDL_KNEE = (173, 143)              # наклон корпуса, отвод таза, угол в колене (стоя / внизу)
RDL_GRIP = 0.24
def rdl_body(s):
    th = RDL_TH*s
    P = dict(**RDL_FEET, pelvis=(th*0.9, 0, 0), spine=(th*0.1, SH_YAW, 0), neck=-th*0.35, head=-th*0.2, kneeout=4, hips=(0, 0.9, -RDL_BACK*s))
    P['hips'] = hips_for_knee(P, 'Left', RDL_KNEE[0]+(RDL_KNEE[1]-RDL_KNEE[0])*np.sin(np.pi/2*s)); return P
def rdl_bar(s):
    """Гриф скользит по ногам: руки прямые, точка касания — по коже (contact.py)."""
    P = rdl_body(s); W = body_W(P); V = skin(W, R_LEGS | R_TRUNK); S = (W('LeftArm')[:3, 3]+W('RightArm')[:3, 3])/2
    dx = RDL_GRIP-min(abs(W('LeftArm')[0, 3]), abs(W('RightArm')[0, 3])); L = np.sqrt((REACH*0.99)**2-dx**2); z = S[2]
    for _ in range(12):
        y = S[1]-np.sqrt(max(1e-6, L*L-(z-S[2])**2)); z += 0.7*(touch(V, [0, y, z], (0, 0, 1), 0.30)+0.004)
    return y, z, S[2]
RDL_S = np.linspace(0, 1, 31); RDL_P = np.array([rdl_bar(s_) for s_ in RDL_S])
_z = RDL_P[:, 1]; _p = np.pad(_z, 3, 'edge'); _g = np.array([1, 3, 5, 6, 5, 3, 1])/24.; _z = np.maximum(_z, np.convolve(_p, _g, 'valid')); RDL_P[:, 1] = np.maximum(_z, np.convolve(np.pad(_z, 3, 'edge'), _g, 'valid'))
print('  rdl bar y', RDL_P[::6, 0].round(2), 'z', RDL_P[::6, 1].round(3), 'shoulder z', RDL_P[::6, 2].round(2)); WARN.clear()
def rdl_fn(P):
    s = P['s']; P.update(rdl_body(s)); z = float(np.interp(s, RDL_S, RDL_P[:, 1])); S = (shoulder(P, 'Left')+shoulder(P, 'Right'))/2
    dx = RDL_GRIP-min(abs(shoulder(P, 'Left')[0]), abs(shoulder(P, 'Right')[0])); y = S[1]-np.sqrt((REACH*0.99)**2-dx**2-(z-S[2])**2)
    for k, sg in (('L', 1), ('R', -1)):
        P['grip'+k] = np.array([sg*RDL_GRIP, y, z])
        P['elbow'+k] = np.array([sg*0.3, 0, -1.0]); P['palm'+k] = np.array([0, 0, -1.0]); P['axis'+k] = np.array([1.0, 0, 0])
    return P
animate('romanian_deadlift', [(0, dict(s=0)), (0.4, dict(s=0)), (1.9, dict(s=1)), (2.15, dict(s=1)), (3.25, dict(s=0))],
        props_fn=bar_track, grip=True, fn=rdl_fn)

# ---------------- становая тяга гири: гиря между стоп, спина прямая, работают ноги и таз ----------------
KBD_FEET = dict(footL=(0.205, 0.07), footR=(-0.205, 0.07), toe=24, kneeout=10); KBD_HALF = 0.046; KBD_TH = 53
def _kbd_trunk(s):
    th = KBD_TH*(1-s); return dict(KBD_FEET, hips=(0, 0.9, 0), pelvis=(th*0.88, 0, 0), spine=(th*0.12, 0, 0), neck=-th*0.35, head=-th*0.2)
def _kbd_leg(P):                                                       # таз относительно тазобедренного сустава, лодыжка
    W = body_W(P); return W('LeftUpLeg')[:3, 3]-np.array(P['hips']), W('LeftFoot')[:3, 3]
_LG = LIMB[('Left', 'leg')]; _la, _lb = _LG['la'], _LG['lb']
def _kbd_ends():
    L = REACH*0.985; P = _kbd_trunk(0.); y = 0.002+KB_R+KB_D; dx = 0.17-KBD_HALF
    P['hips'] = tuple(np.array([0, y+np.sqrt(L*L-dx*dx-0.02**2), 0.03])-mid_shoulder_rel(P)); o, A = _kbd_leg(P); v0 = np.array(P['hips'])+o-A
    P = _kbd_trunk(1.); P['hips'] = hips_for_knee(P, 'Left', 173); o, A = _kbd_leg(P); v1 = np.array(P['hips'])+o-A; return v0, v1
KBD_V0, KBD_V1 = _kbd_ends(); _kn = lambda v: np.arccos(np.clip((_la**2+_lb**2-v@v)/(2*_la*_lb), -1, 1)); KBD_K = (_kn(KBD_V0), _kn(KBD_V1)); print('  kettlebell dl knees', np.degrees(KBD_K).round(0))
def _kbd_arm(P, V, b):
    """На сколько отвести гирю вперёд, чтобы предплечья прошли перед животом, а не сквозь него."""
    W = body_W(P); S = W('LeftArm')[:3, 3]; T = b+np.array([KBD_HALF, 0.05, 0]); m = 0
    al = LIMB[('Left', 'arm')]; d_ = np.linalg.norm(T-S); bow = np.sqrt(max(0, (al['la']+al['lb'])**2-d_*d_))/2; E = (S+T)/2+nz(np.array([1.0, 0, 0.25]))*bow
    for t in np.linspace(0.05, 0.85, 9):
        for sg in (1, -1):
            c = E+(T-E)*t; q = V[(np.abs(V[:, 0]-sg*c[0]) < 0.03) & (np.abs(V[:, 1]-c[1]) < 0.012)]
            if len(q): m = max(m, q[:, 2].max()-0.012*(2-t)-c[2]) if abs(c[0]) < np.abs(V[(np.abs(V[:, 1]-c[1]) < 0.012) & (np.abs(V[:, 0]) < 0.25), 0]).max()+0.02 else m
    return max(0, m)
def kbd_pose(s, z):
    """Колено и таз разгибаются вместе; гиря висит на прямых руках."""
    P = _kbd_trunk(s); k = KBD_K[0]+(KBD_K[1]-KBD_K[0])*s; D2 = _la**2+_lb**2-2*_la*_lb*np.cos(k); vx = KBD_V0[0]+(KBD_V1[0]-KBD_V0[0])*s; vz = KBD_V0[2]+(KBD_V1[2]-KBD_V0[2])*s
    P['hips'] = (0, 0.7+0.2*s, 0)
    for _ in range(2): o, A = _kbd_leg(P); h = A+np.array([vx, np.sqrt(D2-vx*vx-vz*vz), vz])-o; P['hips'] = (0, h[1], h[2])
    S = np.array(P['hips'])+mid_shoulder_rel(P); L = REACH*(0.985-0.007*min(1, 2*s)); dx = 0.17-KBD_HALF
    return P, np.array([0, S[1]-np.sqrt(L*L-dx*dx-(S[2]-z)**2), z])
KBD_S = np.linspace(0, 1, 21); KBD_Z = np.linspace(0.01, 0.17, 21)
for _ in range(14):                                                   # гиря идёт вплотную к телу, но не сквозь него
    nd = []
    for s_, z_ in zip(KBD_S, KBD_Z):
        P_, b_ = kbd_pose(s_, z_); V_ = skin(body_W(P_), R_LEGS | R_TRUNK); c_ = b_-np.array([0, KB_D, 0]); d_ = V_-c_; r_ = np.linalg.norm(d_, axis=1); i_ = r_.argmin(); hh_ = V_-b_; hh_ = hh_[(np.abs(hh_[:, 0]) < 0.095) & (hh_[:, 1] < 0.08) & (hh_[:, 1] > -0.10) & (np.abs(hh_[:, 2]) < 0.12)]; nd.append(max(_kbd_arm(P_, V_, b_), max(0, KB_R+0.020-r_[i_])*1.2 if d_[i_, 2] < 0.05 or s_ > 0.3 else 0, (hh_[:, 2].max()+0.040 if len(hh_) and s_ > 0.15 else 0)))
    KBD_Z = np.maximum(KBD_Z+np.array(nd), 0)
    if max(nd) < 5e-4: break
_g = np.array([1, 3, 5, 6, 5, 3, 1])/24.; KBD_Z = np.maximum(KBD_Z, np.convolve(np.pad(KBD_Z, 3, 'edge'), _g, 'valid')); KBD_Z = np.convolve(np.pad(KBD_Z, 3, 'edge'), _g, 'valid'); print('  kettlebell dl z', KBD_Z[::4].round(3)); WARN.clear()
def kbd_fn(P):
    s = P['s']; Q, b_ = kbd_pose(s, float(np.interp(s, KBD_S, KBD_Z))); P.update(Q)
    for k, sg in (('L', 1), ('R', -1)):
        P['grip'+k] = b_+np.array([sg*KBD_HALF, 0, 0]); P['elbow'+k] = np.array([sg*(0.5+0.5*min(1, 2*s)), 0, -1.0+1.25*min(1, 2*s)]); P['palm'+k] = np.array([0, 0, -1.0]); P['axis'+k] = np.array([1.0, 0, 0])
    return P
def kb_track(clip, N):
    G = grips(clip, N); return [(KB, 'show', None), (KB, 'translation', [(g['gl']+g['gr'])/2 for g in G]), (KB, 'rotation', [np.array([0, 0, 0, 1.0])]*N)]
animate('kettlebell_deadlift', [(0, dict(s=0)), (1.05, dict(s=1)), (1.13, dict(s=1)), (2.2, dict(s=0)), (2.27, dict(s=0))], props_fn=kb_track, grip=True, fn=kbd_fn)

# ---------------- тяга штанги в наклоне ----------------
def elbow_plane(S, G, F_, f0, sg, la=None):
    """Направление локтя, при котором он идёт на расстоянии f0 от плоскости спины (F_ — вперёд от груди), наружу от корпуса."""
    la = la or LIMB[('Left', 'arm')]['la']; lb = REACH-la; d = G-S; L = min(np.linalg.norm(d), (la+lb)*0.9995); u = nz(d); ca = np.clip((la*la+L*L-lb*lb)/(2*la*L), -1, 1); C = S+u*la*ca; rr = la*np.sqrt(1-ca*ca)
    e1 = nz(np.cross(u, F_)); e2 = np.cross(u, e1); A, B = e1@F_, e2@F_; t0 = np.arctan2(B, A); dt = np.arccos(np.clip((f0-(C-S)@F_)/(rr*np.hypot(A, B)+1e-9), -1, 1))
    D = [np.cos(t)*e1+np.sin(t)*e2 for t in (t0-dt, t0+dt)]; Ud = np.cross(F_, [1.0, 0, 0]); Ud = Ud*np.sign(Ud[1]+Ud[2]*0.5)
    return max(D, key=lambda q: sg*q[0]-1.0*(q@Ud))          # из двух положений — локоть наружу и вниз вдоль корпуса
def elbow_side(S, G, F_, x):
    """Направление локтя, при котором он идёт на расстоянии x от середины тела (рядом с корпусом), назад от груди."""
    la = LIMB[('Left', 'arm')]['la']; lb = REACH-la; d = G-S; L = min(np.linalg.norm(d), (la+lb)*0.9995); u = nz(d); ca = np.clip((la*la+L*L-lb*lb)/(2*la*L), -1, 1); C = S+u*la*ca; rr = la*np.sqrt(1-ca*ca)
    e1 = nz(np.cross(u, [1.0, 0, 0])); e2 = np.cross(u, e1); A, B = e1[0], e2[0]; t0 = np.arctan2(B, A); dt = np.arccos(np.clip((x-C[0])/(rr*np.hypot(A, B)+1e-9), -1, 1))
    return min([np.cos(t)*e1+np.sin(t)*e2 for t in (t0-dt, t0+dt)], key=lambda q: q@F_)
ROW_G = 0.24
def row_body(s):
    P = dict(footL=(0.17, 0.05), footR=(-0.17, 0.05), toe=10, kneeout=6, pelvis=(56-2.5*s, 0, 0), spine=(7-1.5*s, 0, 0), neck=-26+2*s, head=-10, hips=(0, 0.8, -0.285+0.008*s))
    P['spine'] = (7-1.5*s, ROW_TURN, 0); P['hips'] = hips_for_knee(P, 'Left', 146+3*s); return P
ROW_TURN = 0.0; _W = body_W(row_body(0)); ROW_TURN = (_W('RightArm')[1, 3]-_W('LeftArm')[1, 3])*216          # плечи на одной высоте
def row_bar(s):
    """Гриф: внизу висит под плечами у голеней, вверх идёт вдоль бёдер и касается низа живота."""
    P = row_body(s); W = body_W(P); H = W('Hips')[:3, 3]; U_ = nz(W('Neck')[:3, 3]-H); F_ = nz(np.cross([1, 0, 0], U_)); S = (W('LeftArm')[:3, 3]+W('RightArm')[:3, 3])/2
    lo = np.array([0, S[1]-np.sqrt((REACH*0.985)**2-(ROW_G-0.175)**2), S[2]-0.005]); V = skin(W, R_TRUNK | R_LEGS); p = H+U_*0.095
    hi = p+F_*(touch(V, p, F_, 0.16)+0.024); hi[0] = 0; b = lo+(hi-lo)*s
    b[2] += max(0, touch(skin(W, R_LEGS), b, (0, 0, 1), 0.27)+0.010); return b
ROW_S = np.linspace(0, 1, 25); ROW_B = np.array([row_bar(s_) for s_ in ROW_S]); _z = ROW_B[:, 2]; _g = np.array([1, 3, 5, 6, 5, 3, 1])/24.; _z = np.maximum(_z, np.convolve(np.pad(_z, 3, 'edge'), _g, 'valid')); ROW_B[:, 2] = np.convolve(np.pad(_z, 3, 'edge'), _g, 'valid'); ROW_B[-1] = row_bar(1.0)
print('  barbell row bar y', ROW_B[::6, 1].round(2), 'z', ROW_B[::6, 2].round(3)); WARN.clear()
ROW_POLE = None; ROW_EX = 0.080                                 # локти вверху: у боков, предплечья параллельны
def row_fn(P):
    s = P['s']; P.update(row_body(s)); W = body_W(P); H = W('Hips')[:3, 3]; U_ = nz(W('Neck')[:3, 3]-H); F_ = nz(np.cross([1, 0, 0], U_)); b = np.array([np.interp(s, ROW_S, ROW_B[:, i]) for i in range(3)])
    for k, sd, sg in (('L', 'Left', 1), ('R', 'Right', -1)):
        S = W(sd+'Arm')[:3, 3]; P['grip'+k] = b+np.array([sg*ROW_G, 0, 0])
        P['elbow'+k] = ROW_POLE(s)[0 if k == 'L' else 1] if ROW_POLE else elbow_side(S, P['grip'+k], F_, sg*(abs(S[0])*(1-s)+(abs(S[0])+ROW_EX)*s+0.035*(1-s)))      # локти вдоль корпуса, вверху — у линии спины
        P['palm'+k] = np.array([0, 0, -1.0]); P['axis'+k] = np.array([1.0, 0, 0])
    return P
ROW_POLE = smooth_poles(lambda q: [row_fn(dict(s=q))['elbow'+k] for k in 'LR'])
animate('barbell_row', [(0, dict(s=0)), (0.35, dict(s=0)), (1.0, dict(s=1)), (1.25, dict(s=1)), (2.25, dict(s=0))],
        props_fn=bar_track, grip=True, fn=row_fn)

# ---------------- подъёмы на бицепс ----------------
_oX2 = _oX                                                             # половина ширины плеч (суставы)
def sm(x, a, b): x = float(np.clip((x-a)/(b-a), 0, 1)); return x*x*(3-2*x)
def curl_fk(P, k, A, B, out=5, inx=0.0):
    """Рука в плоскости «вперёд»: A — плечо вперёд от вертикали, B — предплечье вперёд от вертикали (0 — вниз, 180 — вверх), out — плечо чуть наружу."""
    sg = 1 if k == 'L' else -1; a, b, o = np.radians([A, B, out])
    return arm_fk(P, k, (sg*np.sin(o), -np.cos(a)*np.cos(o), np.sin(a)*np.cos(o)), (sg*inx, -np.cos(b), np.sin(b)))
def fist_at(P):
    n = len(WARN); tw = dict(TW_PREV); TW_PREV.clear(); c, _ = solve(P); W = rig.world(c, 0); TW_PREV.clear(); TW_PREV.update(tw); del WARN[n:]
    return W, (np.mean([W('LeftHand'+g)[:3, 3] for g in GRIP], 0)+np.mean([W('RightHand'+g)[:3, 3] for g in GRIP], 0))/2
def curl_body(kneeang=172, **kw):
    P = dict(footL=(0.155, 0.06), footR=(-0.155, 0.06), toe=11, kneeout=2, hips=(0, 0.9, 0), pelvis=(1, 0, 0), spine=(0, 0, 0), neck=-1, head=-1); P.update(kw); P['hips'] = hips_for_knee(P, 'Left', kneeang); return P
CB_X = _oX+0.020                                                       # хват на ширине плеч
def cb_arms(P, A, B):
    for k, sg in (('L', 1), ('R', -1)):
        S = shoulder(P, 'Left' if k == 'L' else 'Right'); lb = LIMB[('Left', 'arm')]['lb']; la = LIMB[('Left', 'arm')]['la']; ex = abs(S[0])+la*np.sin(np.radians(5))
        curl_fk(P, k, A, B, 5, (CB_X-ex)/lb); b = np.radians(B)
        P['axis'+k] = np.array([1.0, 0, 0]); P['palm'+k] = np.array([0, np.sin(b), np.cos(b)])                      # хват снизу
    return P
for CB_A0 in np.arange(4, 20, 0.5):                                    # внизу руки почти прямые, гриф в 1 см перед бёдрами
    _P = cb_arms(curl_body(), CB_A0, CB_A0+11); _W, _f = fist_at(_P)
    if touch(skin(_W, R_TRUNK | R_LEGS), _f, (0, 0, 1), 0.30) < -0.010: break
print('  barbell curl: start arm angle %.1f' % CB_A0)
CB_A1, CB_B1 = 15, 143                                                 # вверху гриф у верха груди, локоть лишь чуть впереди
def barbell_curl_fn(P):
    s = P['s']; P.update(curl_body()); A = CB_A0+(CB_A1-CB_A0)*sm(s, 0.45, 1.0); return cb_arms(P, A, CB_A0+11+(CB_B1-CB_A0-11)*s)
animate('barbell_curl', [(0, dict(s=0)), (0.35, dict(s=0)), (1.5, dict(s=1)), (1.7, dict(s=1)), (3.3, dict(s=0))],
        props_fn=sbar_track, fn=barbell_curl_fn)

ALT_T = 5.4
def alt_body(P, w, t):
    """Естественная стойка: вес чуть переносится, корпус не раскачивается."""
    P.update(curl_body(167, footL=(0.165, 0.065), footR=(-0.165, 0.055), hips=(0.005*w, 0.9, 0), pelvis=(1.5, 1.2*w, -0.5*w), spine=(1+0.6*np.sin(4*np.pi*t/ALT_T), -1.5*w, 0.4*w), neck=-2, head=-2)); return P
def rest_out(pts):
    """Опущенная рука: гантель висит рядом с бедром. Ищем самое естественное положение (рука ближе к телу, кисть чуть развёрнута), при котором гантель не входит в бедро."""
    best = None
    for A in (6, 9, 12):
        for y in (0, 10, 20, 30):
            for o in np.arange(5, 26, 0.5):
                cost = o+0.35*(A-6)+0.10*y
                if best and cost >= best[0]: break
                ok = True
                for q0 in (0, 0.10, 0.18, 0.26):                         # висит и в начале подъёма, пока гантель проходит мимо бедра
                    P = alt_body({}, 0, 0); y_ = np.radians(y*(1-sm(q0, 0.18, 0.55)))
                    for k, sg in (('L', 1), ('R', -1)): curl_fk(P, k, A, A+9+130*q0, o, 0.55*np.sin(np.radians(o))); P['palm'+k] = np.array([-sg*np.cos(y_), 0, -np.sin(y_)])
                    W, _ = fist_at(P); V, nn = skin_n(W, R_THIGH); t = cKDTree(V)
                    for sd, sg in (('Left', 1), ('Right', -1)):
                        q = np.r_[skin(W, R_HAND[sd]), pts@qmat(look(hax(W(sd+'Hand'), sd))).T+np.mean([W(sd+'Hand'+g)[:3, 3] for g in GRIP], 0)]
                        if min(inside(t, nn, q), outside_x(V, q, sg)) > -0.006: ok = False; break
                    if not ok: break
                if ok: best = (cost, A, y, o); break
    print('  resting dumbbells: arm out %.1f°, forward %.0f°, hand turned %.0f°' % (best[3], best[1], best[2])); return best[1:]
HM_R, DC_R = rest_out(HDB_PTS), rest_out(MDB_PTS)
DC_FWD = 26                                                            # подъём гантелей: вверху локоть слегка выходит вперёд
def alt_arm(P, k, q, rest, A1, B1, inx, a0=0.45):
    """Рука от висящей (rest) до верхней точки; возвращает угол предплечья и остаточный разворот кисти."""
    A0, y, o = rest; m = sm(q, 0.26, 0.80); B = A0+9+(B1-A0-9)*q; curl_fk(P, k, A0+(A1-A0)*sm(q, a0, 1), B, o+(5-o)*m, 0.55*np.sin(np.radians(o))*(1-m)+inx*m); return B, np.radians(y*(1-sm(q, 0.18, 0.55)))
def hammer_fn(P):
    a, b = P['a'], P['b']; alt_body(P, a-b, P.get('t', 0))
    for k, q, sg in (('L', a, 1), ('R', b, -1)):
        _, y = alt_arm(P, k, q, HM_R, 13, 144, -0.03); P['palm'+k] = np.array([-sg*np.cos(y), 0, -np.sin(y)])      # ладони друг к другу
    return P
ALT_KEYS = [(0, dict(a=0, b=0)), (0.3, dict(a=0, b=0)), (1.45, dict(a=1, b=0)), (1.65, dict(a=1, b=0)), (3.0, dict(a=0, b=0)),
            (3.3, dict(a=0, b=0)), (4.45, dict(a=0, b=1)), (4.65, dict(a=0, b=1)), (6.0, dict(a=0, b=0))]
animate('hammer_curl', ALT_KEYS, props_fn=lambda c, N: dumbbell_track(c, N, DBH), fn=hammer_fn, clear=lambda c, N: clear_hands(c, N, dumbbells=True, pts=HDB_PTS))
def dbcurl_fn(P):
    a, b = P['a'], P['b']; alt_body(P, a-b, P.get('t', 0))
    for k, q, sg in (('L', a, 1), ('R', b, -1)):
        B, y = alt_arm(P, k, q, DC_R, DC_FWD, 146, 0.0, 0.30); c = np.radians(B); h = -y+np.radians(86)*sm(q, 0.14, 0.62)       # ладонь разворачивается вверх в первой половине подъёма
        P['palm'+k] = np.cos(h)*np.array([-sg*1.0, 0, 0])+np.sin(h)*np.array([0, np.sin(c), np.cos(c)])
    return P
animate('dumbbell_curl', ALT_KEYS, props_fn=lambda c, N: dumbbell_track(c, N, MDB), fn=dbcurl_fn, clear='mid')

# ================= партия 3: упражнения с горизонтальной скамьёй =================
FB_TOP = 0.44                                                   # верх подушки скамьи
def flat_bench_mesh():
    pad, fr, rub, acc = Geo(), Geo(), Geo(), Geo()
    L = 1.20
    rbox(pad, [0, FB_TOP-0.035, 0], (0.28, 0.07, L), 0.028)
    rbox(fr, [0, FB_TOP-0.08, 0], (0.24, 0.02, L-0.06), 0.004)
    by = 0.30
    rtube(fr, [0, by, -L/2+0.08], [0, by, L/2-0.08], 0.07, 0.08)              # продольная балка
    rtube(fr, [0, by+0.04, -0.3], [0, FB_TOP-0.09, -0.3], 0.05, 0.03, up=(0, 0, 1))
    rtube(fr, [0, by+0.04, 0.3], [0, FB_TOP-0.09, 0.3], 0.05, 0.03, up=(0, 0, 1))
    for z, w in ((-L/2+0.12, 0.50), (L/2-0.12, 0.46)):
        rtube(fr, [0, 0.07, z], [0, by, z], 0.06, 0.06, up=(0, 0, 1))         # стойка
        tube(fr, [-w/2, 0.045, z], [w/2, 0.045, z], 0.035)                     # опора
        for sg in (-1, 1):
            rbox(rub, [sg*(w/2-0.02), 0.012, z], (0.06, 0.024, 0.075), 0.01)
            tube(rub, [sg*(w/2+0.004), 0.045, z], [sg*(w/2+0.02), 0.045, z], 0.037)
    rub.cyl([0, 0.05, L/2-0.02], [1, 0, 0], 0.045, 0.06)                     # колесо для перемещения
    for sg in (-1, 1): rbox(acc, [sg*0.0362, by, 0], (0.004, 0.012, L-0.30), 0.002)
    return add_mesh([(M_PAD, pad), (M_STEEL, fr), (M_RUBBER, rub), (M_ACCENT, acc)])
FB_MESH = flat_bench_mesh()
def flat_bench(name, x=0.0, z=0.0, across=False):
    i = add_node(name, FB_MESH, (x, 0, z))
    if across: dst.nodes[i].rotation = [0.0, float(np.sqrt(.5)), 0.0, float(np.sqrt(.5))]
    return i

def ez_bar():
    """Короткий гриф с небольшими блинами (для разгибаний лёжа). Ось X, центр — середина грифа."""
    ch, kn, hb, rub, ac, lk = (Geo() for _ in range(6)); ch.cyl([0, 0, 0], [1, 0, 0], 0.0135, 0.95, seg=24)
    for sg in (-1, 1):
        kn.cyl([sg*0.17, 0, 0], [1, 0, 0], 0.0139, 0.24, seg=24)
        S = [(0.462, 0.0135), (0.462, 0.028), (0.465, 0.031), (0.482, 0.031), (0.485, 0.024), (0.626, 0.024), (0.630, 0.020), (0.630, 0.0)]; lathe(ch, 0, S if sg > 0 else [(-x, q) for x, q in S[::-1]], seg=32)
        bumper((rub, hb, ac), sg*0.5075, 0.034, 0.115, 0.0245, faces=(-sg,)); bumper((rub, hb, ac), sg*0.5415, 0.028, 0.095, 0.0245, faces=(sg,))
        lathe(lk, sg*0.572, [(-0.011, 0.0245), (-0.011, 0.034), (-0.008, 0.037), (0.008, 0.037), (0.011, 0.034), (0.011, 0.0245)], seg=32); lathe(ac, sg*0.572, [(-0.003, 0.0374), (0.003, 0.0374)], seg=32)
    return add_node('EZBar', add_mesh([(mid['Chrome'], ch), (M_KNURL, kn), (M_HUB, hb), (M_BUMP, rub), (M_ACCENT, ac), (M_LOCK, lk)]))
EZB = ez_bar()
def ez_track(clip, N):
    t = []; r = []
    for g in grips(clip, N): t.append((g['gl']+g['gr'])/2); r.append(look(g['gl']-g['gr']))
    return [(EZB, 'show', None), (EZB, 'translation', t), (EZB, 'rotation', fix_sign(r))]

# ---------------- лёжа на скамье: база ----------------
R_HIPS = region('Hips', 'UpLeg'); R_BACK = region('Spine1', 'Spine2', 'LeftShoulder', 'RightShoulder'); R_HEAD = region('Head')
def lie_fit(P, top, half=0.13, sink=0.005):
    """Таз, лопатки и затылок лежат на подушке высотой top (по коже): подбираем высоту таза, наклон корпуса и шеи."""
    P = dict(P); low = lambda W, sel: skin(W, sel)
    for _ in range(10):
        W = body_W(P); q = [skin(W, r) for r in (R_HIPS, R_BACK)]; q = [v[(np.abs(v[:, 0]) < half) & (v[:, 2] < 0.12)] for v in q]; i = [v[:, 1].argmin() for v in q]; y = [v[j, 1] for v, j in zip(q, i)]; z = [v[j, 2] for v, j in zip(q, i)]
        P['pelvis'] = (P['pelvis'][0]-0.7*np.degrees((y[1]-y[0])/max(0.2, abs(z[1]-z[0]))), 0, 0); P['hips'] = (0, P['hips'][1]+top-sink-(y[0]+y[1])/2, 0)
    for nk in np.arange(-8, 40, 1.0):
        P['neck'] = float(nk)
        if skin(body_W(P), R_HEAD)[:, 1].min() >= top-0.001: break
    W = body_W(P); print('  lying: hips y %.3f pitch %.1f neck %.0f, lowest hips/back/head above pad %s mm' % (P['hips'][1], P['pelvis'][0], P['neck'], [round(float(skin(W, r)[:, 1].min()-top)*1000) for r in (R_HIPS, R_BACK, R_HEAD)])); return P
SUP = lie_fit(dict(live=0.3, hips=(0, FB_TOP+0.12, 0), pelvis=(-90, 0, 0), spine=(-3, 0, 0), neck=4, head=0,
           footL=(0.27, 0.56), footR=(-0.27, 0.56), toe=14, kneeout=10), FB_TOP)
FB_SUP = flat_bench('FlatBench', z=-0.33)

# ---------------- разведение гантелей лёжа ----------------
def fly_fn(P):
    s = P['s']; P.update(SUP)
    for k, sd, sg in (('L', 'Left', 1), ('R', 'Right', -1)):
        S = shoulder(P, sd)
        a = np.radians(-9+66*s)                                   # от «над грудью»; внизу локти на уровне плеч
        r = REACH*(0.96-0.07*s)                                    # локти мягко согнуты, внизу — сильнее
        P['grip'+k] = S+r*np.array([sg*np.sin(a), np.cos(a), 0.0])+np.array([0, 0.0, 0.05])
        P['elbow'+k] = nz(lerp((sg*1.0, 0.1, 0.1), (sg*0.15, -1.0, 0.15), s))
        P['palm'+k] = nz(np.array([-sg*np.cos(a), np.sin(a), 0.0])); P['axis'+k] = np.array([0, 0, 1.0])
    return P
animate('dumbbell_fly', [(0, dict(s=0)), (0.35, dict(s=0)), (1.5, dict(s=1)), (1.7, dict(s=1)), (2.8, dict(s=0))],
        props_fn=lambda c, N: [(FB_SUP, 'show', None)]+dumbbell_track(c, N, up=1), grip=True, fn=fly_fn)

# ---------------- жим штанги лёжа ----------------
BP = lie_fit(dict(hips=(0, FB_TOP+0.12, 0), pelvis=(-90, 0, 0), spine=(-15, 0, 0), neck=4, head=0, retract=6, live=0.3,
                  footL=(0.31, 0.50), footR=(-0.31, 0.50), toe=16, kneeout=12), FB_TOP)
BP_FL = 32; BP_DROP = 0.135                                        # плечо ~30° к корпусу; локоть не ниже плеча больше чем на 13,5 см
def _bp_setup():
    """Нижняя точка: гриф у середины груди, локти близко к корпусу и примерно на уровне скамьи; верхняя — гриф над плечами на прямых руках."""
    W = body_W(BP); V = skin(W, R_TRUNK); S = (W('LeftArm')[:3, 3]+W('RightArm')[:3, 3]*[-1, 1, 1])/2; la = LIMB[('Left', 'arm')]['la']; lf = REACH-la; fl = np.radians(BP_FL); dx, dz = 0.29*lf, 0.24*lf; vy = np.sqrt(lf*lf-dx*dx-dz*dz)
    for gap in np.arange(0.006, 0.0461, 0.004):                        # если руки длинные — гриф останавливается чуть выше груди
        D = 0.12
        for _ in range(40):
            h = np.sqrt(la*la-D*D); z = S[2]+h*np.cos(fl)-dz; y = 0.80+touch(V, [0, 0.80, z], (0, 1, 0), 0.20)+0.002+gap; D = 0.5*D+0.5*np.clip(S[1]-(y-vy), 0, 0.2)
        if D <= BP_DROP: break
    half = S[0]+h*np.sin(fl)+dx; top = np.array([0, S[1]+np.sqrt((REACH*0.985)**2-(half-S[0])**2), S[2]+0.02])
    print('  bench press: grip half %.3f, bar low y %.3f z %.3f gap %.3f, top y %.3f z %.3f, elbow drop %.3f y %.3f' % (half, y, z, gap, top[1], top[2], D, S[1]-D)); return half, np.array([0, y, z]), top, np.array([h*np.sin(fl), -D, h*np.cos(fl)])
BP_H, BP_LOW, BP_TOP, BP_E = _bp_setup()
def press_bench():
    """Скамья со стойками: профильная сталь, ложементы с резиной, оранжевые акценты и крылья логотипа на поперечине."""
    pad, fr, rub, acc, hol = Geo(), Geo(), Geo(), Geo(), Geo(); L = 1.22; zc = -0.33; RX = 0.545; RZ = -0.80; HY = BP_TOP[1]-0.055; TOPY = HY+0.17
    rbox(pad, [0, FB_TOP-0.035, zc], (0.29, 0.07, L), 0.028)
    rbox(fr, [0, FB_TOP-0.08, zc], (0.25, 0.02, L-0.06), 0.004)
    by = 0.30; zf = zc+L/2-0.16
    rtube(fr, [0, by, RZ+0.02], [0, by, zf+0.05], 0.07, 0.08)                                 # продольная балка до задней поперечины
    for z in (zc-0.28, zc+0.28): rtube(fr, [0, by+0.03, z], [0, FB_TOP-0.09, z], 0.05, 0.05, up=(0, 0, 1))
    rtube(fr, [0, 0.07, zf], [0, by, zf], 0.06, 0.06, up=(0, 0, 1)); tube(fr, [-0.23, 0.045, zf], [0.23, 0.045, zf], 0.035)
    for sg in (-1, 1):
        rbox(rub, [sg*0.21, 0.012, zf], (0.06, 0.024, 0.075), 0.01); tube(rub, [sg*0.234, 0.045, zf], [sg*0.25, 0.045, zf], 0.037)
        rbox(acc, [sg*0.0362, by, zc+0.02], (0.004, 0.012, L-0.34), 0.002)
        x = sg*RX
        rtube(fr, [x, 0.05, RZ], [x, TOPY, RZ], 0.06, 0.06, up=(0, 0, 1))                    # стойка
        rbox(rub, [x, TOPY+0.004, RZ], (0.066, 0.016, 0.066), 0.006, n=3)
        rtube(fr, [x, 0.045, RZ-0.30], [x, 0.045, RZ+0.34], 0.07, 0.06)                     # опора
        for z in (RZ-0.30, RZ+0.34): rbox(rub, [x, 0.030, z], (0.084, 0.060, 0.05), 0.012, n=3)
        rtube(fr, [x, 0.07, RZ-0.25], [x, 0.46, RZ-0.02], 0.045, 0.045, up=(1, 0, 0))        # укосина
        rbox(acc, [x+sg*0.0315, 0.80, RZ], (0.004, 0.34, 0.030), 0.002, n=2)
        for i in range(9): hol.cyl([x, 0.52+i*0.075, RZ+0.0302], [0, 0, 1], 0.009, 0.0012, seg=14)     # отверстия регулировки
        # ложемент: пластина на стойке, полка с резиной и бортик
        rbox(fr, [x, HY-0.035, RZ+0.036], (0.074, 0.15, 0.014), 0.005, n=3)
        rbox(fr, [x, HY-BAR_R-0.024, RZ+0.085], (0.060, 0.022, 0.110), 0.005, n=3)
        rbox(rub, [x, HY-BAR_R-0.008, RZ+0.080], (0.056, 0.012, 0.075), 0.004, n=3)
        rbox(fr, [x, HY-0.002, RZ+0.134], (0.060, 0.068, 0.014), 0.005, n=3)
        rbox(acc, [x, HY+0.036, RZ+0.134], (0.060, 0.010, 0.0145), 0.004, n=3)
        tube(acc, [x+sg*0.036, HY-0.080, RZ], [x+sg*0.058, HY-0.080, RZ], 0.014)              # фиксатор ложемента
    rtube(fr, [-RX, by, RZ], [RX, by, RZ], 0.06, 0.08, up=(0, 1, 0))                          # нижняя поперечина
    PY = HY-0.16; rbox(fr, [0, PY, RZ], (2*RX-0.05, 0.13, 0.024), 0.006, n=3)                 # верхняя пластина с логотипом
    for sd_ in (1, -1):
        rbox(acc, [0, PY-0.052, RZ+sd_*0.0122], (2*RX-0.12, 0.005, 0.002), 0.001, n=2)
        wings(acc, [0, PY+0.008, RZ+sd_*0.0130], 0.115, (sd_, 0, 0), (0, 1, 0))
    return add_node('PressBench', add_mesh([(M_PAD, pad), (M_STEEL, fr), (M_RUBBER, rub), (M_ACCENT, acc), (M_DARK, hol)]))
PBENCH = press_bench()
def bench_fn(P):
    s = P['s']; P.update(BP); b = BP_TOP+(BP_LOW-BP_TOP)*s; b = b+np.array([0, 0, 0.012*np.sin(np.pi*s)])
    for k, sg in (('L', 1), ('R', -1)):
        P['grip'+k] = b+np.array([sg*BP_H, 0, 0]); P['axis'+k] = np.array([1.0, 0, 0]); P['palm'+k] = np.array([0, 0, 1.0]); P['wrist'+k] = -8
        P['elbow'+k] = nz(BP_E*[sg, 1, 1])
    return P
animate('bench_press', [(0, dict(s=0)), (0.35, dict(s=0)), (1.75, dict(s=1)), (1.95, dict(s=1)), (3.15, dict(s=0))],
        props_fn=lambda c, N: [(PBENCH, 'show', None)]+bar_track(c, N), grip=True, fn=bench_fn)

# ---------------- отжимания ----------------
MW_T = 0.012; MW_Z = 0.02
def wide_mat():
    """Коврик для отжиманий: шире обычного, оранжевая линия по краю и крылья у рук."""
    g_, ln = Geo(), Geo(); W_, L_ = 0.76, 1.90; rbox(g_, [0, MW_T/2, MW_Z], (W_, MW_T, L_), 0.006, n=4); y = MW_T+0.0004
    for sg in (-1, 1):
        rbox(ln, [sg*(W_/2-0.035), y, MW_Z], (0.007, 0.0012, L_-0.07), 0.0005, n=2); rbox(ln, [0, y, MW_Z+sg*(L_/2-0.035)], (W_-0.063, 0.0012, 0.007), 0.0005, n=2)
    wings(ln, [0, MW_T+0.0009, MW_Z+L_/2-0.115], 0.13, (1, 0, 0), (0, 0, -1))
    return add_node('MatWide', add_mesh([(mid['MatRub'], g_), (M_ACCENT, ln)]))
mid['MatRub'] = mat('Mat wide', (0.035, 0.036, 0.04), 0.0, 0.85)
MATW = wide_mat()
PU_HX = 0.245; PU_BZ = -0.80                                        # кисти чуть шире плеч; подушечки стоп
def pu_body(phi):
    """Прямой корпус от пяток до плеч под углом phi к полу (голова вперёд, +Z)."""
    P = dict(live=0.4, pelvis=(90-phi, 0, 0), spine=(0, 0, 0), neck=-9, head=-4, hips=(0, 0, 0), toe=0, kneeL=(0, -1, 0.15), kneeR=(0, -1, 0.15))
    for k, sg in (('L', 1), ('R', -1)): P['foot'+k] = (sg*0.10, PU_BZ, PU_HEEL-phi, MW_T)
    W = body_W(P); hj = (W('LeftUpLeg')[:3, 3]+W('RightUpLeg')[:3, 3])/2; Df = Rx(PU_HEEL-phi); an = np.array([0, BALL_Y+MW_T, PU_BZ])-(Df@((RP['LeftToeBase']-RP['LeftFoot'])*[0, 1, 1])); a = np.radians(phi+PU_LEG); LL = LIMB[('Left', 'leg')]['la']+LIMB[('Left', 'leg')]['lb']
    P['hips'] = an+LL*0.996*np.array([0, np.sin(a), np.cos(a)])-hj; return P
PU_HEEL = 76; PU_LEG = 0.0
def _pu_solve(f, lo, hi):
    for _ in range(26):
        m = (lo+hi)/2
        if f(m) > 0: hi = m
        else: lo = m
    return (lo+hi)/2
_sh = lambda P: (shoulder(P, 'Left')+shoulder(P, 'Right'))/2
PU_WY = MW_T+0.022
def _pu_wrist():
    """Высота запястий, когда ладони лежат на коврике (по коже)."""
    P = pu_body(10.0); z = _sh(P)[2]
    for k, sg in (('L', 1), ('R', -1)): P['hand'+k] = np.array([sg*PU_HX, PU_WY, z]); P['elbow'+k] = nz(np.array([sg*0.80, 0.25, -0.75])); P['palm'+k] = np.array([0, 0, -1.0])
    TW_PREV.clear(); c, _ = solve(P); curl(c, 1, FLAT)
    for sd, sg in (('Left', 1), ('Right', -1)): palm_on_top(c, 1, sd, MW_T, x=sg*PU_HX, d=(sg*0.10, 0, 1.0), sink=0.002)
    W = rig.world(c, 0); return min(W('LeftHand')[1, 3], W('RightHand')[1, 3])
PU_WY = _pu_wrist()
PU_TOP = _pu_solve(lambda p: _sh(pu_body(p))[1]-PU_WY-np.sqrt((ARM_LEN*0.991)**2-(PU_HX-abs(shoulder(pu_body(p), 'Left')[0]))**2), 5, 35)
PU_LOW = _pu_solve(lambda p: skin(body_W(pu_body(p)), R_TRUNK)[:, 1].min()-MW_T-0.045, 0, 20)
PU_WZ = _sh(pu_body(PU_TOP))[2]-0.03
print('  pushup: body angle top %.1f low %.1f, wrist z %.3f' % (PU_TOP, PU_LOW, PU_WZ)); WARN.clear()
def pushup_fn(P):
    s = P['s']; P.update(pu_body(PU_LOW+(PU_TOP-PU_LOW)*s))
    for k, sg in (('L', 1), ('R', -1)): P['hand'+k] = np.array([sg*PU_HX, PU_WY, PU_WZ]); P['elbow'+k] = nz(np.array([sg*0.80, 0.25, -0.75])); P['palm'+k] = np.array([0, 0, -1.0])
    return P
def pu_palms(clip, N):
    for sd, sg in (('Left', 1), ('Right', -1)): palm_on_top(clip, N, sd, MW_T, x=sg*PU_HX, d=(sg*0.10, 0, 1.0), sink=0.002)
animate('pushup', [(0, dict(s=0)), (0.12, dict(s=0)), (1.12, dict(s=1)), (1.24, dict(s=1)), (2.5, dict(s=0))],
        props_fn=lambda c, N: [(MATW, 'show', None)], hand=FLAT, fn=pushup_fn, clear=pu_palms)

# ---------------- французский жим лёжа ----------------
SK_TILT = 13; SK_BEND = 96; SK_X = _oX-0.004                             # плечи неподвижны и чуть наклонены к голове; хват чуть уже плеч
def skull_fn(P):
    s = P['s']; P.update(SUP)
    for k, sg in (('L', 1), ('R', -1)):
        S = shoulder(P, 'Left' if k == 'L' else 'Right'); Lm = LIMB[('Left', 'arm')]; b = np.radians(SK_TILT); u = nz(np.array([-sg*0.06, np.cos(b), -np.sin(b)])); ex = abs(S[0]+Lm['la']*u[0])
        f = np.radians(SK_TILT+7+(SK_BEND-7)*s); arm_fk(P, k, u, (sg*(SK_X-ex)/Lm['lb'], np.cos(f), -np.sin(f)))
        P['axis'+k] = np.array([1.0, 0, 0]); P['palm'+k] = np.array([0, np.sin(f), np.cos(f)]); P['wrist'+k] = 6*s
    return P
animate('skull_crusher', [(0, dict(s=0)), (0.35, dict(s=0)), (1.65, dict(s=1)), (1.85, dict(s=1)), (3.05, dict(s=0))],
        props_fn=lambda c, N: [(FB_SUP, 'show', None)]+ez_track(c, N), fn=skull_fn)

# ---------------- тяга гантели одной рукой с упором в скамью ----------------
def foot_on_bench(ankle, heel, side, yaw):
    """Параметры стопы, у которой голеностоп в точке ankle (стопа подъёмом на скамье, носок назад)."""
    Df = Ry(yaw*(1 if side == 'Left' else -1))@Rx(heel)
    ball = ankle+Df@(RP[side+'ToeBase']-RP[side+'Foot'])
    return (ball[0], ball[2], heel, ball[1]-BALL_Y)
DR_X = 0.14                                                      # скамья под левым коленом и левой рукой
DR_BZ = 0.22; FB_ROW = flat_bench('FlatBenchRow', x=DR_X, z=DR_BZ)
DR_KH, DR_AH = 0.045, 0.010                                    # высота колена и голеностопа над скамьёй (уточняются по коже ниже)
DR_KA = 34                                                       # бедро опорной ноги наклонено назад — таз ниже
def dr_base(th, ka=None):
    P = dict(pelvis=(th, 0, 0), spine=(2, 0, 0), neck=-18, head=-6, toe=6, footR=(-0.21, 0.10), hips=(0, 0, 0))
    P['footL'] = (0.12, -0.3, 160, 0.4)
    W = body_W(P); hj = W('LeftUpLeg')[:3, 3]; la = LIMB[('Left', 'leg')]['la']; lb = LIMB[('Left', 'leg')]['lb']
    knee = np.array([DR_X-0.01, FB_TOP+DR_KH, -0.175]); ka = np.radians(DR_KA if ka is None else ka)
    hy = knee[1]+la*0.995*np.cos(ka)-hj[1]
    P['hips'] = (DR_X-0.01-hj[0], hy, knee[2]-hj[2]+la*0.995*np.sin(ka))
    ank = np.array([knee[0], FB_TOP+DR_AH, knee[2]-np.sqrt(lb**2-(DR_KH-DR_AH)**2)*0.999])
    P['footL'] = foot_on_bench(ank, 92, 'Left', 4); P['kneeL'] = np.array([0, -1.0, 0.25]); P['toefollowL'] = True
    hr = body_W(P)('RightUpLeg')[:3, 3]
    P['footR'] = (hr[0]-0.08, hr[2]+0.12)                          # стоящая нога — под тазом, чуть в сторону
    return P
_sel = R_LEGS & (region('LeftUpLeg', 'LeftLeg')); DR_END = DR_BZ-0.60
for _ in range(8):                                               # колено и голень лежат на подушке: кожа вдавлена на 5 мм
    _V = skin(body_W(dr_base(75)), _sel); _k = _V[(_V[:, 2] > -0.23) & (_V[:, 2] < -0.08)][:, 1].min()-FB_TOP+0.005; _a = _V[(_V[:, 2] > DR_END+0.03) & (_V[:, 2] < DR_END+0.09)][:, 1].min()-FB_TOP+0.005
    DR_KH -= _k; DR_AH -= _k+(_a-_k)*1.6
print('  dumbbell row: knee %.3f ankle %.3f above the pad, left gaps %.4f %.4f' % (DR_KH, DR_AH, _k, _a))
ARM_W = LIMB[('Left', 'arm')]['la']+LIMB[('Left', 'arm')]['lb']           # плечо → запястье
DR_PALM = 0.024 if ARM_W > 0.512 else 0.045                       # запястье над скамьёй, когда ладонь лежит (м / ж; см. печать palm on bench)
print('  arm length %.3f' % ARM_W)
for _th in range(60, 110):                                       # корпус почти параллельно полу, опорная рука прямая
    _W = body_W(dr_base(_th))
    if _W('LeftArm')[1, 3]-(FB_TOP+DR_PALM) <= ARM_W*0.95: break
DR_TH = _th; _S = _W('LeftArm')[:3, 3]; print('  dumbbell row: pelvis pitch', DR_TH, 'shoulder y %.3f hips y %.3f' % (_S[1], _W('Hips')[1, 3]))
DR_TF = 0.30
_W = body_W(dr_base(DR_TH)); _SL = _W('LeftArm')[:3, 3]
_dy = _SL[1]-(FB_TOP+DR_PALM); _dz = np.sqrt(max(0, (ARM_W*0.975)**2-_dy**2-0.02**2))
DR_HAND = np.array([_SL[0]+0.02, FB_TOP+DR_PALM, min(_SL[2]+_dz, DR_BZ+0.6-0.25)])
DR_WRIST = -75
DR_Y0 = DR_HAND[1]+0.985*ARM_W-0.012                               # высота опорного плеча: рука прямая
def dr_pose(s, q0=None):
    """Опорное плечо и колено стоят на месте, корпус поворачивается: рабочее плечо внизу опускается, вверху — чуть выше опорного."""
    want = -0.095+0.125*s; q = np.array([DR_TH-4.0, 0.0, DR_KA, 0.0]) if q0 is None else np.array(q0, float); FR = dr_base(DR_TH)['footR']; hx = body_W(dr_base(DR_TH))('LeftUpLeg')[:3, 3]
    la = LIMB[('Left', 'leg')]['la']*0.995; kn = np.array([DR_X-0.01, FB_TOP+DR_KH, -0.175])
    def f(q):
        P = dr_base(DR_TH, q[2]); P['footR'] = FR; P['pelvis'] = (q[0], 0.22*q[1], 0); P['spine'] = (2, 0.78*q[1], q[3]); a = np.radians(q[2])
        hj = body_W(P)('LeftUpLeg')[:3, 3]; P['hips'] = tuple(np.array(P['hips'], float)+kn+la*np.array([0, np.cos(a), np.sin(a)])-hj)      # бедро поворачивается вокруг неподвижного колена
        W = body_W(P); L, R_ = W('LeftArm')[:3, 3], W('RightArm')[:3, 3]; return P, np.array([L[1]-DR_LS[1], R_[1]-L[1]-want, L[2]-DR_LS[2], L[0]-DR_LS[0]])
    for _ in range(9):
        P, e = f(q)
        if np.abs(e).max() < 2e-4: break
        J = np.stack([f(q+d)[1]-e for d in np.eye(4)], 1); q = q-np.clip(np.linalg.solve(J, e), -8, 8)
    return f(q)[0], q
DR_LS = np.array([0, 0, 0.]); DR_LS = np.array([_SL[0], np.hypot(0, DR_HAND[1]+np.sqrt((ARM_W*0.993)**2-(_SL[2]-DR_HAND[2])**2-(_SL[0]-DR_HAND[0])**2)), _SL[2]])
DR_S = np.linspace(0, 1, 13); DR_Q = []; _q = None
for s_ in DR_S: _q = dr_pose(s_, _q)[1]; DR_Q.append(_q)
DR_Q = np.array(DR_Q); print('  dumbbell row: support shoulder', DR_LS.round(3), 'pitch', DR_Q[::4, 0].round(1), 'turn', DR_Q[::4, 1].round(1), 'thigh', DR_Q[::4, 2].round(1), 'side', DR_Q[::4, 3].round(1)); WARN.clear()
def drow_fn(P):
    s = P['s']; Q, _ = dr_pose(s, [np.interp(s, DR_S, DR_Q[:, i]) for i in (0, 1, 2, 3)]); P.update(Q)
    W = body_W(P); H = W('Hips')[:3, 3]; U_ = nz(W('Spine2')[:3, 3]-H); F_ = nz(np.cross([1, 0, 0], U_)); SR = W('RightArm')[:3, 3]
    P['handL'] = DR_HAND; P['elbowL'] = np.array([0.3, 0, -1.0]); P['palmL'] = np.array([0, -1.0, 0]); P['wristL'] = DR_WRIST      # опорная ладонь неподвижна
    bottom = np.array([SR[0]-0.05, SR[1]-REACH*0.98, SR[2]+0.035]); top = H+U_*0.15+F_*0.265; top[0] = DR_DX
    P['gripR'] = bottom+(top-bottom)*s
    P['elbowR'] = nz(lerp((-0.25, 0.0, -1.0), (-0.22, 0.6, -1.0), s)); P['palmR'] = np.array([1.0, 0, 0]); P['axisR'] = np.array([0, 0, 1.0])
    return P
DR_DX = -0.285
def one_db(clip, N):
    out = dumbbell_track(clip, N, BDB)
    return [x for x in out if x[0] == BDB[1]]
animate('dumbbell_row', [(0, dict(s=0)), (0.3, dict(s=0)), (1.0, dict(s=1)), (1.25, dict(s=1)), (2.3, dict(s=0))],
        props_fn=lambda c, N: [(FB_ROW, 'show', None)]+one_db(c, N), grip=True, hand={'Left': FLAT, 'Right': FIST}, fn=drow_fn, clear=lambda c, N: palm_on_top(c, N, 'Left', FB_TOP, x=DR_X+0.035))

# ---------------- болгарские выпады ----------------
BSS_FX = 0.12
FB_BSS = flat_bench('FlatBenchSplit', x=-0.10, z=-1.06)
BSS_EDGE = -1.06+0.6; BSS_HEEL = 154                              # край скамьи; наклон задней стопы
def bss_body(s, lift):
    P = dict(toe=8, kneeout=4, pelvis=(5+13*s, 0, 0), spine=(3+3*s, 0, 0), neck=-6-8*s, head=-2, hips=(0.02, 0.9, 0.0-0.10*s), footL=(BSS_FX, 0.33), footR=(-0.10, -0.3, 60, 0.3))
    top = hips_for_knee(P, 'Left', 168)[1]; P['hips'] = (0.02, top+(0.53*RP['Hips'][1]/0.9606-top)*s, 0.0-0.10*s)   # вверху передняя нога прямая
    P['footR'] = foot_on_bench(np.array([-0.10, FB_TOP+0.07+lift, -0.43]), BSS_HEEL, 'Right', 8); P['kneeR'] = np.array([0, -1.0, 0.35]); P['toefollowR'] = True
    return P
def bss_gap(s, lift):
    V = skin(body_W(bss_body(s, lift)), R_FOOT['Right']); return V[V[:, 2] < BSS_EDGE-0.01][:, 1].min()-FB_TOP
BSS_S = np.linspace(0, 1, 11); BSS_L = np.zeros(11)               # задняя стопа лежит на подушке (по коже)
for _ in range(4): BSS_L = BSS_L-np.array([bss_gap(s_, l_) for s_, l_ in zip(BSS_S, BSS_L)])-0.003
print('  split squat: rear foot lowered by', (BSS_L[::5]*1000).round(0), 'mm'); WARN.clear()
def bss_fn(P):
    s = P['s']; P.update(bss_body(s, float(np.interp(s, BSS_S, BSS_L))))
    for k, sd, sg in (('L', 'Left', 1), ('R', 'Right', -1)):
        S = shoulder(P, sd)
        P['grip'+k] = S+REACH*0.97*nz(np.array([sg*0.06, -1, 0.03]))
        P['elbow'+k] = np.array([sg*0.2, 0, -1.0]); P['palm'+k] = np.array([-sg*1.0, 0, 0]); P['axis'+k] = np.array([0, 0, 1.0])
    return P
animate('bulgarian_split_squat', [(0, dict(s=0)), (0.35, dict(s=0)), (1.5, dict(s=1)), (1.7, dict(s=1)), (2.8, dict(s=0))],
        props_fn=lambda c, N: [(FB_BSS, 'show', None)]+[(BDB[DB.index(n_)], p_, v_) for n_, p_, v_ in dumbbell_track(c, N)], grip=True, fn=bss_fn, clear='big')

# ---------------- ягодичный мост со штангой (hip thrust) ----------------
HT_ZB = -0.40                                                    # центр скамьи (стоит поперёк)
FB_HT = flat_bench('FlatBenchThrust', z=HT_ZB, across=True)
HT_C = np.array([0, FB_TOP-0.01, HT_ZB+0.14])                    # край скамьи под лопатками
def ht_body(s, feet=None):
    tilt = 38*(1-s)
    P = dict(pelvis=(-(90-tilt)+4*s, 0, 0), spine=(-4*s, 0, 0), neck=12+22*s, head=6, toe=12, kneeout=8, hips=(0, 0, 0))
    P['footL'] = feet or (0.18, 0.6); P['footR'] = (-P['footL'][0], P['footL'][1])
    W = body_W(P); H = W('Hips')[:3, 3]; S2 = W('Spine2')[:3, 3]; U_ = nz(S2-H); F_ = nz(np.cross([1, 0, 0], U_))
    P['hips'] = tuple(HT_C+F_*(0.105+np.interp(s, HT_PS, HT_PUSH))-U_*0.04-(S2-H)); P['_F'] = F_
    return P
# спина лежит на краю скамьи, а не внутри неё: отодвигаем туловище по коже
HT_PS = np.linspace(0, 1, 9); HT_PUSH = np.zeros(9)
for _ in range(10):
    dd_ = []
    for s_ in HT_PS:
        P_ = ht_body(s_); V_ = skin(body_W(P_), R_TRUNK); d_ = np.minimum(FB_TOP-V_[:, 1], HT_ZB+0.14-V_[:, 2]); dd_.append(max(0, d_[V_[:, 2] > HT_ZB-0.14].max()-0.006))
    HT_PUSH = HT_PUSH+np.array(dd_)
HT_PUSH = np.convolve(np.pad(HT_PUSH, 1, 'edge'), [0.25, 0.5, 0.25], 'valid'); print('  hip thrust push', HT_PUSH.round(3))
_P = ht_body(1.0); _W = body_W(_P); _hj = _W('LeftUpLeg')[:3, 3]; _la = LIMB[('Left', 'leg')]['la']
_knee_z = _hj[2]+_la*0.97
HT_FEET = (0.19, _knee_z+0.10)
print('  hip thrust: hips top', np.round(_P['hips'], 3), 'feet z %.2f' % HT_FEET[1])
# гриф лежит в тазобедренном сгибе: подводим его к коже по биссектрисе между животом и бедром
def ht_crease(s):
    P = ht_body(s, HT_FEET); W = body_W(P); hj = (W('LeftUpLeg')[:3, 3]+W('RightUpLeg')[:3, 3])/2; kn = (W('LeftLeg')[:3, 3]+W('RightLeg')[:3, 3])/2
    u = nz((W('Spine1')[:3, 3]-hj)*[0, 1, 1]); l = nz((kn-hj)*[0, 1, 1]); nu = np.cross([1, 0, 0], u); nl = np.cross(l, [1, 0, 0])
    d = nz(nu+nl); d = d if d[1] > 0 else -d
    return hj+d*touch(skin(W, R_LEGS | R_TRUNK), hj*[0, 1, 1], d, 0.30)-np.array(P['hips'])
HT_S = np.linspace(0, 1, 17); HT_BAR = np.array([ht_crease(s_) for s_ in HT_S])
print('  hip thrust bar rel. hips:', HT_BAR[::8].round(3).tolist())
def ht_fn(P):
    s = P['s']; P.update(ht_body(s, HT_FEET)); H = np.array(P['hips'])
    bar = H+np.array([0, np.interp(s, HT_S, HT_BAR[:, 1]), np.interp(s, HT_S, HT_BAR[:, 2])])
    P['_bar'] = bar
    for k, sg in (('L', 1), ('R', -1)):
        P['grip'+k] = bar+np.array([sg*0.34, 0, 0])
        P['elbow'+k] = np.array([sg*1.0, -0.45, 0.35]); P['axis'+k] = np.array([1.0, 0, 0]); P['palm'+k] = np.array([0, -1.0, 0.3])
    return P
_b0 = ht_fn(dict(s=0.0))['_bar']; print('  hip thrust bar bottom y %.3f (plates %.3f)' % (_b0[1], _b0[1]-PLATE_R))
animate('hip_thrust', [(0, dict(s=0)), (0.3, dict(s=0)), (1.1, dict(s=1)), (1.5, dict(s=1)), (2.6, dict(s=0))],
        props_fn=lambda c, N: [(FB_HT, 'show', None)]+bar_track(c, N), grip=True, fn=ht_fn)

# ================= партия 4: блочная стойка, брусья, турник =================
M_IRON2 = mat('Stack iron', (0.03, 0.03, 0.034), 0.5, 0.5)
M_CABLE = mat('Cable', (0.02, 0.02, 0.022), 0.3, 0.5)
def dyn_cyl(name, r, m, seg=10):
    """Цилиндр вдоль X от 0 до 1: анимируется положением начала, поворотом и длиной (scale.x)."""
    g = Geo(); g.cyl([0.5, 0, 0], [1, 0, 0], r, 1.0, seg=seg)
    return add_node(name, add_mesh([(m, g)]))
def stretch(node, A, B):
    t, r, sc = [], [], []
    for a, b in zip(A, B):
        d = np.asarray(b)-np.asarray(a); L = max(np.linalg.norm(d), 1e-4)
        t.append(np.asarray(a, float)); r.append(look(d, (0, 0, 1) if abs(d[1]) > 0.9*L else (0, 1, 0))); sc.append([L, 1, 1])
    return [(node, 'translation', t), (node, 'rotation', fix_sign(r)), (node, 'scale', sc)]

def cable_tower(name, ZT, PY, seat=None):
    """Блочная стойка: центр на z=ZT, блок на высоте PY смотрит к персонажу (к -Z)."""
    fr, acc, rub, st, pad, chr_ = Geo(), Geo(), Geo(), Geo(), Geo(), Geo()
    H = 2.32; zf = ZT-0.20                                              # передняя колонна с кареткой
    rbox(fr, [0, 0.03, ZT], (0.76, 0.06, 0.62), 0.01, n=3)
    for sg in (-1, 1):
        rtube(fr, [sg*0.30, 0.06, ZT+0.14], [sg*0.30, H, ZT+0.14], 0.07, 0.07, up=(0, 0, 1))
        tube(chr_, [sg*0.09, 0.12, ZT+0.10], [sg*0.09, 1.25, ZT+0.10], 0.007)         # направляющие стека
    rtube(fr, [-0.34, H, ZT+0.14], [0.34, H, ZT+0.14], 0.08, 0.08, up=(0, 1, 0))
    rtube(fr, [0, H, ZT+0.14], [0, H, zf], 0.07, 0.07)
    rtube(fr, [0, 0.06, zf], [0, H, zf], 0.07, 0.07, up=(0, 0, 1))
    for i in range(14): rbox(acc, [0, 0.35+i*0.13, zf-0.036], (0.03, 0.012, 0.004), 0.001, n=2)   # отметки высоты
    rbox(fr, [0, PY+0.07, zf-0.035], (0.13, 0.20, 0.07), 0.015)                      # каретка
    rub.cyl([0, PY, zf-0.12], [1, 0, 0], 0.055, 0.035, seg=28)                       # ролик
    rbox(fr, [0, PY, zf-0.095], (0.06, 0.06, 0.08), 0.01)
    for i in range(5): rbox(st, [0, 0.13+i*0.062+0.028, ZT+0.10], (0.30, 0.056, 0.12), 0.008, n=3)
    rbox(rub, [0, 0.07, ZT+0.10], (0.30, 0.03, 0.12), 0.01, n=2)
    tube(chr_, [0, 0.62, ZT+0.10], [0, H-0.03, ZT+0.10], 0.005)
    groups = [(M_STEEL, fr), (M_ACCENT, acc), (M_RUBBER, rub), (M_IRON2, st), (mid['Chrome'], chr_)]
    if seat is not None:
        sz, sy, kz, ky = seat
        rtube(fr, [0, 0.05, ZT-0.25], [0, 0.05, sz-0.05], 0.07, 0.05)
        rtube(fr, [0, 0.05, sz], [0, sy-0.07, sz], 0.07, 0.07, up=(0, 0, 1))
        rbox(pad, [0, sy-0.035, sz], (0.36, 0.07, 0.38), 0.03)
        tube(fr, [-0.32, 0.03, sz], [0.32, 0.03, sz], 0.03)
        rtube(fr, [0, sy-0.07, sz+0.06], [0, ky, kz], 0.06, 0.05, up=(0, 0, 1))
        for sg in (-1, 1): pad.cyl([sg*0.13, ky, kz], [1, 0, 0], 0.055, 0.20, seg=24)
        tube(fr, [-0.03, ky, kz], [0.03, ky, kz], 0.03)
        groups.append((M_PAD, pad))
    node = add_node(name, add_mesh(groups))
    top = Geo()
    for i in range(3): rbox(top, [0, i*0.062, 0], (0.30, 0.056, 0.12), 0.008, n=3)
    top.cyl([0, 0.0, -0.065], [0, 0, 1], 0.012, 0.03)                          # штифт под рабочим весом
    stack = add_node(name+'Stack', add_mesh([(M_IRON2, top)]), (0, 0, 0))
    return dict(node=node, stack=stack, pulley=np.array([0, PY-0.055, zf-0.12]), stack0=np.array([0, 0.13+5*0.062+0.028, ZT+0.10]))
CABLE = dyn_cyl('Cable', 0.0055, M_CABLE)
def cable_props(T, ends):
    """Трос от ролика к рукояти + подъём верхней плиты стека на величину вытянутого троса."""
    P0 = [T['pulley']]*len(ends); L = np.array([np.linalg.norm(e-T['pulley']) for e in ends])
    lift = L-L.min()+0.02
    st = [T['stack0']+np.array([0, l, 0]) for l in lift]
    return [(T['node'], 'show', None), (T['stack'], 'show', None), (T['stack'], 'translation', st)]+stretch(CABLE, P0, ends)

def handle_bar(name, half, bend=0.0):
    g, gr = Geo(), Geo()
    g.cyl([0, 0, 0], [1, 0, 0], 0.013, 2*half-(0.16 if bend else 0))
    if bend:
        for sg in (-1, 1):
            a = np.array([sg*(half-0.08), 0, 0]); b = a+np.array([sg*0.14, -0.06, 0])
            g.cyl((a+b)/2, b-a, 0.013, np.linalg.norm(b-a))
    for sg in (-1, 1): gr.cyl([sg*(half-0.12 if bend else half*0.65), 0, 0], [1, 0, 0], 0.017, 0.12 if bend else half*0.6)
    g.cyl([0, 0.025, 0], [0, 1, 0], 0.012, 0.05); g.cyl([0, 0.055, 0], [0, 0, 1], 0.018, 0.012)
    return add_node(name, add_mesh([(mid['Chrome'], g), (M_RUBBER, gr)]))
def bar_handle_props(node, clip, N, T, up_off=0.0):
    G = grips(clip, N); t, r, ends = [], [], []
    for g in G:
        c = (g['gl']+g['gr'])/2; d = nz(g['gl']-g['gr'])
        toward = nz(T['pulley']-c); upv = toward-np.dot(toward, d)*d
        t.append(c); r.append(look(d, upv)); ends.append(c+nz(upv)*0.06)
    return [(node, 'show', None), (node, 'translation', t), (node, 'rotation', fix_sign(r))]+cable_props(T, ends)

# ---------------- разгибания на блоке (трицепс) ----------------
TPD = cable_tower('CableTowerTPD', 0.78, 2.05)
PDBAR = handle_bar('PushdownBar', 0.25)
PD_X = 0.135; PD_LEAN = dict(footL=(0.17, 0.05), footR=(-0.17, 0.05), toe=11, kneeout=4, hips=(0, 0.9, -0.035), pelvis=(9, 0, 0), spine=(4, 0, 0), neck=-8, head=-3)
def pd_arms(P, A, B):
    for k, sg in (('L', 1), ('R', -1)):
        S = shoulder(P, 'Left' if k == 'L' else 'Right'); Lm = LIMB[('Left', 'arm')]; ex = abs(S[0])+Lm['la']*np.sin(np.radians(4)); b = np.radians(B)
        curl_fk(P, k, A, B, 4, (PD_X-ex)/Lm['lb']); P['axis'+k] = np.array([1.0, 0, 0]); P['palm'+k] = np.array([0, -np.sin(b), -np.cos(b)])
    return P
PD_BODY = dict(PD_LEAN); PD_BODY['hips'] = hips_for_knee(PD_BODY, 'Left', 162)
for PD_A in np.arange(3, 20, 0.5):                                     # внизу руки прямые, рукоять в 1 см перед бёдрами
    _P = pd_arms(dict(PD_BODY), PD_A, PD_A+5); _W, _f = fist_at(_P)
    if touch(skin(_W, R_TRUNK | R_LEGS), _f, (0, 0, 1), 0.27, r=0.019) < -0.010: break
print('  pushdown: upper arm angle %.1f' % PD_A)
def pushdown_fn(P):
    s = P['s']; P.update(PD_BODY); return pd_arms(P, PD_A, PD_A+96-91*s)          # корпус и локти неподвижны, работает только предплечье
animate('triceps_pushdown', [(0, dict(s=0)), (0.3, dict(s=0)), (1.3, dict(s=1)), (1.55, dict(s=1)), (3.0, dict(s=0))],
        props_fn=lambda c, N: bar_handle_props(PDBAR, c, N, TPD), fn=pushdown_fn)

# ---------------- тяга каната к лицу ----------------
FPT = cable_tower('CableTowerFP', 1.60, 1.74)
FP_ROPE = 0.36                                                         # длина свободной части каната — постоянная, он не тянется
ROPE = [dyn_cyl('RopeL', 0.014, M_RUBBER, 12), dyn_cyl('RopeR', 0.014, M_RUBBER, 12)]
def _rope_end():                                                       # кусок каната в кулаке: ось X к большому пальцу, на конце — шишка
    g = Geo(); tube(g, [-0.062, 0, 0], [0.062, 0, 0], 0.0145); sphere(g, [-0.062, 0, 0], 0.0145); sphere(g, [0.070, 0, 0], 0.024); return g
RHAND = {k: add_node('RopeHand'+k, add_mesh([(M_RUBBER, _rope_end())])) for k in 'LR'}
def _rope_clip():                                                      # карабин и втулка, где канат крепится к тросу
    g, c = Geo(), Geo(); sphere(g, [0, 0, 0], 0.020); g.cyl([0.020, 0, 0], [1, 0, 0], 0.017, 0.030); c.cyl([0.045, 0, 0], [1, 0, 0], 0.010, 0.026)
    for q in (-1, 1): tube(c, [0.055, q*0.010, 0], [0.088, q*0.010, 0], 0.0035)
    tube(c, [0.055, -0.010, 0], [0.055, 0.010, 0], 0.0035); tube(c, [0.088, -0.010, 0], [0.088, 0.010, 0], 0.0035); return add_node('RopeClip', add_mesh([(M_RUBBER, g), (mid['Chrome'], c)]))
RCLIP = _rope_clip()
def _slerp(a, b, t):
    a, b = nz(a), nz(b); w = np.arccos(np.clip(a@b, -1, 1)); return a if w < 1e-6 else (np.sin((1-t)*w)*a+np.sin(t*w)*b)/np.sin(w)
def facepull_fn(P):
    s = P['s']
    P.update(footL=(0.15, 0.13), footR=(-0.15, -0.07), toe=10, kneeout=3, hips=(0, RP['Hips'][1]-0.035, -0.012*s), pelvis=(-3-1.5*s, 0, 0), spine=(-1-3*s, 0, 0), neck=3+1*s, head=0,
             clav=(3*s, 3*s), retract=-5+14*s)                         # в начале лопатки разведены, в конце сведены
    r = np.clip((s-0.35)/0.65, 0, 1); r = r*r*(3-2*r)                  # сначала локти назад и в стороны, затем предплечья вверх
    for k, sg in (('L', 1), ('R', -1)):
        u = _slerp((sg*0.02, -0.07, 1), (sg*0.94, 0.09, -0.32), s)     # локоть на уровне плеча, в конце чуть за спиной
        m = _slerp((-sg*0.17, 0.06, 1), (-sg*0.36, 0.22, 0.92), min(1, s/0.5)); l = _slerp(m, (-sg*0.29, 0.72, 0.58), r)
        arm_fk(P, k, u, l); l = nz(l)
        t = _slerp((sg*0.06, 0.80, -0.55), (sg*0.42, 0.20, -0.88), s)  # большой палец: сначала вверх, в конце назад
        P['axis'+k] = t; P['palm'+k] = nz(np.array([-sg*1.0, 0, 0.2]))
    return P
def facepull_props(clip, N):
    G = grips(clip, N); J, ends = [], {'l': [], 'r': []}; rot = {'l': [], 'r': []}
    for g in G:
        for sd in 'lr': th = g['a'+sd]*(1 if sd == 'l' else HSG); ends[sd].append(g['g'+sd]-th*0.062); rot[sd].append(look(th, (0, 0, 1)))
        a, b = ends['l'][-1], ends['r'][-1]; c = (a+b)/2; J.append(c+nz(FPT['pulley']-c)*np.sqrt(max(FP_ROPE**2-(np.linalg.norm(a-b)/2)**2, 0.05**2)))
    print('  face pull: rope half spread %.3f..%.3f, junction z %.2f..%.2f, cable %.2f..%.2f' % (min(np.linalg.norm(a-b)/2 for a, b in zip(*ends.values())), max(np.linalg.norm(a-b)/2 for a, b in zip(*ends.values())), min(j[2] for j in J), max(j[2] for j in J), min(np.linalg.norm(FPT['pulley']-j) for j in J), max(np.linalg.norm(FPT['pulley']-j) for j in J)))
    D = [nz(FPT['pulley']-j) for j in J]
    return [(RCLIP, 'show', None), (RCLIP, 'translation', J), (RCLIP, 'rotation', fix_sign([look(d) for d in D]))]+cable_props(FPT, [j+d*0.088 for j, d in zip(J, D)])+stretch(ROPE[0], J, ends['l'])+stretch(ROPE[1], J, ends['r'])+[q for sd in 'lr' for q in ((RHAND[sd.upper()], 'show', None), (RHAND[sd.upper()], 'translation', [g['g'+sd] for g in G]), (RHAND[sd.upper()], 'rotation', fix_sign(rot[sd])))]
animate('face_pull', [(0, dict(s=0)), (0.4, dict(s=0)), (1.6, dict(s=1)), (1.95, dict(s=1)), (3.45, dict(s=0))],
        props_fn=facepull_props, fn=facepull_fn)

# ---------------- тяга верхнего блока ----------------
LP_SEAT = 0.48; LP_SZ = 0.0
LP_BASE = dict(hips=(0, LP_SEAT+0.13, LP_SZ-0.06), footL=(0.20, 0.51, 0, 0.061), footR=(-0.20, 0.51, 0, 0.061), toe=12, kneeout=8)
def lp_body(s):
    lean = 8+9*np.sin(np.pi/2*min(1, s*1.4))
    return dict(LP_BASE, pelvis=(-lean*0.7, 0, 0), spine=(-lean*0.3-2*s, 0, 0), neck=lean*0.75, head=-3*s, clav=(10*(1-s), 10*(1-s)))
_W = body_W(lp_body(0)); _kn = (_W('LeftLeg')[:3, 3]+_W('RightLeg')[:3, 3])/2
_V = np.concatenate([skin(body_W(lp_body(s_)), R_LEGS | R_TRUNK) for s_ in (0, 0.5, 1)])      # сиденье и валики — по коже
_q = _V[(np.abs(_V[:, 0]) < 0.17) & (_V[:, 2] > LP_SZ-0.18) & (_V[:, 2] < LP_SZ+0.17)]; LP_SEAT = float(_q[:, 1].min()+0.008); _kz = _kn[2]-0.085
_q = _V[(np.abs(_V[:, 0]) > 0.04) & (np.abs(_V[:, 0]) < 0.23)]; _ky = float(touch(_q, [0, 0, _kz], (0, 1, 0), 0.23, r=0.055)-0.005); print('  lat pulldown seat %.3f roller y %.3f' % (LP_SEAT, _ky))
LPT = cable_tower('CableTowerLP', 0.62, 2.33, seat=(LP_SZ, LP_SEAT, _kz, _ky))
LPBAR = handle_bar('LatBar', 0.58, bend=1)
LP_POLE = None; LP_G = 0.35; LP_UP, LP_F0 = (0.075, 0.0) if ARM_W > 0.512 else (0.050, 0.010)      # внизу локти не прижаты к бокам: гриф у ключиц, локоть чуть в стороне
def lp_fn(P):
    s = P['s']; P.update(lp_body(s))
    W = body_W(P); Sm = (W('LeftArm')[:3, 3]+W('RightArm')[:3, 3])/2
    H = W('Hips')[:3, 3]; U_ = nz(W('Spine2')[:3, 3]-H); F_ = nz(np.cross([1, 0, 0], U_))
    for k, sg in (('L', 1), ('R', -1)):
        S = W(('Left' if k == 'L' else 'Right')+'Arm')[:3, 3]; dx = LP_G-abs(S[0])
        top = np.array([sg*LP_G, S[1]+np.sqrt((REACH*0.975)**2-dx**2-0.17**2), S[2]+0.17])
        bot = Sm+F_*0.187+U_*LP_UP+np.array([sg*LP_G, 0, 0])
        P['grip'+k] = top+(bot-top)*s+F_*0.03*np.sin(np.pi*s)
        P['elbow'+k] = LP_POLE(s)[0 if k == 'L' else 1] if LP_POLE else elbow_plane(S, P['grip'+k], F_, 0.035+(LP_F0-0.035)*s, sg)                     # локти движутся в плоскости спины, не уходят назад
        P['axis'+k] = np.array([1.0, 0, 0]); P['palm'+k] = nz(np.array([0, 0.3, 1.0]))
    return P
LP_POLE = smooth_poles(lambda q: [lp_fn(dict(s=q))['elbow'+k] for k in 'LR'])
animate('lat_pulldown', [(0, dict(s=0)), (0.35, dict(s=0)), (1.15, dict(s=1)), (1.4, dict(s=1)), (2.5, dict(s=0))],
        props_fn=lambda c, N: bar_handle_props(LPBAR, c, N, LPT), grip=True, fn=lp_fn)

# ---------------- отжимания на брусьях ----------------
DIP_Y = 1.24; DIP_X = 0.30; DIP_Z = 0.10
def dip_station():
    fr, acc, rub, gr = Geo(), Geo(), Geo(), Geo()
    for sg in (-1, 1):
        x = sg*DIP_X
        tube(fr, [x, DIP_Y, DIP_Z-0.32], [x, DIP_Y, DIP_Z+0.30], 0.0165)                  # перекладина
        gr.cyl([x, DIP_Y, DIP_Z+0.0], [0, 0, 1], 0.018, 0.30, seg=24)                     # прорезиненный хват
        for z in (DIP_Z-0.30, DIP_Z+0.28):
            rtube(fr, [x+sg*0.02, 0.05, z], [x+sg*0.02, DIP_Y-0.02, z], 0.055, 0.055, up=(0, 0, 1))
        rtube(fr, [x+sg*0.02, 0.04, DIP_Z-0.55], [x+sg*0.02, 0.04, DIP_Z+0.50], 0.07, 0.06)  # опора
        for z in (DIP_Z-0.55, DIP_Z+0.50): rbox(rub, [x+sg*0.02, 0.012, z], (0.08, 0.024, 0.06), 0.01, n=2)
        rbox(acc, [x+sg*0.05, 0.75, DIP_Z+0.28], (0.004, 0.25, 0.04), 0.002, n=2)
    rtube(fr, [-DIP_X-0.02, 0.22, DIP_Z-0.30], [DIP_X+0.02, 0.22, DIP_Z-0.30], 0.05, 0.05, up=(0, 1, 0))
    rtube(fr, [-DIP_X-0.02, 0.04, DIP_Z-0.30], [DIP_X+0.02, 0.04, DIP_Z-0.30], 0.05, 0.05, up=(0, 1, 0))
    return add_node('DipStation', add_mesh([(M_STEEL, fr), (M_ACCENT, acc), (M_RUBBER, rub), (M_RUBBER, gr)]))
DIPS = dip_station()
def legs_tucked(P, bend=1.0):
    """Голени скрещены сзади: бедро чуть вперёд, колени согнуты ~90°."""
    W = body_W(P); a = np.radians(28*bend)
    for k, sd, sg in (('L', 'Left', 1), ('R', 'Right', -1)):
        hj = W(sd+'UpLeg')[:3, 3]; Lm = LIMB[(sd, 'leg')]
        dth = W('Hips')[:3, :3]@np.array([0, 0, 1.0]); dth = nz(np.array([0, -1, 0])+nz(dth)*np.tan(np.radians(14)))
        kn = hj+Lm['la']*nz(dth+np.array([sg*0.02, 0, 0]))
        ank = kn+Lm['lb']*nz(np.array([sg*0.03, -np.cos(a), -np.sin(a)*1.6]))
        P['foot'+k] = foot_on_bench(ank, 55, sd, 4)
        P['knee'+k] = np.array([0, 0.0, 1.0])
    return P
DIP_F = 1.0; RT_DIP = 12                                                      # плечи раскрыты, лопатки сведены
def dip_fn(P):
    s = P['s']                                                    # 0 — руки прямые, 1 — внизу
    P.update(pelvis=(8+13*s, 0, 0), spine=(4+7*s, 0, 0), neck=-10-9*s, head=-4, clav=(-3, -3), retract=RT_DIP*s, toe=4,
             footL=(0.1, 0), footR=(-0.1, 0), hips=(0, 0, 0))
    rel = mid_shoulder_rel(P)
    hand_y = DIP_Y+0.004                                          # кулак ровно на перекладине
    top = np.array([0, hand_y+np.sqrt((REACH*0.985)**2-(DIP_X-0.19)**2), DIP_Z+0.0])
    bot = np.array([0, hand_y+LIMB[('Left', 'arm')]['lb']*0.95+LIMB[('Left', 'arm')]['la']*0.22, DIP_Z+0.125])   # плечо ≈ параллельно полу, локоть ~90°
    P['hips'] = top+(bot-top)*DIP_F*s-rel
    P = legs_tucked(P)
    for k, sg in (('L', 1), ('R', -1)):
        P['grip'+k] = np.array([sg*DIP_X, hand_y, DIP_Z+0.0])
        P['elbow'+k] = np.array([sg*0.5, -0.1, -1.0]); P['axis'+k] = np.array([0, 0, 1.0]); P['palm'+k] = np.array([-sg*1.0, -0.5, 0])
    return P
def _dip_elbow(f):
    global DIP_F
    DIP_F = f; c, _ = solve_grip(dip_fn(dict(s=1.0))); W = rig.world(c, 0); u, v = (W('Left'+q)[:3, 3]-W('LeftForeArm')[:3, 3] for q in ('Arm', 'Hand')); return np.degrees(np.arccos(nz(u)@nz(v)))
_lo, _hi = 0.5, 1.3
for _ in range(14):
    DIP_F = (_lo+_hi)/2
    if _dip_elbow(DIP_F) > 78: _lo = DIP_F
    else: _hi = DIP_F
print('  dips: depth %.2f, elbow %.0f, hips z %.3f > %.3f' % (DIP_F, _dip_elbow(DIP_F), dip_fn(dict(s=0.))['hips'][2], dip_fn(dict(s=1.))['hips'][2])); WARN.clear()
animate('dips', [(0, dict(s=0)), (0.35, dict(s=0)), (1.4, dict(s=1)), (1.6, dict(s=1)), (2.5, dict(s=0))],
        props_fn=lambda c, N: [(DIPS, 'show', None)], hand='fist18', grip=True, fn=dip_fn)

# ================= партия 5: жим ногами, подъёмы на носки, гиперэкстензия =================
def heel_ball(ball, heel, side, yaw):
    """Голеностоп для стопы с подушечкой в точке ball и наклоном heel."""
    Df = Ry(yaw*(1 if side == 'Left' else -1))@Rx(heel)
    return ball-Df@(RP[side+'ToeBase']-RP[side+'Foot'])

# ---------------- подъёмы на носки (на степ-платформе) ----------------
STEP_H = 0.15; CR_BZ = 0.05
def calf_step():
    g, rub, acc = Geo(), Geo(), Geo()
    rbox(g, [0, STEP_H/2+0.01, CR_BZ+0.11], (0.86, STEP_H-0.02, 0.34), 0.03)
    rbox(rub, [0, STEP_H-0.002, CR_BZ+0.11], (0.80, 0.008, 0.30), 0.004, n=3)
    for sg in (-1, 1):
        rbox(acc, [sg*0.43, STEP_H*0.55, CR_BZ+0.11], (0.006, 0.03, 0.30), 0.002, n=2)
        rbox(rub, [sg*0.36, 0.01, CR_BZ+0.11], (0.10, 0.02, 0.30), 0.006, n=2)
    return add_node('Step', add_mesh([(M_PAD, g), (M_RUBBER, rub), (M_ACCENT, acc)]))
STEP = calf_step()
_ank0 = heel_ball(np.array([0.11, BALL_Y, 0.0]), 0, 'Left', 10)
def calf_fn(P):
    s = P['s']; heel = -14+44*s                                   # пятки ниже края → высоко на носках
    P.update(toe=10, kneeout=2, pelvis=(1, 0, 0), spine=(0, 0, 0), neck=-1, head=0)
    for k, sd, sg in (('L', 'Left', 1), ('R', 'Right', -1)):
        ball = np.array([sg*0.11, BALL_Y+STEP_H, CR_BZ]); P['foot'+k] = (ball[0], ball[2], heel, STEP_H)
    ank = heel_ball(np.array([0.11, BALL_Y+STEP_H, CR_BZ]), heel, 'Left', 10)
    P['hips'] = (0, RP['Hips'][1]-0.006+(ank[1]-_ank0[1]), ank[2]-_ank0[2]-0.01)
    P['swing'] = 0
    return arms_relaxed(P)                                        # руки свободно вдоль тела
animate('calf_raise', [(0, dict(s=0.3)), (0.25, dict(s=0)), (0.55, dict(s=0)), (1.2, dict(s=1)), (1.6, dict(s=1)), (2.2, dict(s=0.3))],
        props_fn=lambda c, N: [(STEP, 'show', None)], hand=RELAX, grip=True, fn=calf_fn, clear='hands')

# ---------------- жим ногами (платформа под 45°) ----------------
LP_R = nz(np.array([0, 1.0, 1.0]))                                # направление салазок
LP_N = nz(np.array([0, 1.0, -1.0]))                               # «вверх» по платформе
LP_BA = 42                                                        # спинка, градусов от пола
LP_BASE2 = dict(hips=(0, 0.47, 0.0), pelvis=(-(90-LP_BA)*0.85, 0, 0), spine=(-(90-LP_BA)*0.15, 0, 0), neck=24, head=8, toe=12)
_W = body_W({**LP_BASE2, 'footL': (0.15, 0.6), 'footR': (-0.15, 0.6)})
LPH = (_W('LeftUpLeg')[:3, 3]+_W('RightUpLeg')[:3, 3])/2
_LL = LIMB[('Left', 'leg')]['la']+LIMB[('Left', 'leg')]['lb']
LPU = nz(_W('Spine2')[:3, 3]-_W('Hips')[:3, 3]); LPB = nz(np.cross(LPU, [1, 0, 0]))   # к спинке
LP_OFF = LP_N*0.10                                                 # стопы чуть выше линии таза
def lp_ankles(D):
    return [LPH+LP_R*D+LP_OFF+np.array([sg*0.17, 0, 0]) for sg in (1, -1)]
LP_DTOP = np.sqrt(max(0, (_LL*0.965)**2-0.10**2)); LP_DBOT = _LL*0.695; LP_HY = 0.40
SOLE = RP['LeftFoot'][1]-0.002                                                       # от голеностопа до подошвы
def lp_legs(P, D):
    for (k, sd, sg), A in zip((('L', 'Left', 1), ('R', 'Right', -1)), lp_ankles(D)):
        Df = Ry(12*sg)@Rx(-135); ball = A+Df@(RP[sd+'ToeBase']-RP[sd+'Foot'])
        P['foot'+k] = (ball[0], ball[2], -135, ball[1]-BALL_Y); P['toefollow'+k] = True; P['knee'+k] = np.array([sg*0.35, 0.7, -0.7])
    return P
def _lp_grip():                                                       # рукоятка поперёк предплечья: запястье прямое
    S = shoulder({**LP_BASE2, 'footL': (0.15, 0.6), 'footR': (-0.15, 0.6)}, 'Left'); x_ = 0.29; y_ = 0.415; L = REACH*0.955
    G = np.array([x_, y_, S[2]+np.sqrt(L*L-(S[0]-x_)**2-(S[1]-y_)**2)]); d = nz((G-S)*[0, 1, 1]); a = nz(np.cross([1.0, 0, 0], d)); a = a if a[1] > 0 else -a; print('  leg press handle', G.round(3), a.round(2)); return G, a
LP_G, LP_A = _lp_grip()
def leg_press_machine():
    """Жим под 45°: два боковых рельса от пола до задней стойки, сиденье на своей опоре. Подушки — по коже персонажа."""
    fr, pad, acc, rub = Geo(), Geo(), Geo(), Geo(); H = np.array(LP_BASE2['hips'])
    V = np.concatenate([skin(body_W(lp_legs(dict(LP_BASE2), d_)), R_LEGS | R_TRUNK) for d_ in (LP_DTOP, LP_DBOT)])
    sel = (np.abs(V[:, 0]) < 0.19) & (V[:, 2] > H[2]-0.12) & (V[:, 2] < H[2]+0.24); seat_y = V[sel][:, 1].min()+0.008
    Vt = V[np.abs(V[:, 0]) < 0.2]; al = (Vt-H)@LPU; back = ((Vt-H)@LPB)[(al > 0.05) & (al < 0.60)].max()-0.008
    rbox(pad, [0, seat_y-0.035, H[2]+0.06], (0.40, 0.07, 0.36), 0.03)                                   # сиденье
    Rb = np.stack([np.array([1., 0, 0]), -LPB, LPU], 1); bc = H+LPU*0.40+LPB*(back+0.035)
    rbox(pad, bc, (0.42, 0.07, 0.66), 0.03, Rb); rbox(pad, H+LPU*0.80+LPB*(back+0.028), (0.26, 0.056, 0.13), 0.025, Rb)   # спинка и подголовник
    rbox(fr, bc+LPB*0.045, (0.30, 0.022, 0.86), 0.006, Rb); rbox(fr, [0, seat_y-0.082, H[2]+0.06], (0.30, 0.024, 0.30), 0.006)
    # рельсы: от пола у сиденья вверх к задней стойке
    a0 = LPH+LP_R*0.45-LP_N*0.25; a0[0] = 0; low = a0-LP_R*((a0[1]-0.075)/LP_R[1]); top_ = a0+LP_R*0.90; X = 0.355
    for sg in (-1, 1):
        o = np.array([sg*X, 0, 0]); rtube(fr, low+o, top_+o, 0.06, 0.09, up=LP_N, r=0.014)
        rbox(acc, (a0+LP_R*0.46)+o+np.array([sg*0.0315, 0, 0]), (0.004, 0.022, 0.70), 0.002, np.stack([np.array([1., 0, 0]), LP_N, LP_R], 1), n=2)
        rtube(fr, [sg*X, 0.04, top_[2]+0.16], top_+o+LP_R*0.0-LP_N*0.02, 0.06, 0.08, up=(0, 0, 1), r=0.014)      # задняя стойка
        rbox(rub, top_+o+LP_R*0.005, (0.075, 0.105, 0.03), 0.01, np.stack([np.array([1., 0, 0]), LP_N, LP_R], 1), n=3)
        rbox(rub, a0+o+LP_R*0.02+LP_N*0.055, (0.05, 0.03, 0.06), 0.01, np.stack([np.array([1., 0, 0]), LP_N, LP_R], 1), n=3)  # упор снизу
        for z in (low[2]-0.03, top_[2]+0.16): rbox(rub, [sg*(X+0.05), 0.012, z], (0.09, 0.024, 0.09), 0.01, n=3)
    zl, zt = low[2]-0.03, top_[2]+0.16
    rtube(fr, [-X-0.07, 0.05, zl], [X+0.07, 0.05, zl], 0.07, 0.06, r=0.014)                              # поперечины у пола
    rtube(fr, [-X-0.07, 0.05, zt], [X+0.07, 0.05, zt], 0.07, 0.06, r=0.014)
    rtube(fr, [-X, top_[1]-0.06, top_[2]+0.03], [X, top_[1]-0.06, top_[2]+0.03], 0.05, 0.06, r=0.012)
    # опора сиденья и спинки
    rtube(fr, [0, 0.05, zl], [0, seat_y-0.09, H[2]+0.03], 0.08, 0.07, up=(0, 0, 1), r=0.014)
    tb = bc+LPU*0.12+LPB*0.06; zb = tb[2]-0.16
    for sg in (-1, 1):
        rtube(fr, tb+[sg*0.10, 0, 0], [sg*0.24, 0.045, zb], 0.045, 0.045, up=(0, 0, 1), r=0.01); rbox(rub, [sg*0.25, 0.012, zb], (0.08, 0.024, 0.07), 0.01, n=3)
        rtube(fr, [sg*0.13, seat_y-0.10, H[2]-0.06], bc-LPU*0.26+LPB*0.055+[sg*0.13, 0, 0], 0.04, 0.045, r=0.01)
        # рукоятки у сиденья: наклонены вперёд, поперёк предплечья
        m_ = np.array([sg, 1, 1.0]); g_ = LP_G*m_; b_ = g_-LP_A*0.085; tube(fr, b_, g_+LP_A*0.068, 0.0145); rub.cyl(g_+LP_A*0.005, LP_A, 0.0165, 0.125); sphere(rub, g_+LP_A*0.069, 0.0185)
        rtube(fr, b_+LP_A*0.008, [sg*0.12, seat_y-0.085, b_[2]-0.01], 0.032, 0.032, r=0.009)
    rtube(fr, [-0.27, 0.05, zb], [0.27, 0.05, zb], 0.05, 0.05, r=0.012)
    print('  leg press: seat y %.3f back %.3f sole %.3f' % (seat_y, back, SOLE))
    machine = add_node('LegPress', add_mesh([(M_STEEL, fr), (M_PAD, pad), (M_ACCENT, acc), (M_RUBBER, rub)]))
    # салазки: начало координат — центр поверхности платформы
    s_fr, s_rb, s_ch, s_bm, s_hb, s_ac, s_lk = (Geo() for _ in range(7))
    Rm = np.stack([np.array([1., 0, 0]), -LP_N, -LP_R], 1)
    rbox(s_fr, LP_R*0.025, (0.62, 0.58, 0.05), 0.01, Rm)
    rbox(s_rb, -LP_R*0.002, (0.56, 0.52, 0.006), 0.003, Rm, n=3)
    for sg in (-1, 1):
        rtube(s_fr, LP_R*0.05+np.array([sg*0.30, 0, 0])-LP_N*0.20, LP_R*0.05+np.array([sg*0.34, 0, 0])-LP_N*0.25, 0.05, 0.05)
        rtube(s_fr, LP_R*0.05+np.array([sg*0.34, 0, 0])+LP_N*0.20, LP_R*0.16+np.array([sg*0.34, 0, 0])-LP_N*0.25, 0.06, 0.05)   # ползун на рельсе
        h0 = LP_R*0.13-LP_N*0.04                                              # рог для блинов на каретке: втулка, два блина 45 см и замок — как на большой штанге
        o_ = [Geo() for _ in range(5)]; mir = lambda q: q if sg > 0 else [(-x, r_) for x, r_ in q[::-1]]
        lathe(o_[0], 0, mir([(0.380, 0.030), (0.395, 0.046), (0.412, 0.046), (0.418, 0.040), (0.420, 0.025), (0.590, 0.025), (0.591, 0.0238), (0.597, 0.0238), (0.598, 0.025), (0.632, 0.025), (0.637, 0.021), (0.637, 0.0)]), seg=36)
        lathe(o_[3], 0, mir([(0.6376, 0.0195), (0.6376, 0.0165)]), seg=32); wings(o_[3], [sg*0.6376, 0, 0], 0.021, (0, 0, -sg), (0, 1, 0))
        bumper((o_[1], o_[2], o_[3]), sg*0.4490, 0.053, 0.225, faces=(-sg,)); bumper((o_[1], o_[2], o_[3]), sg*0.4990, 0.043, 0.225, faces=(sg,))
        lathe(o_[4], sg*0.5390, [(-0.015, 0.0255), (-0.015, 0.040), (-0.012, 0.043), (0.012, 0.043), (0.015, 0.040), (0.015, 0.0255)], seg=36); lathe(o_[3], sg*0.5390, [(-0.004, 0.0434), (0.004, 0.0434)], seg=36)
        for src, to in zip(o_, (s_ch, s_bm, s_hb, s_ac, s_lk)):
            for P_, N_, I_, n_ in zip(src.P, src.N, src.I, np.cumsum([0]+[len(q) for q in src.P])): to._add(P_+h0, N_, I_-n_)
    tube(s_fr, LP_R*0.13-LP_N*0.04-np.array([0.40, 0, 0]), LP_R*0.13-LP_N*0.04+np.array([0.40, 0, 0]), 0.03)   # поперечина каретки
    for sg in (-1, 1): rtube(s_fr, LP_R*0.05+np.array([sg*0.22, 0, 0])-LP_N*0.04, LP_R*0.13+np.array([sg*0.22, 0, 0])-LP_N*0.04, 0.05, 0.05)
    sled = add_node('LegPressSled', add_mesh([(M_STEEL, s_fr), (M_RUBBER, s_rb), (mid['Chrome'], s_ch), (M_BUMP, s_bm), (M_HUB, s_hb), (M_ACCENT, s_ac), (M_LOCK, s_lk)]))
    return machine, sled
LPM, LPS = leg_press_machine()
def legpress_fn(P):
    s = P['s']; D = LP_DTOP+(LP_DBOT-LP_DTOP)*s                    # 0 — ноги почти прямые, 1 — колени ~90°
    P.update(LP_BASE2); P['neck'] = 24+6*s
    lp_legs(P, D)
    for k, sg in (('L', 1), ('R', -1)):
        P['grip'+k] = LP_G*[sg, 1, 1]; P['elbow'+k] = np.array([sg*0.8, 0.15, -0.8])
        P['axis'+k] = LP_A; P['palm'+k] = np.array([-sg*1.0, 0, 0])
    P['_sled'] = LPH+LP_R*(D+SOLE)+LP_OFF
    return P
_LPK = [(0, dict(s=0)), (0.35, dict(s=0)), (1.45, dict(s=1)), (1.7, dict(s=1)), (2.6, dict(s=0))]
def lp_track(clip, N):
    # положение салазок = по подошвам: середина голеностопов + подошва
    t = []
    for f in range(N):
        W = rig.world(clip, f); A = (W('LeftFoot')[:3, 3]+W('RightFoot')[:3, 3])/2
        t.append(LPH+LP_R*(np.dot(A-LPH-LP_OFF, LP_R)+SOLE)+LP_OFF)
    return [(LPM, 'show', None), (LPS, 'show', None), (LPS, 'translation', t)]
animate('leg_press', _LPK, props_fn=lp_track, grip=True, fn=legpress_fn)

# ---------------- гиперэкстензия (тренажёр 45°) ----------------
HX_D = nz(np.array([0, 1.0, 1.0]))                                # линия ног
HX_F = nz(np.array([0, -1.0, 1.0]))                               # перед тела (к полу)
HX_ANK = np.array([0, 0.27, 0.0])
HX_LL = LIMB[('Left', 'leg')]['la']+LIMB[('Left', 'leg')]['lb']
HX_HJ = HX_ANK+HX_D*HX_LL*0.99
def hyper_body(s):
    th = 70*s; P = dict(pelvis=(45+th*0.85, 0, 0), spine=(th*0.15, 0, 0), neck=-12+0.1*th, head=-4, toe=8, hips=(0, 0, 0))   # 0 — корпус на одной линии с ногами, 1 — наклон вниз
    for k, sd, sg in (('L', 'Left', 1), ('R', 'Right', -1)):
        A = HX_ANK+np.array([sg*0.12, 0, 0]); Df = Ry(8*sg)@Rx(45); ball = A+Df@(RP[sd+'ToeBase']-RP[sd+'Foot'])
        P['foot'+k] = (ball[0], ball[2], 45, ball[1]-BALL_Y); P['toefollow'+k] = True
    W = body_W(P); P['hips'] = HX_HJ-(W('LeftUpLeg')[:3, 3]+W('RightUpLeg')[:3, 3])/2; return P
def hyper_machine():
    fr, pad, acc, rub = Geo(), Geo(), Geo(), Geo()
    Rm = np.stack([np.array([1., 0, 0]), -HX_F, HX_D], 1)
    # опора для стоп (перпендикулярно ногам)
    _P = hyper_body(0.0); _Wh = body_W(_P); _V = skin(_Wh, R_LEGS | R_TRUNK); _Vf = skin(_Wh, R_FOOT['Left'] | R_FOOT['Right'])
    fp = HX_ANK+HX_D*(((_Vf-HX_ANK)@HX_D).min()-0.020)              # площадка по подошве
    rbox(rub, fp, (0.46, 0.30, 0.04), 0.01, np.stack([np.array([1., 0, 0]), HX_F, -HX_D], 1)@np.diag([1, 1, 1]))
    # валики за голенью
    rl = HX_ANK+HX_D*0.10-HX_F*0.085
    for sg in (-1, 1): pad.cyl(rl+np.array([sg*0.11, 0, 0]), [1, 0, 0], 0.05, 0.18, seg=24)
    tube(fr, rl-np.array([0.02, 0, 0]), rl+np.array([0.02, 0, 0]), 0.025)
    # подушка под бёдрами (ниже тазобедренного сустава)
    hp = HX_HJ-HX_D*0.185; _t = (_V-hp)@HX_D; _q = _V[(np.abs(_t) < 0.12) & (np.abs(_V[:, 0]) < 0.20)]; hp = hp+HX_F*(((_q-hp)@HX_F).max()+0.040-0.007)   # подушка касается бёдер
    rbox(pad, hp, (0.40, 0.08, 0.24), 0.035, Rm)
    # рама
    beam0 = fp-HX_F*0.10-HX_D*0.05; beam1 = hp+HX_F*0.07-HX_D*0.10
    rtube(fr, beam0, beam1, 0.06, 0.08, up=-HX_F)
    rtube(fr, rl, beam0+HX_D*0.25, 0.05, 0.05)
    rtube(fr, [0, 0.05, beam0[2]-0.25], [0, 0.05, hp[2]+0.25], 0.10, 0.08)
    rtube(fr, [0, 0.05, beam0[2]], beam0, 0.07, 0.07, up=(0, 0, 1))
    rtube(fr, [0, 0.05, hp[2]+0.05], beam1, 0.07, 0.07, up=(0, 0, 1))
    for z in (beam0[2]-0.25, hp[2]+0.25):
        tube(fr, [-0.33, 0.05, z], [0.33, 0.05, z], 0.03)
        for sg in (-1, 1): rbox(rub, [sg*0.32, 0.015, z], (0.07, 0.03, 0.07), 0.01, n=2)
    for sg in (-1, 1):
        a = hp+HX_F*0.02+np.array([sg*0.24, 0, 0])-HX_D*0.05; tube(fr, a, a-HX_F*0.0+np.array([0, 0.18, 0])+HX_D*0.05, 0.016)
    rbox(acc, (beam0+beam1)/2+np.array([0.032, 0, 0]), (0.004, 0.03, np.linalg.norm(beam1-beam0)*0.7), 0.002,
         np.stack([np.array([1., 0, 0]), -HX_F, nz(beam1-beam0)], 1), n=2)
    return add_node('HyperBench', add_mesh([(M_STEEL, fr), (M_PAD, pad), (M_ACCENT, acc), (M_RUBBER, rub)]))
HYP = hyper_machine()
def hyper_fn(P):
    P.update(hyper_body(P['s']))
    W = body_W(P); Hd = W('Head')[:3, 3]; R = wrot(W('Head'))
    for k, sg in (('L', 1), ('R', -1)):                           # руки скрещены на груди
        U_ = nz(W('Spine2')[:3, 3]-W('Hips')[:3, 3]); X_ = np.array([1.0, 0, 0]); F_ = nz(np.cross(X_, U_))
        So = W(('Right' if k == 'L' else 'Left')+'Arm')[:3, 3]
        lay = 0.03 if k == 'L' else 0.0                              # левое предплечье поверх правого
        P['hand'+k] = So+X_*sg*0.14-U_*(0.10+lay)+F_*(0.13+lay)       # запястье у груди, пальцы на противоположном плече
        P['elbow'+k] = nz(-U_+F_*0.6+X_*sg*0.2); P['palm'+k] = -F_
    return P
animate('back_extension', [(0, dict(s=0)), (0.35, dict(s=0)), (1.5, dict(s=1)), (1.75, dict(s=1)), (2.85, dict(s=0))],
        props_fn=lambda c, N: [(HYP, 'show', None)], hand='soft', fn=hyper_fn, clear=cross_arms)

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'core_ex.py')).read())                # пресс и кор
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'run_ex.py')).read())                 # бег и беговая дорожка
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'oly_ex.py')).read())                 # толчок штанги
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'burp_ex.py')).read())                # бёрпи
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bike_ex.py')).read())                # велотренажёр

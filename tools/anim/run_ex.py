# Бег на дорожке: сама дорожка с пультом и цикл бега, посчитанный из фаз (не запись движения). Запускается в конце proc_ex.py.
RUN_KMH = 10.0; RUN_V = RUN_KMH/3.6                                     # скорость полотна = скорость опорной стопы; то же число на экране (console_ui.py)
RUN_N = 44; RUN_FPS = 60; RUN_T = RUN_N/RUN_FPS                          # два шага за 0,73 с — 164 шага в минуту
RUN_CARD = bool(os.environ.get('RUN_CARD')); RUN_CYC = 2 if RUN_CARD else 8        # циклов в петле: 8 — 5,9 с, шаги чуть разные; для карточки каталога — 2
RUN_TT = RUN_T*RUN_CYC
DK = 0.20; TBX = 0.26                                                    # верх полотна, половина его ширины
BP_ = RUN_V*RUN_T/6; ROL_R = BP_/(2*np.pi); ZT = -0.985                   # шаг рисунка полотна = один оборот заднего ролика — рисунок переходит на ролик без скачка
HOOD_Z = 0.62                                                            # здесь полотно уходит под кожух

# ---------------- общие детали: профиль с фаской, труба по кривой ----------------
def _smooth_loop(pts, n=6, keep=()):
    """Замкнутый контур: сплайн Катмулла — Рома; вершины из keep остаются острыми."""
    p = np.array(pts, float); m = len(p); out = []
    for i in range(m):
        a, b, c, d = p[(i-1) % m], p[i], p[(i+1) % m], p[(i+2) % m]
        if i in keep: a = b-(c-b)
        if (i+1) % m in keep: d = c+(c-b)
        for t in np.arange(n)/n: out.append(0.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(out)
def _ears(p):
    """Триангуляция простого многоугольника (обход против часовой)."""
    ix = list(range(len(p))); T = []; cr = lambda a, b, c: (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]); guard = 0
    while len(ix) > 3 and guard < 10000:
        guard += 1; best = None
        for k in range(len(ix)):
            i, j, l = ix[k-1], ix[k], ix[(k+1) % len(ix)]; ar = cr(p[i], p[j], p[l])
            if ar <= 1e-12: continue
            if any(cr(p[i], p[j], p[q]) >= -1e-12 and cr(p[j], p[l], p[q]) >= -1e-12 and cr(p[l], p[i], p[q]) >= -1e-12 for q in ix if q not in (i, j, l)): continue
            e = [np.linalg.norm(p[i]-p[j]), np.linalg.norm(p[j]-p[l]), np.linalg.norm(p[l]-p[i])]; ql = ar/max(e)**2
            if best is None or ql > best[0]: best = (ql, k, (i, j, l))
        if best is None: ix.pop(min(range(len(ix)), key=lambda k: abs(cr(p[ix[k-1]], p[ix[k]], p[ix[(k+1) % len(ix)]])))); continue
        T.append(best[2]); ix.pop(best[1])
    T.append(tuple(ix)); return T
def prism(g, zy, x0, x1, b=0.012, k=4, sharp=40):
    """Деталь с боковым контуром zy (точки z, y), толщиной x0..x1 и скруглённой фаской b по обоим краям."""
    p = np.array(zy, float); ar = 0.5*np.sum(p[:, 0]*np.roll(p[:, 1], -1)-np.roll(p[:, 0], -1)*p[:, 1]); p = p if ar > 0 else p[::-1]; m = len(p)
    e = np.roll(p, -1, 0)-p; en = np.stack([e[:, 1], -e[:, 0]], 1); en /= np.linalg.norm(en, axis=1, keepdims=True); pv = np.roll(en, 1, 0)
    ms = pv+en; mt = ms/np.maximum(1e-9, (ms*en).sum(1, keepdims=True)); ln = np.linalg.norm(mt, axis=1, keepdims=True); mt = mt/ln*np.minimum(ln, 1.6)     # сдвиг вершины внутрь
    smo = (pv*en).sum(1) > np.cos(np.radians(sharp)); vn = np.where(smo[:, None], ms/np.linalg.norm(ms, axis=1, keepdims=True), 0)
    A = np.linspace(0, np.pi/2, k+1); R = [(x0+b-b*np.sin(t), b-b*np.cos(t), -np.sin(t), np.cos(t)) for t in A[::-1]]+[(x1-b+b*np.sin(t), b-b*np.cos(t), np.sin(t), np.cos(t)) for t in A]
    for i in range(m):                                                   # полоса на каждую сторону контура
        j = (i+1) % m; n0 = vn[i] if smo[i] else en[i]; n1 = vn[j] if smo[j] else en[i]; P, N, I = [], [], []
        for x, ins, nx, nr in R:
            for q, nn in ((i, n0), (j, n1)): c = p[q]-mt[q]*ins; P.append([x, c[1], c[0]]); N.append([nx, nn[1]*nr, nn[0]*nr])
        for r in range(len(R)-1): a = 2*r; I += [a, a+1, a+3, a, a+3, a+2]
        P, N = np.array(P), np.array(N); t = np.array(I).reshape(-1, 3); fl = np.einsum('ij,ij->i', np.cross(P[t[:, 1]]-P[t[:, 0]], P[t[:, 2]]-P[t[:, 0]]), N[t].sum(1)) < 0; t[fl] = t[fl][:, [0, 2, 1]]; g._add(P, N, t.ravel())
    c = p-mt*b; T = _ears(c)
    for x, sg in ((x0, -1), (x1, 1)):
        P = np.stack([np.full(m, x), c[:, 1], c[:, 0]], 1); t = np.array(T); w = np.cross(P[t[:, 1]]-P[t[:, 0]], P[t[:, 2]]-P[t[:, 0]])[:, 0]*sg < 0; t[w] = t[w][:, [0, 2, 1]]; g._add(P, [[sg, 0, 0]]*m, t.ravel())
def curve(pts, n=40):
    p = np.array(pts, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; return _CS(t, p)(np.linspace(0, t[-1], n))
def pipe(g, pts, w, h=None, side=(1, 0, 0), seg=24, p=2.0, cap=True):
    """Труба по кривой: сечение w (вдоль side) × h, p = 2 — овал, больше — ближе к скруглённому прямоугольнику."""
    pts = np.asarray(pts, float); h = w if h is None else h; w, h = (np.broadcast_to(np.asarray(v, float), len(pts)) for v in (w, h)); t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); th = np.linspace(0, 2*np.pi, seg, endpoint=False); c, s = np.cos(th), np.sin(th)
    ux, uy = np.sign(c)*np.abs(c)**(2/p), np.sign(s)*np.abs(s)**(2/p); nx, ny = np.sign(c)*np.abs(c)**(2-2/p), np.sign(s)*np.abs(s)**(2-2/p); P, N, I = [], [], []
    for q, d, w_, h_ in zip(pts, t, w, h):
        a = np.asarray(side, float); a = nz(a-a@d*d); b = np.cross(d, a); P.append(q+np.outer(ux*w_/2, a)+np.outer(uy*h_/2, b)); v = np.outer(nx/w_, a)+np.outer(ny/h_, b); N.append(v/np.linalg.norm(v, axis=1, keepdims=True))
    for i in range(len(pts)-1):
        for j in range(seg): a, b = i*seg+j, i*seg+(j+1) % seg; I += [a, b, b+seg, a, b+seg, a+seg]
    P0, N0 = np.vstack(P), np.vstack(N); g._add(P0, N0, I)
    if cap:
        for q, d, r in ((pts[0], -t[0], P[0]), (pts[-1], t[-1], P[-1])):
            V = np.vstack([[q], r]); T = np.array([[0, 1+j, 1+(j+1) % seg] for j in range(seg)]); fl = (np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]])@d) < 0; T[fl] = T[fl][:, [0, 2, 1]]; g._add(V, [d]*len(V), T.ravel())
def put(dst_, src, R=np.eye(3), t=(0, 0, 0)):
    off = 0
    for P, N, I in zip(src.P, src.N, src.I): dst_._add(P@np.asarray(R).T+np.asarray(t, float), N@np.asarray(R).T, I-off); off += len(P)
def lathe_at(g, c, axis, pts, seg=40):
    """Тело вращения вокруг оси axis в точке c: pts — (вдоль оси, радиус)."""
    a = nz(axis); e = nz(np.cross(a, [0, 0, 1.0] if abs(a[2]) < 0.9 else [0, 1.0, 0])); t = Geo(); lathe(t, 0, pts, seg=seg); put(g, t, np.stack([a, e, np.cross(a, e)], 1), c)

# ---------------- дорожка ----------------
M_BELT = mat('Running belt', (0.022, 0.022, 0.024), 0.0, 0.92); M_BLINE = mat('Belt print', (0.115, 0.118, 0.125), 0.0, 0.85); M_SHELL = mat('Treadmill shell', (0.040, 0.042, 0.047), 0.0, 0.62); M_RED = mat('Stop button', (0.72, 0.025, 0.02), 0.0, 0.35); M_LED = emissive('LED accent', (1.0, 0.33, 0.12))
_ui = add_tex(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'console_ui.jpg'), 'rb').read())
dst.materials.append(GMat(name='Console UI', emissiveFactor=[1.0, 1.0, 1.0], emissiveTexture=TextureInfo(index=_ui), pbrMetallicRoughness=PbrMetallicRoughness(baseColorFactor=[0.012, 0.013, 0.016, 1], metallicFactor=0.0, roughnessFactor=0.22))); M_CON = len(dst.materials)-1
def ui_quad(g, c, r, u, w, h, v0, v1):
    """Прямоугольник с куском картинки (v0..v1 — доля высоты)."""
    c, r, u = (np.asarray(q, float) for q in (c, r, u)); P = [c-r*w/2-u*h/2, c+r*w/2-u*h/2, c+r*w/2+u*h/2, c-r*w/2+u*h/2]; g._add(P, [np.cross(r, u)]*4, [0, 1, 2, 0, 2, 3]); g.uv = getattr(g, 'uv', [])+[[0, v1], [1, v1], [1, v0], [0, v0]]
def treadmill():
    sh, dk, al, led, rub, acc, belt, con, red, ch, st = (Geo() for _ in range(11)); X0, X1 = TBX+0.004, TBX+0.096; yr = DK-ROL_R
    # полотно и задний ролик
    belt.box(-TBX, TBX, DK-0.012, DK, ZT, HOOD_Z+0.25); belt.box(-TBX, TBX, DK-2*ROL_R, DK-2*ROL_R+0.008, ZT, HOOD_Z)
    dk.box(-TBX, TBX, DK-2*ROL_R+0.012, DK-0.014, ZT+ROL_R+0.02, HOOD_Z+0.2)
    ln = Geo()
    for x in (-1, 1): ln.box(x*(TBX-0.030)-0.002, x*(TBX-0.030)+0.002, DK-0.002, DK+0.0006, ZT, HOOD_Z+0.1)
    # боковины: контур с плавным спуском сзади, подножка с резиной, алюминиевая кромка, светящаяся линия
    B = _smooth_loop([(-1.052, 0.062), (-1.062, 0.105), (-1.045, 0.160), (-1.000, 0.196), (-0.920, 0.213), (-0.780, 0.217), (0.700, 0.217), (0.700, 0.050), (-1.010, 0.050)], 6, keep=(5, 6, 7, 8))
    for sg in (-1, 1):
        a, b = sorted((sg*X0, sg*X1)); prism(sh, B, a, b, 0.010); cx = sg*(X0+X1)/2
        rbox(rub, [cx, 0.2165, -0.075], (0.066, 0.006, 1.38), 0.0025, n=3)
        for z in np.arange(-0.745, 0.60, 0.030): rub.box(cx-0.028, cx+0.028, 0.2190, 0.2216, z-0.0045, z+0.0045)
        rbox(al, [sg*(X1+0.0005), 0.196, -0.085], (0.003, 0.010, 1.56), 0.0012, n=2)
        rbox(led, [sg*(X1+0.0005), 0.128, -0.12], (0.003, 0.006, 1.42), 0.0012, n=2)
        lathe_at(al, [sg*(X1-0.004), yr, ZT], [sg, 0, 0], [(0, 0.030), (0.006, 0.030), (0.008, 0.028), (0.008, 0.020), (0.006, 0.018), (0.006, 0.0)], 32)                   # крышка оси ролика
        for z in (-0.90, 0.80): lathe_at(rub, [cx, 0.0, z], [0, 1, 0], [(0, 0.0), (0, 0.032), (0.004, 0.035), (0.016, 0.033), (0.018, 0.016), (0.060, 0.016)], 28)       # ножки
    # кожух мотора
    H = _smooth_loop([(HOOD_Z, DK+0.003), (HOOD_Z+0.006, DK+0.034), (0.700, 0.268), (0.800, 0.312), (0.900, 0.330), (0.985, 0.316), (1.060, 0.268), (1.108, 0.190), (1.122, 0.110), (1.106, 0.040), (1.060, 0.022), (0.690, 0.022), (0.690, DK+0.003)], 6, keep=(0, 1, 10, 11, 12))
    prism(sh, H, -X1, X1, 0.013, k=5)
    def on_hood(z):                                                       # точка и нормаль верха кожуха
        c = H[(H[:, 1] > 0.10)]; c = c[np.argsort(c[:, 0])]; c = c[c[:, 0] > HOOD_Z+0.01]; y = np.interp(z, c[:, 0], c[:, 1]); s_ = (np.interp(z+0.01, c[:, 0], c[:, 1])-np.interp(z-0.01, c[:, 0], c[:, 1]))/0.02; return np.array([0, y, z]), nz([0, 1, -s_])
    for z in np.arange(0.722, 0.80, 0.0155):                              # решётка вентиляции
        c, n = on_hood(z); u = np.cross([1.0, 0, 0], n); rbox(dk, c, (0.36, 0.0035, 0.0075), 0.0015, np.stack([np.array([1.0, 0, 0]), n, u], 1), n=2)
    c, n = on_hood(1.030); wings(acc, c+n*0.0022, 0.17, (1, 0, 0), np.cross(n, [1.0, 0, 0]))                                                                        # логотип спереди
    # стойки: плавная дуга от пола к пульту
    U = curve([(0, 0.030, 1.010), (0, 0.300, 0.990), (0, 0.700, 0.940), (0, 1.020, 0.865), (0, 1.230, 0.785)], 22); k_ = np.linspace(0, 1, 22)
    for sg in (-1, 1):
        pipe(sh, U+[sg*(X1+0.0215), 0, 0], 0.044, 0.118-0.036*k_, side=(1, 0, 0), seg=28, p=3.0); L = U[3:17]; T = np.gradient(L, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
        pipe(led, L+[sg*(X1+0.0435), 0, 0], 0.003, 0.006, side=(1, 0, 0), seg=8); lathe_at(rub, [sg*(X1+0.0215), 0.0, 1.010], [0, 1, 0], [(0, 0.0), (0, 0.042), (0.004, 0.045), (0.024, 0.042), (0.034, 0.022)], 32)
    # пульт: большой экран
    r = np.array([-1.0, 0, 0]); fr_ = lambda deg: (np.array([0, np.cos(np.radians(deg)), np.sin(np.radians(deg))]), np.array([0, np.sin(np.radians(deg)), -np.cos(np.radians(deg))]))
    u, n = fr_(24); R = np.stack([r, u, n], 1); cs = np.array([0, 1.430, 0.800]); at = lambda x, y, z: cs+r*x+u*y+n*z
    rbox(sh, at(0, 0, -0.017), (0.600, 0.356, 0.034), 0.016, R, n=4); rbox(al, at(0, 0, -0.012), (0.605, 0.361, 0.008), 0.0035, R, n=4)
    rbox(sh, at(0, -0.02, -0.045), (0.430, 0.250, 0.060), 0.028, R, n=4); ui_quad(con, at(0, 0, 0.0012), r, u, 0.568, 0.568*600/1024, 0, 600/1024)
    wings(acc, at(0, -0.005, -0.0762), 0.150, -r, u); rbox(led, at(0, -0.128, -0.0755), (0.24, 0.004, 0.002), 0.0008, R, n=2)                                         # задняя стенка: логотип и линия
    for i in range(7): rbox(dk, at(0, 0.070+i*0.0065, -0.0752), (0.20-abs(i-3)*0.012, 0.0026, 0.002), 0.0008, R, n=2)
    # панель кнопок под экраном: наклонена к рукам
    u2, n2 = fr_(62); R2 = np.stack([r, u2, n2], 1); top_ = at(0, -0.182, -0.004); cd = top_-u2*0.112-n2*0.002; a2 = lambda x, y, z: cd+r*x+u2*y+n2*z; PW = 0.560; PH = PW*366/1024
    rbox(sh, a2(0, 0, -0.024), (0.640, 0.232, 0.048), 0.020, R2, n=4); ui_quad(con, a2(0, -0.004, 0.0012), r, u2, PW, PH, 640/1024, 1006/1024); px = lambda X, Y: ((X/1024-0.5)*PW, (0.5-(Y-640)/366)*PH-0.004)
    x, y = px(512, 836); lathe_at(red, a2(x, y, 0), n2, [(0, 0.0245), (0.010, 0.0245), (0.011, 0.034), (0.013, 0.0365), (0.018, 0.0365), (0.023, 0.032), (0.0255, 0.022), (0.026, 0.0)], 44); lathe_at(dk, a2(x, y, 0), n2, [(0, 0.043), (0.003, 0.043), (0.005, 0.041), (0.005, 0.024)], 44)      # аварийная кнопка
    for X in (208, 816):                                                 # поворотные ручки: наклон и скорость
        x, y = px(X, 876); lathe_at(ch, a2(x, y, 0), n2, [(0, 0.0300), (0.004, 0.0300), (0.006, 0.0280), (0.020, 0.0268), (0.023, 0.0245), (0.0232, 0.0205)], 44); lathe_at(dk, a2(x, y, 0), n2, [(0.0232, 0.0205), (0.0222, 0.0195), (0.0222, 0.0)], 40)
        for q in np.radians(np.arange(0, 360, 15)): k_ = Geo(); k_.box(-0.0011, 0.0011, -0.0011, 0.0011, -0.006, 0.006); put(dk, k_, R2, a2(x+0.0272*np.cos(q), y+0.0272*np.sin(q), 0.013))
        rbox(acc, a2(x, y+0.014, 0.0226), (0.003, 0.009, 0.0016), 0.0007, R2, n=2)
    rbox(rub, top_+n*0.022+u*0.004, (0.420, 0.010, 0.036), 0.004, R, n=3)                                                                                              # полочка для телефона
    # корпус между стойками и подстаканники
    prism(sh, _smooth_loop([(0.835, 1.300), (0.800, 1.215), (0.745, 1.130), (0.655, 1.085), (0.590, 1.080), (0.580, 1.105), (0.650, 1.160), (0.725, 1.235), (0.770, 1.310)], 5), -(X1+0.040), X1+0.040, 0.018, k=5)
    for sg in (-1, 1):
        c = np.array([sg*0.374, 1.090, 0.655]); lathe_at(sh, c, [0, 1, 0], [(0, 0.0), (0, 0.030), (0.006, 0.038), (0.070, 0.046), (0.098, 0.050), (0.102, 0.048), (0.102, 0.042)], 40); lathe_at(dk, c, [0, 1, 0], [(0.102, 0.042), (0.020, 0.034), (0.020, 0.0)], 40); lathe_at(al, c, [0, 1, 0], [(0.1005, 0.0502), (0.1035, 0.0482), (0.1035, 0.0425)], 40)
        # поручень: от стойки назад, датчики пульса и резина
        V = curve([(sg*0.372, 0.960, 0.880), (sg*0.374, 1.010, 0.760), (sg*0.378, 1.045, 0.600), (sg*0.380, 1.052, 0.450), (sg*0.380, 1.040, 0.300)], 40); pipe(sh, V, 0.034, 0.034, side=(0, 1, 0), seg=24)
        pipe(rub, V[25:], 0.041, 0.041, side=(0, 1, 0), seg=24); pipe(al, V[19:25], 0.0385, 0.0385, side=(0, 1, 0), seg=24); lathe_at(acc, V[-1], V[-1]-V[-2], [(-0.0105, 0.0212), (-0.0060, 0.0212)], 24); sphere(rub, V[-1], 0.0200, seg=20, rings=12)
    node = add_node('Treadmill', add_mesh([(M_BELT, belt), (M_BLINE, ln), (M_SHELL, sh), (M_DARK, dk), (M_HUB, al), (M_LED, led), (M_RUBBER, rub), (M_ACCENT, acc), (M_CON, con), (M_RED, red), (mid['Chrome'], ch)]))
    # рисунок полотна: две поперечные линии; каждая едет до ролика и продолжается на нём
    SB = []; W_ = TBX-0.045
    for off, w in ((0.0, 0.013), (0.034, 0.005)):
        g = Geo(); ks = range(1, int(np.ceil((HOOD_Z+0.06-ZT)/BP_))+2)
        for k in ks: g.box(-W_, W_, DK-0.002, DK+0.0009, ZT+k*BP_-w/2, ZT+k*BP_+w/2)
        SB.append((add_node('BeltPrint%d' % len(SB), add_mesh([(M_BLINE, g)])), off))
    rl, rp = Geo(), Geo(); rl.cyl([0, 0, 0], [1, 0, 0], ROL_R, 2*TBX, seg=64)
    for off, w in ((0.0, 0.013), (0.034, 0.005)):
        a = np.linspace(off-w/2, off+w/2, 6)/ROL_R; R0 = ROL_R+0.0009; P, N, I = [], [], []
        for q in a: P += [[-W_, R0*np.cos(q), R0*np.sin(q)], [W_, R0*np.cos(q), R0*np.sin(q)]]; N += [[0, np.cos(q), np.sin(q)]]*2
        for i in range(5): I += [2*i, 2*i+2, 2*i+1, 2*i+1, 2*i+2, 2*i+3]
        rp._add(P, N, I)
    return node, SB, add_node('BeltRoller', add_mesh([(M_BELT, rl), (M_BLINE, rp)]), (0, yr, ZT))
if not os.environ.get('PONLY') or 'treadmill_run' in os.environ['PONLY']: TREAD, BPRINT, ROLLER = treadmill()
def tread_props(clip, N):
    per = RUN_T/6; out = [(TREAD, 'show', None), (ROLLER, 'show', None), (ROLLER, 'translation', [(0, DK-ROL_R, ZT)]*N), (ROLLER, 'rotation', fix_sign([[-np.sin(a/2), 0, 0, np.cos(a/2)] for a in 2*np.pi*np.arange(N)/RUN_FPS/per]))]
    for nd, off in BPRINT:
        t0 = off/RUN_V; ph = lambda t: -(((t-t0)*RUN_V+1e-9) % BP_)                     # сдвиг рисунка назад; скачок на шаг рисунка незаметен
        J = [t0+k*per for k in range(6*RUN_CYC+1) if 1e-6 < t0+k*per < RUN_TT-1e-6]; T = [0.0]; V = [ph(0.0)]
        for j in J: T += [j-1e-4, j]; V += [-BP_, 0.0]
        T.append(RUN_TT); V.append(-BP_ if off == 0 else ph(RUN_TT)); out += [(nd, 'show', None), (nd, 'custom', (np.array(T), np.array([[0, 0, v] for v in V])))]
    return out

# ---------------- цикл бега ----------------
RUN_ST = 0.345                                                            # доля цикла, когда стопа на полотне (между шагами — фаза полёта)
RUN_LAND = 0.315                                                          # подушечка стопы при касании впереди тазобедренного сустава, м
RUN_X = 0.052; RUN_Z = -0.12; RUN_LEAN = 7.5
RUN_FLEX = 38.0                                                           # носок гнётся не больше ~35°, дальше стопа перекатывается на кончик
def _per(pts):                                                            # периодический сплайн по фазе
    p = np.array(sorted(pts), float); c = _CS(np.r_[p[:, 0], p[0, 0]+1], np.r_[p[:, 1], p[0, 1]], bc_type='periodic'); return lambda x: float(c((x-p[0, 0]) % 1+p[0, 0]))
def run_bounce(ph):
    """Высота таза: в опоре — пружина вниз, в полёте — свободное падение (g), переходы без скачка скорости."""
    ts, tf = RUN_ST*RUN_T, (0.5-RUN_ST)*RUN_T; t = (ph % 0.5)*RUN_T; v = 9.81*tf/2; return -v*ts/np.pi*np.sin(np.pi*t/ts) if t < ts else v*(t-ts)-9.81*(t-ts)**2/2
# то, что делает шаги разными: медленный снос по полотну, свои отклонения у каждого шага, дыхание, взгляд на экран (всё замыкается за петлю)
_sl = lambda t, k=1, p=0.0: np.sin(2*np.pi*k*t/RUN_TT+p)
_K = 0.35 if RUN_CARD else 1.0
def run_drift(t): return np.array([_K*(0.010*_sl(t, 1, 2.0)+0.004*_sl(t, 3, 0.4)), 0.0, _K*(0.020*_sl(t, 1, 0.3)+0.007*_sl(t, 2, 1.1))])
_rng = np.random.default_rng(7); RUN_J = {k: _rng.uniform(-1, 1, (RUN_CYC, 4))*_K for k in 'LR'}      # постановка: вбок, вперёд; подъём бедра; захлёст голени
def run_breath(t): return np.sin(2*np.pi*(RUN_CYC//2)*t/RUN_TT+0.6)         # вдох-выдох на 4 шага
def run_look(t):                                                          # взгляд на экран и обратно
    if RUN_CARD: return 0.0
    q = lambda x: x*x*x*(x*(6*x-15)+10); return q(np.clip((t-2.2)/0.6, 0, 1))*(1-q(np.clip((t-3.7)/0.7, 0, 1)))
def run_body(ph, y0, t=None):
    c = np.cos(2*np.pi*(ph+0.02)); s = np.cos(2*np.pi*(ph-RUN_ST/2)); c2 = np.cos(4*np.pi*(ph-0.20))        # c: левая нога впереди; s: опора на левой; c2: середина каждой опоры
    d, b, g, m = (np.zeros(3), 0.0, 0.0, 1.0) if t is None else (run_drift(t), run_breath(t), run_look(t), 1+0.07*_K*_sl(t, 1, 1.0))
    cs = np.cos(2*np.pi*(ph-0.01)); yw = 0.0 if t is None else 1.8*_K*_sl(t, 1, 2.6)*(1-g)
    return dict(hips=(0.015*s+d[0], y0+run_bounce(ph), RUN_Z+d[2]), pelvis=(RUN_LEAN*0.75+0.8*c2, -7*c, 3.4*s),
                spine=(RUN_LEAN*0.40+1.6*c2+1.1*b, 19*cs*m+SH_YAW, -4.8*s), headabs=(5+10*g+1.5*np.cos(4*np.pi*(ph-0.26))+0.6*b, -1.5*cs+yw, 0.9*s), toe=4,
                clav=(1.0+1.0*b-1.5*c2-2.0*cs, 1.0+1.0*b-1.5*c2+2.0*cs), footL=(RUN_X, 0.0), footR=(-RUN_X, 0.0))
RUN_PITCH = [(0.0, -7.0), (0.045, -0.5), (0.10, 0.5), (0.16, 2.0), (0.22, 10.0), (0.29, 33.0), (0.345, 56.0), (0.44, 80.0), (0.55, 88.0), (0.66, 50.0), (0.76, 10.0), (0.87, -7.0), (0.95, -9.0)]
_rp = _per(RUN_PITCH); RUN_FIX = {}
# подъём подушечки над полотном: приземление на пятку (наклон < 0) и перекат на кончик носка (toep > 0) — по сетке кроссовка
_W0r = rig.world({}, 0); _ft = skin(_W0r, region('LeftFoot', 'LeftToe'))-RP['LeftToeBase']; _tt = skin(_W0r, region('LeftToeBase', 'LeftToe'))-RP['LeftToeBase']; _ft = _ft[_ft[:, 1] < 0.02]; _tt = _tt[_tt[:, 1] < 0.02]
_fy = _ft[:, 1].min(); _ga = np.arange(-15, 91, 1.0)
_lf = np.array([max(0.0, _fy-(_ft@Rx(q).T)[:, 1].min()) if q < 0 else max(0.0, _fy-(_tt@Rx(q).T)[:, 1].min()) for q in _ga])
def run_flex(ph):                                                         # сгиб носка относительно стопы
    if ph <= RUN_ST: return RUN_FLEX*np.tanh(max(_rp(ph), 0.0)/RUN_FLEX)
    return RUN_FLEX*np.tanh(_rp(RUN_ST)/RUN_FLEX)*(1-sm(ph, RUN_ST, RUN_ST+0.17))
def run_up(ph): p = _rp(ph); return float(np.interp(p if p < 0 else p-run_flex(ph), _ga, _lf))
def _hj(ph, y0, sd, t=None): return body_W(run_body(ph, y0, t))(sd+'UpLeg')[:3, 3]
def run_setup():
    """Высота таза — чтобы колено при касании было мягко согнуто (~160°); дальше нога на весу по углам бедра и колена."""
    Lm = LIMB[('Left', 'leg')]; la, lb = Lm['la'], Lm['lb']; Lt = np.sqrt(la*la+lb*lb-2*la*lb*np.cos(np.radians(155)))
    h = _hj(0.0, 0.0, 'Left'); a = heel_ball(np.array([RUN_X, BALL_Y+DK+run_up(0.0), h[2]+RUN_LAND]), _rp(0.0), 'Left', 4); y0 = a[1]+np.sqrt(Lt**2-(h[0]-a[0])**2-(h[2]-a[2])**2)-h[1]; TH, KN = [], []
    for ph in np.linspace(0, RUN_ST, 17):
        h = _hj(ph, y0, 'Left'); a = heel_ball(np.array([RUN_X, BALL_Y+DK+run_up(ph), run_ball(ph)]), _rp(ph), 'Left', 4); d = (a-h)[1:]; L = min(np.hypot(*d), (la+lb)*0.999); k = np.pi-np.arccos((la*la+lb*lb-L*L)/(2*la*lb)); t = np.arctan2(d[1], -d[0])+np.arcsin(lb*np.sin(k)/L)
        TH.append((ph, np.degrees(t))); KN.append((ph, np.degrees(k)))
    print('  run: hips y %.3f, thigh %s knee flexion %s' % (y0, [round(v) for _, v in TH[::4]], [round(v) for _, v in KN[::4]]))
    TH += [(0.44, -13.0), (0.54, 8.0), (0.66, 34.0), (0.77, 46.0), (0.88, 39.0)]; KN += [(0.44, 62.0), (0.55, 101.0), (0.65, 110.0), (0.76, 87.0), (0.88, 35.0), (0.95, 18.0)]
    return y0, _per(TH), _per(KN)
RUN_Z0 = 0.0
def run_ball(ph): return RUN_Z0+RUN_LAND-RUN_V*RUN_T*ph                     # опорная стопа едет вместе с полотном
RUN_Z0 = _hj(0.0, 0.9, 'Left')[2]; RUN_Y0, _rt, _rk = run_setup()
def run_land(k, sg, n):                                                    # где стопа шага n касается полотна (x, z)
    j = RUN_J[k][n % RUN_CYC]; d = run_drift((n-(0.0 if k == 'L' else 0.5))*RUN_T); return sg*RUN_X+d[0]+0.007*j[0], RUN_Z0+RUN_LAND+d[2]+0.007*j[1]
def run_stance(k, sg, n, ph): x, z = run_land(k, sg, n); return np.array([x, BALL_Y+DK+run_up(ph), z-RUN_V*RUN_T*ph])
def run_swing(k, sd, sg, ph, h, x, n):                                     # голеностоп на весу из углов бедра и колена
    Lm = LIMB[('Left', 'leg')]; la, lb = Lm['la'], Lm['lb']; j = RUN_J[k][n % RUN_CYC]; w = np.sin(np.pi*np.clip((ph-RUN_ST)/(1-RUN_ST), 0, 1))**2
    t, q = np.radians(_rt(ph)+2.2*j[2]*w), np.radians(_rk(ph)+4.0*j[3]*w); a = h+la*np.array([0, -np.cos(t), np.sin(t)])+lb*np.array([0, -np.cos(t-q), np.sin(t-q)]); a[0] = x+sg*0.008*w; return a
def run_fn(P):
    t = P['t']; cy = t/RUN_T; ph0 = cy % 1; B0 = run_body(ph0, RUN_Y0, t); P.update(B0)
    for k, sd, sg, dp in (('L', 'Left', 1, 0.0), ('R', 'Right', -1, 0.5)):
        n = int(np.floor(cy+dp+1e-9)); ph = min(max(cy+dp-n, 0.0), 1.0); pit = _rp(ph); yaw = 4; ank = lambda b, p: heel_ball(b, p, sd, yaw)
        if ph <= RUN_ST: b = run_stance(k, sg, n, ph)
        else:                                                              # мах: начало и конец точно совпадают с опорой — без рывка при отрыве и касании
            tb = lambda q: (n-dp+q)*RUN_T; e = 0.012
            def gap(q, m, f):                                              # расхождение маха и опоры и его скорость
                hq = _hj((q-dp) % 1, RUN_Y0, sd, tb(q)); return ank(run_stance(k, sg, m, q if m == n else q-1), _rp(q))-run_swing(k, sd, sg, q, hq, 0.0, n)
            key = (k, n % RUN_CYC)
            if key not in RUN_FIX:
                o0, o1 = gap(RUN_ST, n, 0), gap(RUN_ST-e, n, 0); l0, l1 = gap(1.0, n+1, 0), gap(1.0+e, n+1, 0); RUN_FIX[key] = _H([RUN_ST, 1.0], np.array([o0, l0]), np.array([(o0-o1)/e, (l1-l0)/e]))
            a = run_swing(k, sd, sg, ph, _hj(ph0, RUN_Y0, sd, t), 0.0, n)+RUN_FIX[key](ph); b = a+Ry(yaw*sg)@Rx(pit)@(RP[sd+'ToeBase']-RP[sd+'Foot'])
        P['foot'+k] = (b[0], b[2], pit, b[1]-BALL_Y); P['toep'+k] = pit-run_flex(ph); P['knee'+k] = np.array([sg*0.06, 0, 1.0])
        m = 1+0.07*_K*_sl(t, 1, 1.0+0.9*dp); c = np.cos(2*np.pi*(ph+0.015)); cl = np.cos(2*np.pi*(ph-0.035)); A = -15-32*c*m+2.5*np.cos(4*np.pi*ph); B = A+90-14*cl        # рука навстречу ноге: сзади локоть раскрывается, впереди сгибается
        n_ = len(WARN); curl_fk(P, k, A, B, 19+9*c, -0.08+0.23*c); del WARN[n_:]; P['palm'+k] = nz(np.array([-sg*0.92, -0.38, 0.05])); P['wrist'+k] = 5*np.sin(2*np.pi*(ph-0.05))
    return P
from scipy.interpolate import CubicHermiteSpline as _H
for _h in HANDS.values():                                                  # свободный кулак: пальцы собраны, но не сжаты
    if isinstance(_h, dict) and 'poses' in _h:
        _h['poses']['loose'] = {}
        for _b, _a in _h['poses']['fist'].items(): _a, _r = np.array(_a, float), np.array(_h['poses']['relax'][_b], float); _r = _r if _a@_r >= 0 else -_r; _v = _a*0.68+_r*0.32; _h['poses']['loose'][_b] = (_v/np.linalg.norm(_v)).tolist()
_fps, FPS = FPS, RUN_FPS                                                    # бег быстрый — 60 кадров в секунду
animate('treadmill_run', [(0, dict(s=0)), (RUN_TT, dict(s=1))], props_fn=tread_props, hand='loose', fn=run_fn, live=False)
FPS = _fps

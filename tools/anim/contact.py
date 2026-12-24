# Касание снарядов с настоящей поверхностью тела (по вершинам кожи, а не по «толщине костей»)
# и правки мокап-клипов: штанга на трапециях, гиря стоит на полу.
# Выполняется внутри build2.py (exec), до сборки клипов.
BAR_R = 0.014
_ps = dst.meshes[dst.nodes[[i for i, n in enumerate(dst.nodes) if n.skin is not None][0]].mesh].primitives
def _rd(i):
    a = dst.accessors[i]; bv = dst.bufferViews[a.bufferView]; n = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a.type]
    dt = np.dtype({5126: '<f4', 5123: '<u2', 5121: 'u1'}[a.componentType]); off = (bv.byteOffset or 0)+(a.byteOffset or 0)
    return np.ndarray((a.count, n), dt, bytes(blob[off:off+(bv.byteStride or dt.itemsize*n)*a.count]), 0, (bv.byteStride or dt.itemsize*n, dt.itemsize)).copy()
SK_V = np.concatenate([_rd(p.attributes.POSITION) for p in _ps]); SK_J = np.concatenate([_rd(p.attributes.JOINTS_0) for p in _ps]).astype(int)
SK_W = np.concatenate([_rd(p.attributes.WEIGHTS_0) for p in _ps]).astype(float); SK_W /= SK_W.sum(1, keepdims=True)
SK_IBM = _rd(dst.skins[0].inverseBindMatrices).reshape(-1, 4, 4).transpose(0, 2, 1)
SK_N = [short(dst.nodes[j].name) for j in dst.skins[0].joints]
def region(*names):
    ids = [i for i, n in enumerate(SK_N) if any(n.endswith(q) or n.startswith(q) for q in names)]
    return (SK_W*np.isin(SK_J, ids)).sum(1) > 0.5
R_LEGS = region('UpLeg', 'Leg'); R_TRUNK = region('Hips', 'Spine', 'Neck', 'LeftShoulder', 'RightShoulder'); R_ARMS = region('LeftArm', 'RightArm')
def skin(W, sel):
    A = np.stack([W(n) for n in SK_N])@SK_IBM; h = np.c_[SK_V[sel], np.ones(sel.sum())]
    return np.einsum('nk,nkij,nj->ni', SK_W[sel], A[SK_J[sel]], h)[:, :3]
def touch(V, p, d, xlim, r=BAR_R+0.002):
    """Гриф (ось X) подводят к телу против направления d: на сколько от точки p он остановится, коснувшись кожи."""
    d = np.array([0, d[1], d[2]], float); d /= np.linalg.norm(d); e = np.array([0, -d[2], d[1]])
    q = V[np.abs(V[:, 0]) < xlim]-np.asarray(p, float); a = q@d; b = q@e; m = np.abs(b) < r
    return (a[m]+np.sqrt(r*r-b[m]**2)).max() if m.any() else 0.0

def _nz(v): return np.asarray(v, float)/np.linalg.norm(v)
def bend_to(clip, f, chain, target, pole=None):
    """Двухзвенная цепь (плечо-локоть-кисть / бедро-колено-стопа) → конец в target; кручение костей и мировой
    поворот кисти/стопы сохраняются."""
    a, b, c = chain; W = rig.world(clip, f); S, M, E = (W(n)[:3, 3] for n in chain); Rc = wrot(W(c))
    la, lb = np.linalg.norm(M-S), np.linalg.norm(E-M); d = target-S; L = np.clip(np.linalg.norm(d), abs(la-lb)+1e-3, (la+lb)*0.9995); u = _nz(d)
    v = (M-S) if pole is None else np.asarray(pole, float); v = _nz(v-np.dot(v, u)*u)
    ca = (la*la+L*L-lb*lb)/(2*la*L); M2 = S+la*(ca*u+np.sqrt(max(0, 1-ca*ca))*v); E2 = S+u*L
    set_world_delta(clip, f, a, rot_between(M-S, M2-S), W); W = rig.world(clip, f)
    set_world_delta(clip, f, b, rot_between(W(c)[:3, 3]-W(b)[:3, 3], E2-W(b)[:3, 3]), W)
    keep_world(clip, f, c, Rc)
def keep_world(clip, f, bone, R):
    P = wrot(rig.world(clip, f)(short(dst.nodes[rig.parent[rig.idx[bone]]].name))); clip[bone]['rotation'][f] = mat2q(P.T@R)
def _writable(clip, N):
    for b, d in clip.items():
        for k in d: d[k] = np.array(d[k][:N], float)
def rax(deg): a = np.radians(deg); return np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])

def fix_back_squat(clip, N, half=0.40):
    """Гриф лежит на трапециях (место на спине постоянное), кисти держат его, локти под грифом."""
    _writable(clip, N); loc = []
    for f in range(N):
        W = rig.world(clip, f); T = W('Spine2'); up = _nz(W('Neck')[:3, 3]-W('Spine')[:3, 3]); back = _nz(np.cross(up, [1, 0, 0]))
        p = (W('LeftArm')[:3, 3]+W('RightArm')[:3, 3])/2+up*BS_UP; d = back
        V = skin(W, R_TRUNK); V[:, 0] -= p[0]
        c = p+_nz([0, back[1], back[2]])*touch(V, [0, p[1], p[2]], back, 0.14)
        loc.append(np.linalg.inv(T)@np.r_[c, 1])
    loc = np.median(loc, 0); t = []
    for f in range(N):
        W = rig.world(clip, f); c = (W('Spine2')@loc)[:3]; t.append(c)
        sh = W('LeftArm')[:3, 3]-W('RightArm')[:3, 3]; ax = _nz([sh[0], 0, sh[2]*0.5])
        up = _nz(W('Neck')[:3, 3]-W('Spine')[:3, 3]); back = _nz(np.cross(up, [1, 0, 0]))
        for sd, sg in (('Left', 1), ('Right', -1)):
            # кулак: ось хвата строго вдоль грифа, мировой поворот кисти из мокапа
            Wh = W(sd+'Hand'); g = hax(Wh, sd); g = g*np.sign(np.dot(g, ax))
            Rh = rot_between(g, ax)@wrot(Wh); keep_world(clip, f, sd+'Hand', Rh); W1 = rig.world(clip, f)
            off = np.mean([W1(sd+'Hand'+q)[:3, 3] for q in GRIP], 0)-W1(sd+'Hand')[:3, 3]
            bend_to(clip, f, (sd+'Arm', sd+'ForeArm', sd+'Hand'), c+ax*sg*half-off, pole=-up*1.0+back*0.55+np.array([sg*0.35, 0, 0]))
    print('  back squat: bar on traps, local', loc[:3].round(3))
    r = []
    for f in range(N):
        W = rig.world(clip, f); sh = W('LeftArm')[:3, 3]-W('RightArm')[:3, 3]; r.append(look(-_nz([sh[0], 0, sh[2]*0.5])))
    return [(BAR, 'show', None), (BAR, 'translation', t), (BAR, 'rotation', fix_sign(r))]
BS_UP = 0.065                                             # высота грифа над плечевыми суставами

def kb_pose(clip, f):
    W = rig.world(clip, f); p = lambda n: W(n)[:3, 3]; fist = lambda sd: np.mean([p(sd+'Hand'+g) for g in GRIP], 0)
    gl, gr = fist('Left'), fist('Right'); h = (gl+gr)/2; down = _nz(h-(p('LeftArm')+p('RightArm'))/2)
    return h, look(gr-gl, -down), h[1]+qmat(look(gr-gl, -down))[1, 1]*-0.125-0.088         # низ шара
def raise_trunk(clip, f, phi):
    """Разогнуть корпус в тазобедренных на phi°; стопы на месте, руки висят так же, как висели."""
    W = rig.world(clip, f); keep = {b: wrot(W(b)) for b in ('LeftArm', 'RightArm')}; ank = {s_: W(s_+'Foot')[:3, 3].copy() for s_ in ('Left', 'Right')}
    ft = {s_: wrot(W(s_+'Foot')) for s_ in ank}; kn = {s_: W(s_+'Leg')[:3, 3]-(W(s_+'UpLeg')[:3, 3]+W(s_+'Foot')[:3, 3])/2 for s_ in ank}
    lg = {s_: wrot(W(s_+'UpLeg')) for s_ in ank}
    set_world_delta(clip, f, 'Hips', rax(-phi), W)
    for s_ in ank:
        keep_world(clip, f, s_+'UpLeg', lg[s_]); bend_to(clip, f, (s_+'UpLeg', s_+'Leg', s_+'Foot'), ank[s_], pole=kn[s_]); keep_world(clip, f, s_+'Foot', ft[s_])
    for b in keep: keep_world(clip, f, b, keep[b])
def fix_kettlebell(clip, N, floor=0.002):
    """Внизу гиря стоит на полу: корпус разгибается ровно настолько, чтобы шар касался пола."""
    _writable(clip, N); low = [kb_pose(clip, f)[2] for f in range(N)]; f0 = int(np.argmin(low)); lo, hi = -15.0, 30.0
    import copy
    for _ in range(22):
        m = (lo+hi)/2; c = copy.deepcopy(clip); raise_trunk(c, f0, m)
        if kb_pose(c, f0)[2] < floor: lo = m
        else: hi = m
    span = 0.45; x = np.clip((np.array(low)-low[f0])/span, 0, 1); w = 1-x*x*(3-2*x)
    for f in range(N): raise_trunk(clip, f, hi*w[f])
    out = [kb_pose(clip, f) for f in range(N)]
    print('  kettlebell: trunk %.1f°, ball bottom %.3f → %.3f' % (hi, low[f0], min(o[2] for o in out)))
    return [(KB, 'show', None), (KB, 'translation', [o[0] for o in out]), (KB, 'rotation', fix_sign([o[1] for o in out]))]

# ---------- мокап-приседания: опорная стопа стоит на полу всей подошвой и не скользит ----------
def _env(v, wide=5, sig=3.0):
    """Плавная огибающая сверху по петле: не меньше v ни в одном кадре и без рывков."""
    v = np.maximum(np.asarray(v, float), 0); n = len(v)-1; u = np.maximum(v[:n], np.r_[v[n], v[1:n]])   # первый и последний кадр петли совпадают
    m = np.max([np.roll(u, k) for k in range(-wide, wide+1)], 0)
    g = np.exp(-0.5*(np.arange(-3*wide, 3*wide+1)/sig)**2); g[np.abs(np.arange(-3*wide, 3*wide+1)) > wide] = 0; g /= g.sum()
    s = sum(w*np.roll(m, k-3*wide) for k, w in enumerate(g)); return np.r_[s, s[0]]
def _part(R, w):
    """Доля w поворота R."""
    q = mat2q(R); q = q if q[3] >= 0 else -q; a = 2*np.arccos(np.clip(q[3], -1, 1)); s = np.sin(a/2)
    if s < 1e-7: return np.eye(3)
    return qmat(np.r_[q[:3]/s*np.sin(a*w/2), np.cos(a*w/2)])
def _yaw(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
R_FOOT = {sd: region(sd+'Foot', sd+'Toe') for sd in ('Left', 'Right')}
def plant_feet(clip, N, ramp=8, straight=0.995, still=0.006):
    _writable(clip, N); WS = [rig.world(clip, f) for f in range(N)]; T = {}; old = {}
    for sd in ('Left', 'Right'):
        a0, b0 = REST(sd+'Foot')[:3, 3], REST(sd+'ToeBase')[:3, 3]; y0 = np.arctan2(*(b0-a0)[[0, 2]])
        ball = np.array([W(sd+'ToeBase')[:3, 3] for W in WS]); ank = np.array([W(sd+'Foot')[:3, 3] for W in WS])
        h = np.array([skin(W, R_FOOT[sd])[:, 1].min() for W in WS]); on = h < 0.022; c0 = np.median(ball[on], 0)
        on &= np.hypot(*(ball-c0)[:, [0, 2]].T) < 0.05
        sp = np.r_[ball[-2:-1], ball, ball[1:2]]; on &= np.maximum(np.linalg.norm(sp[1:-1]-sp[:-2], axis=1), np.linalg.norm(sp[2:]-sp[1:-1], axis=1)) < still   # стопа уже остановилась
        yaw = np.arctan2(ball[:, 0]-ank[:, 0], ball[:, 2]-ank[:, 2]); Y = _yaw(np.median(yaw[on])-y0); c = np.median(ball[on], 0)
        A = np.array([c[0], b0[1], c[2]])+Y@(a0-b0); Rf, Rt = Y@wrot(REST(sd+'Foot')), Y@wrot(REST(sd+'ToeBase'))
        idx = np.where(on)[0]; T[sd] = []
        for f in range(N):
            d = np.abs(idx-f); d = np.minimum(d, N-1-d); e = idx[np.argmin(d)]; w = max(0, 1-d.min()/ramp); w = w*w*(3-2*w)
            cf, ct = wrot(WS[f](sd+'Foot')), wrot(WS[f](sd+'ToeBase')); ef, et = wrot(WS[e](sd+'Foot')), wrot(WS[e](sd+'ToeBase'))
            T[sd].append((ank[f]+w*(A-ank[e]), _part(Rf@ef.T, w)@cf, _part(Rt@et.T, w)@ct, w))
        old[sd] = [(W(sd+'Leg')[:3, 3]-(W(sd+'UpLeg')[:3, 3]+W(sd+'Foot')[:3, 3])/2) for W in WS]
        print('  %s foot planted %d/%d frames, lift %.0f mm, slide %.0f mm' % (sd, on.sum(), N, h[on].max()*1000, np.ptp(ball[on], 0)[[0, 2]].max()*1000))
    drop = np.zeros(N)                                    # если нога не дотягивается до пола — таз чуть ниже
    for f in range(N):
        for sd in T:
            if T[sd][f][3] <= 0: continue
            h_, k_, a_ = (WS[f](sd+b)[:3, 3] for b in ('UpLeg', 'Leg', 'Foot')); L = (np.linalg.norm(k_-h_)+np.linalg.norm(a_-k_))*straight; t = T[sd][f][0]
            v = np.sqrt(max(0, L*L-(h_[0]-t[0])**2-(h_[2]-t[2])**2)); drop[f] = max(drop[f], (h_[1]-t[1]-v)*T[sd][f][3])
    clip['Hips']['translation'][:, 1] -= _env(drop)/S_ROOT
    for f in range(N):
        for sd in T:
            t, Rf, Rt, w = T[sd][f]
            if w <= 0: continue
            W = rig.world(clip, f); v = old[sd][f]; fwd = np.array([0, 0, 0.03])
            bend_to(clip, f, (sd+'UpLeg', sd+'Leg', sd+'Foot'), t, pole=v+fwd); keep_world(clip, f, sd+'Foot', Rf); keep_world(clip, f, sd+'ToeBase', Rt)
    print('  hips lowered up to %.0f mm' % (drop.max()*1000))

# ---------- присед со штангой над головой: гриф горизонтален, руки прямые, кисть продолжает предплечье ----------
def straighten_top(clip, N, rest=2.0):
    """В верхней точке корпус выпрямляется: в записи он остаётся наклонён вперёд."""
    y = np.array([rig.world(clip, f)('Hips')[1, 3] for f in range(N)]); h = (y-y.min())/np.ptp(y); w = np.clip((h-0.45)/0.55, 0, 1); w = w*w*(3-2*w); mx = 0
    for f in range(N):
        W = rig.world(clip, f); v = W('Spine2')[:3, 3]-W('Hips')[:3, 3]; a = w[f]*(np.degrees(np.arctan2(v[2], v[1]))-rest); mx = max(mx, a)
        if abs(a) < 0.01: continue
        Rn = wrot(W('Neck')); half = np.radians(a)/2/2
        for b in ('Spine', 'Spine1'): set_world_delta(clip, f, b, qmat(np.array([-np.sin(half), 0, 0, np.cos(half)])), rig.world(clip, f))
        hq = np.radians(a*0.3)/2; keep_world(clip, f, 'Neck', qmat(np.array([-np.sin(hq), 0, 0, np.cos(hq)]))@Rn)
    print('  overhead: top trunk straightened by %.1f°' % mx)
def fix_overhead(clip, N, ext=12.0, XS=None, CZ=None):
    bx = np.zeros(N)
    _writable(clip, N)
    if CZ is None: CZ = np.array([(g['gl']+g['gr'])[2]/2 for g in grips(clip, N)]); straighten_top(clip, N)
    G = grips(clip, N); half = np.median([np.linalg.norm(g['gl']-g['gr'])/2 for g in G]); C = np.array([(g['gl']+g['gr'])/2 for g in G]); C[:, 2] = CZ
    n = N-1; k = np.exp(-0.5*(np.arange(-6, 7)/2.5)**2); k /= k.sum()
    C = np.array([sum(w*C[(f+i-6) % n] for i, w in enumerate(k)) for f in range(n)]+[None][:0]); C = np.r_[C, C[:1]]; sm = np.array([(g['sh'][0]) for g in G]); sm = np.array([sum(w*sm[(f+i-6) % n] for i, w in enumerate(k)) for f in range(n)]); C[:, 0] = np.r_[sm, sm[:1]]   # гриф по центру плеч
    if XS is None: print('  overhead: shoulders sway %.0f mm' % (np.ptp(sm)*1000))
    t = []; X = np.array([1.0, 0, 0])
    for f in range(N):
        off = {}
        for it in range(6):                               # кисть зависит от предплечья — несколько приближений
            W = rig.world(clip, f)
            for sd, sg in (('Left', 1), ('Right', -1)):
                S, E, H = (W(sd+b)[:3, 3] for b in ('Arm', 'ForeArm', 'Hand')); l = _nz(H-E)
                h0 = wrot(REST(sd+'Hand'))@np.array(HANDS[sd]['dir'])
                x0 = hax(REST(sd+'Hand'), sd); h0 = _nz(h0-np.dot(x0, h0)*x0); p0 = PALM[sd]; s0 = np.sign(np.dot(np.cross(h0, x0), p0))
                up = _nz([0, l[1], l[2]]); up = rax(-ext)@up               # ладонь чуть назад, гриф над запястьем
                x1 = X*s0*np.sign(np.dot(np.cross(up, X), [0, 0.3, 1.0]))  # ладони вперёд-вверх
                F0 = np.stack([h0, x0, np.cross(h0, x0)], 1); F1 = np.stack([up, x1, np.cross(up, x1)], 1); Rh = F1@F0.T@wrot(REST(sd+'Hand'))
                keep_world(clip, f, sd+'Hand', Rh); W1 = rig.world(clip, f)
                off[sd] = np.mean([W1(sd+'Hand'+q)[:3, 3] for q in GRIP], 0)-W1(sd+'Hand')[:3, 3]
                L = np.linalg.norm(E-S)+np.linalg.norm(H-E); q = np.array([C[f, 0]+sg*half, 0, C[f, 2]])-off[sd]-S
                off[sd+'f'] = lambda x, S=S, o=off[sd], L=L, sg=sg: S[1]+o[1]+np.sqrt(max(0, (L*0.9985)**2-(x+sg*half-o[0]-S[0])**2-(C[f, 2]-o[2]-S[2])**2))
            lo, hi = C[f, 0]-0.12, C[f, 0]+0.12
            for _ in range(30):                                            # обе руки одинаково прямые
                m = (lo+hi)/2
                if off['Leftf'](m) > off['Rightf'](m): lo = m
                else: hi = m
            bx[f] = (lo+hi)/2 if XS is None else XS[f]; y = min(off['Leftf'](bx[f]), off['Rightf'](bx[f]))                           # руки прямые, гриф на одной высоте
            for sd, sg in (('Left', 1), ('Right', -1)):
                W = rig.world(clip, f); Rh = wrot(W(sd+'Hand'))
                bend_to(clip, f, (sd+'Arm', sd+'ForeArm', sd+'Hand'), np.array([bx[f]+sg*half, y, C[f, 2]])-off[sd], pole=(sg*1.0, -0.3, -0.6)); keep_world(clip, f, sd+'Hand', Rh)
        for sd in ('Left', 'Right'):                                       # поворот кисти делят предплечье и запястье
            W = rig.world(clip, f); l = _nz(W(sd+'Hand')[:3, 3]-W(sd+'ForeArm')[:3, 3]); Rh = wrot(W(sd+'Hand'))
            nat = wrot(W(sd+'ForeArm'))@wrot(REST(sd+'ForeArm')).T@wrot(REST(sd+'Hand')); q = mat2q(Rh@nat.T); q = q if q[3] >= 0 else -q
            a = 2*np.arctan2(np.dot(q[:3], l), q[3]); a = (a+np.pi) % (2*np.pi)-np.pi
            set_world_delta(clip, f, sd+'ForeArm', qmat(np.r_[l*np.sin(a*0.3), np.cos(a*0.3)]), W); keep_world(clip, f, sd+'Hand', Rh)
            if f == 0: print('  overhead %s: forearm twist %.0f°' % (sd, np.degrees(a)))
        t.append([bx[f], y, C[f, 2]])
    if XS is None:                                                 # второй проход: сглаженное положение грифа по X
        xs = np.array([sum(w*bx[(f+i-6) % n] for i, w in enumerate(k)) for f in range(n)]); print('  overhead: bar x', (xs[::8]*1000).round(0)); return fix_overhead(clip, N, ext, np.r_[xs, xs[:1]], CZ)
    ang = [np.degrees(np.arccos(np.clip(np.dot(_nz(W(a+'Arm')[:3, 3]-W(a+'ForeArm')[:3, 3]), _nz(W(a+'Hand')[:3, 3]-W(a+'ForeArm')[:3, 3])), -1, 1))) for f in range(0, N, 4) for W in [rig.world(clip, f)] for a in ('Left', 'Right')]; print('  overhead elbows', np.round(ang).astype(int).tolist())
    g = grips(clip, N); e = max(np.linalg.norm(np.cross((q['gl']+q['gr'])/2-np.array(p), X)) for q, p in zip(g, t)); print('  overhead: bar off fists %.1f mm, half grip %.2f' % (e*1000, half))
    return [(BAR, 'show', None), (BAR, 'translation', t), (BAR, 'rotation', [look(-X)]*N)]

# ---------- кисти и гантели не входят в бёдра ----------
from scipy.spatial import cKDTree
SK_NR = np.concatenate([_rd(p.attributes.NORMAL) for p in _ps]).astype(float); R_THIGH = region('UpLeg', 'Leg', 'Hips'); R_HAND = {sd: region(sd+'Hand') for sd in ('Left', 'Right')}
_a = np.arange(0, 360, 30)*np.pi/180
DB_PTS = np.array([[x, 0.048*np.cos(a), 0.048*np.sin(a)] for x in (-0.145, -0.11, -0.075, 0.075, 0.11, 0.145) for a in _a]+[[x, 0.015*np.cos(a), 0.015*np.sin(a)] for x in (-0.05, 0, 0.05) for a in _a])
def skin_n(W, sel):
    A = np.stack([W(n) for n in SK_N])@SK_IBM; n = np.einsum('nk,nkij,nj->ni', SK_W[sel], A[SK_J[sel]][:, :, :3, :3], SK_NR[sel]); return skin(W, sel), n/np.linalg.norm(n, axis=1, keepdims=True)
def inside(tree, n, q):
    """Насколько точки q входят в тело (м); < 0 — зазор."""
    d, i = tree.query(q, distance_upper_bound=0.15); ok = np.isfinite(d); i = i[ok]
    return np.einsum('ij,ij->i', tree.data[i]-q[ok], n[i]).max() if ok.any() else -0.15
def outside_x(V, q, sg, tol=0.012):
    """На сколько сдвинуть точки q вбок (по X), чтобы они вышли за поверхность тела на своей высоте."""
    V = V[V[:, 0]*sg > 0]; t = cKDTree(V[:, 1:]); m = -1.0
    for p, ids in zip(q, t.query_ball_point(q[:, 1:], tol)):
        if ids: m = max(m, (V[ids, 0]*sg).max()-p[0]*sg)
    return m
_h6 = np.radians(np.arange(6)*60+30)
BDB_PTS = np.array([[x, r*np.cos(a), r*np.sin(a)] for x in (-0.166, -0.118, -0.070, 0.070, 0.118, 0.166) for r in (0.082, 0.071) for a in np.r_[_h6, _h6+np.radians(30)]])
MDB_PTS = np.array([[x, r*np.cos(a), r*np.sin(a)] for x in (-0.147, -0.107, -0.067, 0.067, 0.107, 0.147) for r in (0.064, 0.055) for a in np.r_[_h6, _h6+np.radians(30)]])
def clear_hands(clip, N, dumbbells=False, gap=0.005, iters=7, pts=None):
    """Отвести руки в стороны ровно настолько, чтобы кисть (и гантель) не входили в бедро."""
    _writable(clip, N); need = {sd: np.zeros(N) for sd in ('Left', 'Right')}; base = [rig.world(clip, f) for f in range(N)]; first = {}
    B = [skin_n(W, R_THIGH) for W in base]; B = [(cKDTree(P), n) for P, n in B]      # ноги от рук не зависят
    H0 = {sd: [W(sd+'Hand')[:3, 3].copy() for W in base] for sd in need}
    for it in range(iters):
        worst = 0
        G = grips(clip, N) if dumbbells else None
        for sd, sg in (('Left', 1), ('Right', -1)):
            r = np.zeros(N)
            for f in range(N):
                W = rig.world(clip, f); q = skin(W, R_HAND[sd])
                if dumbbells: g = G[f]; k = sd[0].lower(); q = np.r_[q, (DB_PTS if pts is None else pts)@qmat(look(g['a'+k])).T+g['g'+k]]
                r[f] = inside(*B[f], q)+gap
                if r[f] > 0: r[f] = np.clip(outside_x(B[f][0].data, q, sg)+gap, 0, r[f])      # не дальше, чем нужно вбок
            if it == 0: first[sd] = r.max()-gap
            worst = max(worst, r.max()-0.0); need[sd] = need[sd]+np.maximum(r, 0)*1.1
            push = _env(need[sd], 6, 3.5)
            for f in range(N):
                if push[f] > 1e-4: bend_to(clip, f, (sd+'Arm', sd+'ForeArm', sd+'Hand'), H0[sd][f]+np.array([sg*push[f], 0, 0]))
        if worst < 1e-3: break
    print('  hands: were %.0f / %.0f mm inside, moved out %.0f / %.0f mm, iterations %d' % (first['Left']*1000, first['Right']*1000, _env(need['Left']).max()*1000, _env(need['Right']).max()*1000, it+1))

# ---------- руки на поясе ----------
def hands_on_hips(clip, N, up=0.085, fwd=0.012):
    """Ладони лежат на талии (по коже), пальцы вперёд, большой палец назад-вверх; кисти едут вместе с тазом, локти в стороны."""
    _writable(clip, N); W0 = rig.world(clip, 0); H0 = W0('Hips'); hR = wrot(H0); hp = H0[:3, 3]; loc = {}
    P0, n0 = skin_n(W0, R_TRUNK); tr = cKDTree(P0)
    for sd, sg in (('Left', 1), ('Right', -1)):
        d = _nz([-sg*0.16, -0.40, 0.85]); n = _nz([-sg*1.0, -0.10, -0.08]); n = _nz(n-np.dot(n, d)*d)
        ld, lp = (np.array(HANDS[sd][q]) for q in ('dir', 'palm')); lp = _nz(lp-np.dot(lp, ld)*ld)
        R = np.stack([d, n, np.cross(d, n)], 1)@np.stack([ld, lp, np.cross(ld, lp)], 1).T
        keep_world(clip, 0, sd+'Hand', R); W = rig.world(clip, 0); q = skin(W, R_HAND[sd])-W(sd+'Hand')[:3, 3]; mid = q.mean(0)
        x = 0.34
        while x > 0.05:                                              # подводим ладонь сбоку до касания
            w = np.array([sg*x, hp[1]+up, hp[2]+fwd])-mid*[0, 1, 1]
            if inside(tr, n0, q+w) > 0.009: break
            x -= 0.002
        loc[sd] = (hR.T@(w-hp), hR.T@R); print('  hands on hips', sd, 'wrist x %.3f' % x)
    for f in range(N):
        W = rig.world(clip, f); Hr = wrot(W('Hips')); h = W('Hips')[:3, 3]
        for sd, sg in (('Left', 1), ('Right', -1)):
            bend_to(clip, f, (sd+'Arm', sd+'ForeArm', sd+'Hand'), h+Hr@loc[sd][0], pole=Hr@np.array([sg*1.0, -0.15, -0.55])); Rh = Hr@loc[sd][1]
            W = rig.world(clip, f); l = _nz(W(sd+'Hand')[:3, 3]-W(sd+'ForeArm')[:3, 3])
            nat = wrot(W(sd+'ForeArm'))@wrot(REST(sd+'ForeArm')).T@wrot(REST(sd+'Hand')); q = mat2q(Rh@nat.T); q = q if q[3] >= 0 else -q
            a = 2*np.arctan2(np.dot(q[:3], l), q[3]); a = (a+np.pi) % (2*np.pi)-np.pi
            set_world_delta(clip, f, sd+'ForeArm', qmat(np.r_[l*np.sin(a*0.3), np.cos(a*0.3)]), W); keep_world(clip, f, sd+'Hand', Rh)
            if f == 0: print('   twist %.0f' % np.degrees(a))

# ---------- кисть ровно поперёк грифа (клипы из записи движения) ----------
def align_hands(clip, N, ax=None):
    """Поворачивает кисти так, чтобы гриф лежал вдоль ладони; центр хвата остаётся на месте."""
    _writable(clip, N); mx = 0
    for f in range(N):
        W = rig.world(clip, f); gl, gr = W('LeftHandGrip')[:3, 3].copy(), W('RightHandGrip')[:3, 3].copy(); d = _nz(gl-gr) if ax is None else _nz(ax)
        for sd, g0 in (('Left', gl), ('Right', gr)):
            W = rig.world(clip, f); g = hax(W(sd+'Hand'), sd); e = d*np.sign(np.dot(g, d)); mx = max(mx, np.degrees(np.arccos(np.clip(np.dot(g, e), -1, 1))))
            Rh = rot_between(g, e)@wrot(W(sd+'Hand')); keep_world(clip, f, sd+'Hand', Rh); W = rig.world(clip, f)
            bend_to(clip, f, (sd+'Arm', sd+'ForeArm', sd+'Hand'), g0-(W(sd+'HandGrip')[:3, 3]-W(sd+'Hand')[:3, 3]))
    print('  hands aligned to bar, max turn %.0f°' % mx)

# ---------- подтягивания: работа корпуса, ноги почти прямые ----------
def pullup_body(clip, N):
    """Внизу тело вытянуто; на подъёме грудь идёт к перекладине, корпус отклоняется, ноги чуть отстают и сгибаются только у верхней точки."""
    from scipy.ndimage import gaussian_filter1d as gf
    y = gf(np.array([rig.world(clip, f)('Hips')[1, 3] for f in range(N)]), 2, mode='nearest'); h = (y-y.min())/np.ptp(y); v = gf(np.gradient(h), 5, mode='nearest'); v /= np.abs(v).max(); lag = np.roll(v, 5); lag[:5] = v[0]*0
    win = np.minimum(1, np.minimum(np.arange(N), N-1-np.arange(N))/8.0); v = v*win; lag = lag*win; H = np.array(clip['Hips']['translation'], float)
    for f in range(N):
        a = 5*h[f]+4*v[f]; W = rig.world(clip, f); set_world_delta(clip, f, 'Hips', rax(-a), W); H[f, 2] += (0.05*h[f]+0.030*v[f])/S_ROOT; clip['Hips']['translation'] = H
        top = h[f]**3; th = 3+15*top+7*lag[f]; kn = 7+36*top+4*abs(lag[f]); ft = 52
        for sd, sg in (('Left', 1), ('Right', -1)):
            for b, c, ang in (('UpLeg', 'Leg', th), ('Leg', 'Foot', th-kn), ('Foot', 'ToeBase', th-kn+90-ft)):
                W = rig.world(clip, f); r = np.radians(ang); d = _nz([sg*(0.05 if b != 'Foot' else 0.10), -np.cos(r), np.sin(r)]); set_world_delta(clip, f, sd+b, rot_between(W(sd+c)[:3, 3]-W(sd+b)[:3, 3], d), W)
    print('  pullup body: trunk moves, knees', 180-7, '..', 180-43)

# ---------- подтягивания: ладони не скользят по перекладине, внизу руки прямые ----------
def pin_pullup(clip, N, straight=172):
    G = grips(clip, N); x = np.mean([(g['gl'][0]-g['gr'][0])/2 for g in G]); c = np.mean([(g['gl']+g['gr'])/2 for g in G], 0); T = {'Left': np.array([x, c[1], c[2]]), 'Right': np.array([-x, c[1], c[2]])}
    def elbow(f): W = rig.world(clip, f); return np.mean([np.degrees(np.arccos(np.dot(_nz(W(a+'Arm')[:3, 3]-W(a+'ForeArm')[:3, 3]), _nz(W(a+'Hand')[:3, 3]-W(a+'ForeArm')[:3, 3])))) for a in ('Left', 'Right')])
    def pin():
        for f in range(N):
            for sd in T:
                W = rig.world(clip, f); bend_to(clip, f, (sd+'Arm', sd+'ForeArm', sd+'Hand'), T[sd]-(W(sd+'HandGrip')[:3, 3]-W(sd+'Hand')[:3, 3]))
    pin(); h0 = np.array(clip['Hips']['translation'], float); e = np.array([elbow(f) for f in range(N)]); w = np.clip((e-105)/(e.max()-105), 0, 1); w = w*w*(3-2*w); k = np.ones(13)/13; w = np.convolve(np.r_[w[-7:-1], w, w[1:7]], k, 'valid'); w /= w.max(); dy = 0.0
    for _ in range(12):                                              # опускаем корпус, пока руки не выпрямятся
        e_ = max(elbow(f) for f in np.argsort(-w)[:3])
        if e_ >= straight-1: break
        dy += 0.003; clip['Hips']['translation'] = h0.copy(); clip['Hips']['translation'][:, 1] -= w*dy/S_ROOT; pin()
    print('  pullup: hands pinned, body lowered %.0f mm at the bottom, elbows %.0f..%.0f' % (dy*1000, min(elbow(f) for f in range(0, N, 5)), max(elbow(f) for f in range(N))))

# ---------- руки скрещены на груди ----------
def near_in(tree, n, q, lim=0.025):
    """Глубина входа, только для точек рядом с поверхностью (без ложных срабатываний на выпуклых местах)."""
    d, i = tree.query(q, distance_upper_bound=lim); ok = np.isfinite(d); i = i[ok]
    return np.einsum('ij,ij->i', tree.data[i]-q[ok], n[i]).max() if ok.any() else -lim
def cross_arms(clip, N):
    """Ладони лежат на груди у противоположных плеч (по коже); относительно груди руки неподвижны."""
    _writable(clip, N); W = rig.world(clip, 0); U = _nz(W('Neck')[:3, 3]-W('Spine1')[:3, 3]); X = np.array([1.0, 0, 0]); F = _nz(np.cross(X, U)); PT, nT = skin_n(W, R_TRUNK); DN = [np.zeros((0, 3)), np.zeros((0, 3))]
    for pas, sd, sg in ((0, 'Right', -1), (0, 'Left', 1), (1, 'Right', -1), (1, 'Left', 1)):      # второй проход учитывает уже опущенное плечо другой руки
        if sd == 'Right': DN = [np.zeros((0, 3)), np.zeros((0, 3))]
        q0, m0 = skin_n(rig.world(clip, 0), region(('Left' if sd == 'Right' else 'Right')+'Arm')); q0, m0 = (q0, m0) if pas else (q0[:0], m0[:0]); P0 = np.r_[PT, q0, DN[0]]; n0 = np.r_[nT, m0, DN[1]]
        ld, lp = (np.array(HANDS[sd][q]) for q in ('dir', 'palm')); lp = _nz(lp-np.dot(lp, ld)*ld); So = W(('Right' if sd == 'Left' else 'Left')+'Arm')[:3, 3]; cand = []
        tP = cKDTree(PT)
        P1 = np.r_[PT, q0]; tP = cKDTree(P1); tr = cKDTree(P0)
        for tilt in np.arange(0.0, 1.0, 0.1):                            # наклон кисти и место на груди: берём то, при котором ладонь ближе всего к коже
            d = _nz(-X*sg*0.80+U*0.52-F*tilt); n = _nz(-F+X*sg*0.25); n = _nz(n-np.dot(n, d)*d)
            R = np.stack([d, n, np.cross(d, n)], 1)@np.stack([ld, lp, np.cross(ld, lp)], 1).T; keep_world(clip, 0, sd+'Hand', R); W1 = rig.world(clip, 0); hq = skin(W1, R_HAND[sd])-W1(sd+'Hand')[:3, 3]; mid = hq.mean(0)
            for ox in (0.055, 0.075, 0.095, 0.115):
                for oy in (0.03, 0.055, 0.08):
                    base = So+X*sg*ox-U*(oy+(0 if sd == 'Right' else 0.02)); off = 0.28
                    while off > 0.0:
                        w = base+F*off-(mid-F*np.dot(mid, F))
                        if near_in(tr, n0, hq+w) > 0.004: break
                        off -= 0.004
                    cand.append((np.median(tP.query(hq+w)[0])+0.03*abs(ox-0.075)+0.03*abs(oy-0.055), tilt, off, w, R))
        gap_, tilt, off, w, R = min(cand, key=lambda q: q[0]); keep_world(clip, 0, sd+'Hand', R); print('  palm to chest: gap %.0f mm, tilt %.2f' % (gap_*1000, tilt))
        fa = region(sd+'ForeArm')
        for lift in range(4):                                       # предплечье всё ещё входит в другую руку — чуть приподнять кисть
            best = None
            for it, pf in enumerate(np.arange(-0.1, 1.9, 0.1)):          # локоть выносим вперёд ровно настолько, чтобы предплечье не входило в грудь и в другую руку
                bend_to(clip, 0, (sd+'Arm', sd+'ForeArm', sd+'Hand'), w, pole=-U*1.0+F*pf+X*sg*0.45); W1 = rig.world(clip, 0); q = skin(W1, fa); q = q[np.linalg.norm(q-W1(sd+'ForeArm')[:3, 3], axis=1) > 0.07]; m = near_in(tr, n0, q)
                if best is None or m < best[0]-0.001: best = (m, pf)
                if m < 0.008: break
            if best[0] < 0.009: break
            w = w+F*(best[0]-0.005)
        m = best[0]; bend_to(clip, 0, (sd+'Arm', sd+'ForeArm', sd+'Hand'), w, pole=-U*1.0+F*best[1]+X*sg*0.45); W1 = rig.world(clip, 0)
        l = _nz(W1(sd+'Hand')[:3, 3]-W1(sd+'ForeArm')[:3, 3]); nat = wrot(W1(sd+'ForeArm'))@wrot(REST(sd+'ForeArm')).T@wrot(REST(sd+'Hand')); q = mat2q(R@nat.T); q = q if q[3] >= 0 else -q
        a = 2*np.arctan2(np.dot(q[:3], l), q[3]); a = (a+np.pi) % (2*np.pi)-np.pi; set_world_delta(clip, 0, sd+'ForeArm', qmat(np.r_[l*np.sin(a*0.3), np.cos(a*0.3)]), W1); keep_world(clip, 0, sd+'Hand', R)
        W1 = rig.world(clip, 0); print('  arms crossed', sd, 'off %.3f forearm in %.0f mm it %d twist %.0f' % (off, m*1000, it, np.degrees(a)))
        q1, n1 = skin_n(W1, region(sd+'ForeArm') | R_HAND[sd]); DN = [q1, n1]
    for sd in ('Left', 'Right'):
        for b in ('Shoulder', 'Arm', 'ForeArm', 'Hand'):
            if sd+b in clip: clip[sd+b]['rotation'][:] = clip[sd+b]['rotation'][0]

# ---------- ладонь лежит на скамье ----------
def palm_on_top(clip, N, sd, top, x=None, d=(0.06, 0, 1.0), sink=0.004):
    """Ладонь лежит на поверхности высотой top: основание ладони и пальцы касаются её одновременно; кисть неподвижна."""
    _writable(clip, N); ld, lp = (np.array(HANDS[sd][q]) for q in ('dir', 'palm')); lp = _nz(lp-np.dot(lp, ld)*ld); w = np.mean([rig.world(clip, f)(sd+'Hand')[:3, 3] for f in range(0, N, 5)], 0); tilt = 0.0
    if x is not None: w[0] = x
    for _ in range(6):
        dd = _nz([d[0], np.tan(np.radians(tilt)), d[2]]); n = np.array([0, -1.0, 0]); n = _nz(n-np.dot(n, dd)*dd); R = np.stack([dd, n, np.cross(dd, n)], 1)@np.stack([ld, lp, np.cross(ld, lp)], 1).T
        keep_world(clip, 0, sd+'Hand', R); W = rig.world(clip, 0); q = skin(W, R_HAND[sd])-W(sd+'Hand')[:3, 3]; a = q[(q[:, 2] > 0.02) & (q[:, 2] < 0.085)]; b = q[q[:, 2] > 0.13]
        ya, yb = np.percentile(a[:, 1], 6), np.percentile(b[:, 1], 6); za, zb = 0.05, b[:, 2].mean(); tilt -= np.degrees(np.arctan2(yb-ya, zb-za))*0.8
    w[1] = top-(ya+yb)/2-sink
    for f in range(N): keep_world(clip, f, sd+'Hand', R); bend_to(clip, f, (sd+'Arm', sd+'ForeArm', sd+'Hand'), w)
    print('  palm on bench: wrist', w.round(3), 'tilt %.0f, heel %.3f fingers %.3f (top %.3f), x %.2f..%.2f, fingers to z %.2f' % (tilt, w[1]+ya, w[1]+yb, top, w[0]+q[:, 0].min(), w[0]+q[:, 0].max(), w[2]+q[:, 2].max()))

# ---------- кулак по толщине перекладины ----------
def open_fist(name, r, tol=0.0015):
    """Поза кисти name: каждый палец разжат ровно настолько, чтобы не входить в перекладину радиуса r."""
    for sd in ('Left', 'Right'):
        P0, P1 = HANDS[sd]['poses']['fist'], HANDS[sd]['poses']['flat']; RWh = wrot(REST(sd+'Hand')); ax = _nz(hax(RWh, sd)); pn = _nz(RWh@np.array(HANDS[sd]['palm'])); out = {}; info = []
        c = REST(sd+'HandGrip')[:3, 3]+pn*(r-0.014)
        for fg in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb'):
            bs = [b for b in P0 if fg in b]; sel = region(*bs); best = None
            for t in np.arange(0, (0.02+(r-0.014)*25 if fg == 'Index' else 0.24)+0.001, 0.02):
                q = {}
                for b in bs: a, z = np.array(P0[b], float), np.array(P1[b], float); z = z if a@z >= 0 else -z; v = a*(1-t)+z*t; q[b] = v/np.linalg.norm(v)
                V = skin(rig.world({b: {'rotation': v[None]} for b, v in q.items()}, 0), sel)-c; d = np.linalg.norm(V-np.outer(V@ax, ax), axis=1).min(); pen = r-d
                if t == 0: p0 = pen
                if best is None or pen < best[0]-1e-4: best = (pen, t, q)
                if pen < tol: break
            out.update({b: best[2][b].tolist() for b in bs}); info.append('%s %.0f>%.0f mm t%.2f' % (fg, p0*1000, best[0]*1000, best[1]))
        HANDS[sd]['poses'][name] = {**P0, **out}; print('  fist', name, sd, ', '.join(info))
open_fist('fist14', 0.014); open_fist('fist15', 0.0152); open_fist('fist18', 0.018)

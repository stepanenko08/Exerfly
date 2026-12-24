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
            Wh = W(sd+'Hand'); A = AXL if sd == 'Left' else AXR; g = Wh[:3, A[0]]*A[1]; g = g*np.sign(np.dot(g, ax))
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

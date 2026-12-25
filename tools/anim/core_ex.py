# Пресс и кор: планка, скручивания, велосипед, подъём ног в висе (+ турник).
# Выполняется внутри proc_ex.py (exec): видит solve, body_W, skin, geo-помощники, коврик MATW и pu_body.

# ---------------- общее: ладони у затылка ----------------
def head_frame(W):
    """Поворот головы из исходной стойки (лицо +Z, макушка +Y) и сустав головы."""
    return wrot(W('Head'))@wrot(REST('Head')).T, W('Head')[:3, 3]
_W0 = rig.world({}, 0); _hp = _W0('Head')[:3, 3]
HEAD_P, HEAD_N = skin_n(_W0, region('Head', 'Neck')); HEAD_P = HEAD_P-_hp; HEAD_T = cKDTree(HEAD_P)
_bk = HEAD_P[(np.abs(HEAD_P[:, 0]) < 0.012)]; _low = _bk[(_bk[:, 1] > 0.03) & (_bk[:, 1] < 0.09), 2].min(); _up = _bk[(_bk[:, 1] > 0.11) & (_bk[:, 1] < 0.16), 2].min()
BUN = _low < _up-0.02                                                # причёска-пучок внизу затылка: пальцы ложатся над ним
def _fit_head_hand(sd):
    """Место кисти на голове (в её системе): ладонь за ухом, пальцы на затылке, кончики не заходят на другую руку."""
    sg = 1 if sd == 'Left' else -1; ld, lp = (np.array(HANDS[sd][q]) for q in ('dir', 'palm')); lp = _nz(lp-np.dot(lp, ld)*ld); c = {}; curl(c, 1, 'relax'); best = None
    for zt in (-0.75, -0.55, -0.35, -0.15):                           # направление пальцев: внутрь и назад вдоль черепа
        for yt in ((0.45, 0.65) if BUN else (0.30, 0.45)):
            d = _nz([-sg*0.80, yt, zt])
            for a in (0.35, 0.6, 0.85, 1.1):                            # разворот ладони к голове
                n = np.array([-sg*np.sin(a), 0, np.cos(a)]); n = _nz(n-np.dot(n, d)*d)
                R = np.stack([d, n, np.cross(d, n)], 1)@np.stack([ld, lp, np.cross(ld, lp)], 1).T
                keepc = {**c, sd+'Hand': {'rotation': mat2q(wrot(_W0(sd+'ForeArm')).T@R)[None]}}
                W = rig.world(keepc, 0); q = skin(W, R_HAND[sd])-W(sd+'Hand')[:3, 3]
                for y0 in ((0.115, 0.13) if BUN else (0.085, 0.105)):
                    for tip in (0.006, 0.018):
                        base = np.array([0, y0, 0])-q[np.argsort(-(q@d))[:40]].mean(0)*[0, 1, 0]          # кончики пальцев на высоте y0
                        base[0] = sg*tip-(q[:, 0]*sg).min()*sg
                        t0 = np.array([0, 0, -0.30]); lo = None
                        for t in np.arange(0, 0.30, 0.004):             # подводим сзади до касания
                            w = base+t0+np.array([0, 0, t])
                            if near_in(HEAD_T, HEAD_N, q+w) > 0.003: break
                            lo = w
                        if lo is None: continue
                        g = HEAD_T.query(q+lo)[0]; palm = q@d < np.percentile(q@d, 45)
                        cost = np.median(g)+0.6*np.median(g[palm])+0.004*abs(a-0.6)+0.02*max(0, -(lo[2]+0.10))
                        if best is None or cost < best[0]: best = (cost, lo, R, np.median(g), zt, yt, a, y0)
    print('  hand on head %s: gap %.0f mm, dir z %.2f y %.2f, turn %.2f, wrist %s bun %s' % (sd, best[3]*1000, best[4], best[5], best[6], best[1].round(3), BUN)); return best[1], best[2]
HH = {sd: _fit_head_hand(sd) for sd in ('Left', 'Right')}
HH['Right'] = (HH['Right'][0], HH['Right'][1])
def hands_on_head(clip, N, pole):
    """Кисти едут вместе с головой; pole(f) → (наружу, вперёд, вверх) для локтя левой и правой руки в системе грудной клетки."""
    _writable(clip, N); info = []
    for f in range(N):
        W = rig.world(clip, f); Rh, h = head_frame(W); Rt = wrot(W('Spine2'))@wrot(REST('Spine2')).T; pl = pole(f)
        for i, (sd, sg) in enumerate((('Left', 1), ('Right', -1))):
            loc, R0 = HH[sd]; w = h+Rh@loc; R = Rh@R0; o, fw, up = pl[i]
            bend_to(clip, f, (sd+'Arm', sd+'ForeArm', sd+'Hand'), w, pole=Rt@np.array([sg*o, up, fw]))
            W1 = rig.world(clip, f); l = _nz(W1(sd+'Hand')[:3, 3]-W1(sd+'ForeArm')[:3, 3]); nat = wrot(W1(sd+'ForeArm'))@wrot(REST(sd+'ForeArm')).T@wrot(REST(sd+'Hand')); q = mat2q(R@nat.T); q = q if q[3] >= 0 else -q
            a = 2*np.arctan2(np.dot(q[:3], l), q[3]); a = (a+np.pi) % (2*np.pi)-np.pi; set_world_delta(clip, f, sd+'ForeArm', qmat(np.r_[l*np.sin(a*0.35), np.cos(a*0.35)]), W1); keep_world(clip, f, sd+'Hand', R)
            hd = R@np.array(HANDS[sd]['dir']); info.append((np.degrees(np.arccos(np.clip(hd@l, -1, 1))), np.degrees(a)))
    v = np.array(info); print('  hands on head: wrist bend %.0f..%.0f°, twist %.0f..%.0f°' % (v[:, 0].min(), v[:, 0].max(), v[:, 1].min(), v[:, 1].max()))
def _head_guess(P):
    """Черновое положение рук (дальше его уточняет hands_on_head)."""
    W = body_W(P); Rh, h = head_frame(W); Rt = wrot(W('Spine2'))@wrot(REST('Spine2')).T
    for k, sd, sg in (('L', 'Left', 1), ('R', 'Right', -1)):
        P['hand'+k] = h+Rh@HH[sd][0]; P['elbow'+k] = Rt@np.array([sg*1.0, 0.1, 0.35]); P['palm'+k] = Rh@np.array([-sg*0.5, 0, 0.85])
    return P
R_BODY = region('Hips', 'Spine', 'Spine1', 'Spine2', 'LeftShoulder', 'RightShoulder', 'UpLeg')
def mat_table(fn, S, sink=0.005):
    """Высота таза, при которой спина и таз лежат на коврике (по коже), для всех фаз S."""
    y = []
    for s in S:
        P = fn(s, 0.14); y.append(0.14-(skin(body_W(P), R_BODY)[:, 1].min()-(MW_T-sink)))
    return np.array(y)

# ---------------- планка на прямых руках ----------------
PL_HX = abs(shoulder(pu_body(15.0), 'Left')[0])+0.012; PL_T = 3.2      # кисти под плечами
def pl_body(phi): return {**pu_body(phi), 'pelvis': (90-phi-1.5, 0, 0), 'spine': (3.0, 0, 0), 'neck': -7, 'head': -3, 'retract': -5, 'live': 0.55}
def pl_palms(clip, N):
    for sd, sg in (('Left', 1), ('Right', -1)):
        palm_on_top(clip, N, sd, MW_T, x=sg*PL_HX, d=(sg*0.10, 0, 1.0), sink=0.002); W = rig.world(clip, 0); lo = np.percentile(skin(W, R_HAND[sd])[:, 1], 1)-(MW_T-0.004)
        if lo < 0:                                                 # ладонь не проваливается в коврик
            for f in range(N): Rh = wrot(rig.world(clip, f)(sd+'Hand')); bend_to(clip, f, (sd+'Arm', sd+'ForeArm', sd+'Hand'), rig.world(clip, f)(sd+'Hand')[:3, 3]-[0, lo, 0]); keep_world(clip, f, sd+'Hand', Rh)
PL_WY = {'L': PU_WY, 'R': PU_WY}
for _i in range(3):                                                 # угол тела — чтобы руки были прямыми; высота запястий — по коже ладоней
    PL_PHI = _pu_solve(lambda p: _sh(pl_body(p))[1]-np.mean(list(PL_WY.values()))-np.sqrt((ARM_LEN*0.9945)**2-(PL_HX-abs(shoulder(pl_body(p), 'Left')[0]))**2), 5, 35); PL_WZ = _sh(pl_body(PL_PHI))[2]-0.012
    _P = pl_body(PL_PHI)
    for k, sg in (('L', 1), ('R', -1)): _P['hand'+k] = np.array([sg*PL_HX, PL_WY[k], PL_WZ]); _P['elbow'+k] = nz(np.array([sg*0.35, 0.0, -1.0])); _P['palm'+k] = np.array([0, 0, -1.0])
    TW_PREV.clear(); _c, _ = solve(_P); curl(_c, 1, FLAT); pl_palms(_c, 1); _W = rig.world(_c, 0); PL_WY = {k: _W(sd+'Hand')[1, 3] for k, sd in (('L', 'Left'), ('R', 'Right'))}
WARN.clear()
print('  plank: body angle %.1f, hands x %.3f z %.3f' % (PL_PHI, PL_HX, PL_WZ))
def plank_fn(P):
    P.update(pl_body(PL_PHI)); w = 2*np.pi*P['t']/PL_T; h = np.array(P['hips'], float)
    P['hips'] = h+np.array([0.0012*np.sin(w+0.9), 0.0022*np.sin(w-0.4)+0.0004*np.sin(5*w), 0.0])       # тело удерживают: едва заметное дыхание и дрожь
    for k, sg in (('L', 1), ('R', -1)): P['hand'+k] = np.array([sg*PL_HX, PL_WY[k], PL_WZ]); P['elbow'+k] = nz(np.array([sg*0.35, 0.0, -1.0])); P['palm'+k] = np.array([0, 0, -1.0])
    return P
animate('plank', [(0, dict(s=0)), (PL_T, dict(s=1))], props_fn=lambda c, N: [(MATW, 'show', None)], hand=FLAT, fn=plank_fn, clear=pl_palms)

# ---------------- планка на предплечьях ----------------
PF_X = PL_HX; PF_LB = LIMB[('Left', 'arm')]['lb']; PF_LA = LIMB[('Left', 'arm')]['la']; PF_E = {'L': MW_T+0.045, 'R': MW_T+0.045}; PF_W = {'L': MW_T+0.035, 'R': MW_T+0.035}
PF_FOREARM = {sd: region(sd+'ForeArm') for sd in ('Left', 'Right')}; PF_DZ = 0.0
def pf_body(phi): P = pl_body(phi); P['live'] = 0.3; P['spine'] = (3.0, SH_YAW, 0); P['hips'] = np.array(P['hips'], float)+[0, 0, PF_DZ]; P.update({'foot'+k: (P['foot'+k][0], P['foot'+k][1]+PF_DZ)+tuple(P['foot'+k][2:]) for k in 'LR'}); return P
def pf_arms(P):
    """Локти под плечами, предплечья лежат на коврике параллельно, ладони вниз."""
    for k, sg in (('L', 1), ('R', -1)):
        E = np.array([sg*PF_X, PF_E[k], PF_EZ]); dy = PF_W[k]-PF_E[k]; P['hand'+k] = E+np.array([0, dy, np.sqrt(PF_LB**2-dy**2)]); P['elbow'+k] = nz(np.array([0, -1.0, -0.9])); P['palm'+k] = np.array([0, -1.0, 0])
    return P
def pf_palms(clip, N):
    for sd, sg in (('Left', 1), ('Right', -1)):
        palm_on_top(clip, N, sd, MW_T, x=sg*PF_X, d=(0, 0, 1.0), sink=0.002); lo = np.percentile(skin(rig.world(clip, 0), R_HAND[sd])[:, 1], 1)-(MW_T-0.004)
        if lo < 0:
            for f in range(N): Rh = wrot(rig.world(clip, f)(sd+'Hand')); bend_to(clip, f, (sd+'Arm', sd+'ForeArm', sd+'Hand'), rig.world(clip, f)(sd+'Hand')[:3, 3]-[0, lo, 0]); keep_world(clip, f, sd+'Hand', Rh)
_d = {}
for _i in range(8):
    _e = np.mean(list(PF_E.values())); PF_PHI = _pu_solve(lambda p: _sh(pf_body(p))[1]-_e-np.sqrt((PF_LA*0.998)**2-(PF_X-abs(shoulder(pf_body(p), 'Left')[0]))**2), 0, 25)
    PF_EZ = _sh(pf_body(PF_PHI))[2]-0.008; TW_PREV.clear(); _c, _ = solve(pf_arms(pf_body(PF_PHI))); curl(_c, 1, FLAT); pf_palms(_c, 1); _W = rig.world(_c, 0)
    for k, sd in (('L', 'Left'), ('R', 'Right')):
        PF_W[k] = _W(sd+'Hand')[1, 3]; q = skin(_W, PF_FOREARM[sd]); q = q[q[:, 2] < _W(sd+'ForeArm')[2, 3]+0.40*PF_LB]; _d[k] = _W(sd+'ForeArm')[1, 3]-(np.percentile(q[:, 1], 1)-(MW_T-0.011))
    PF_E = dict.fromkeys('LR', 0.4*PF_E['L']+0.6*max(_d.values()))
    if _i == 1: PF_DZ = -min(0.075, max(0.0, skin(_W, R_HAND['Left'])[:, 2].max()-0.87))
WARN.clear(); print('  forearm plank: body angle %.1f, elbows y %.3f/%.3f, wrists y %.3f/%.3f, shift z %.3f' % (PF_PHI, PF_E['L'], PF_E['R'], PF_W['L'], PF_W['R'], PF_DZ))
def plank_fa_fn(P):
    P.update(pf_body(PF_PHI)); w = 2*np.pi*P['t']/PL_T; P['hips'] = np.array(P['hips'], float)+np.array([0.0006*np.sin(w+0.9), 0.0012*np.sin(w-0.4)+0.0003*np.sin(5*w), 0.0]); return pf_arms(P)
animate('plank_forearm', [(0, dict(s=0)), (PL_T, dict(s=1))], props_fn=lambda c, N: [(MATW, 'show', None)], hand=FLAT, fn=plank_fa_fn, clear=pf_palms)

# ---------------- скручивания ----------------
def _knee_angle(P): W = body_W(P); h, k, a = (W('Left'+b)[:3, 3] for b in ('UpLeg', 'Leg', 'Foot')); return np.degrees(np.arccos(np.clip(nz(h-k)@nz(a-k), -1, 1)))
_cb = dict(live=0.25, hips=(0, 0.13, 0), pelvis=(-90, 0, 0), spine=(-2, 0, 0), spw=(0.20, 0.36, 0.44), neck=6, head=2, toe=6, kneeout=2, footL=(0.13, 0.5, 0, MW_T), footR=(-0.13, 0.5, 0, MW_T), kneeL=(0.03, 1, 0.2), kneeR=(-0.03, 1, 0.2))
_z = _pu_solve(lambda z: _knee_angle({**_cb, 'footL': (0.13, z, 0, MW_T), 'footR': (-0.13, z, 0, MW_T)})-76, 0.30, 0.85)
CRB = lie_fit({**_cb, 'footL': (0.13, _z, 0, MW_T), 'footR': (-0.13, _z, 0, MW_T)}, MW_T, half=0.20); print('  crunch: ball z %.2f' % _z)
CR_N0 = CRB['neck']+9                                              # голова лежит на ладонях
def cr_body(s, y=None):
    P = dict(CRB); P['pelvis'] = (CRB['pelvis'][0]-7*s, 0, 0); P['spine'] = (-2+46*s, 0, 0); P['neck'] = CR_N0*(1-s)+13*s; P['head'] = 2+4*s; P['clav'] = (9, 9); P['hips'] = (0, y, 0); return P
CR_S = np.linspace(0, 1, 21); CR_Y = _gf(mat_table(cr_body, CR_S), 1.0, mode='nearest')
def crunch_fn(P): s = P['s']; P.update(cr_body(s, float(np.interp(s, CR_S, CR_Y)))); return _head_guess(P)
animate('crunch', [(0, dict(s=0)), (0.10, dict(s=0)), (1.20, dict(s=1)), (1.30, dict(s=1)), (2.9, dict(s=0))],
        props_fn=lambda c, N: [(MATW, 'show', None)], hand='relax', fn=crunch_fn, clear=lambda c, N: hands_on_head(c, N, lambda f: ((1.0, 0.34, 0.12),)*2))

# ---------------- велосипед ----------------
BC_T = 3.6; BC_YAW = 44; BC_FLEX = 56
def _bc(ph): c = np.cos(2*np.pi*ph); return c*(1.25-0.25*c*c)        # +1 — поворот к левому колену, −1 — к правому; у края чуть дольше
def bc_leg(P, W, k, thigh, knee, out=0.05):
    """Нога по углам: thigh — бедро от «вниз» (90 — горизонтально вперёд), knee — сгиб колена; стопа расслаблена."""
    sd, sg = ('Left', 1) if k == 'L' else ('Right', -1); hj = W(sd+'UpLeg')[:3, 3]; Lm = LIMB[(sd, 'leg')]; a, b = np.radians(thigh), np.radians(thigh-knee)
    u = nz([sg*out, -np.cos(a), np.sin(a)]); l = nz([-sg*0.01, -np.cos(b), np.sin(b)])
    P['foot'+k] = foot_on_bench(hj+Lm['la']*u+Lm['lb']*l, 22-(thigh-knee), sd, 3); P['knee'+k] = nz(u-l)
def bc_body(ph, y=None):
    a = _bc(ph); P = dict(CRB); P.update(toe=3, live=0.0, toefollowL=1, toefollowR=1, pelvis=(CRB['pelvis'][0]-10, 0, 0), spine=(BC_FLEX-4*(1-a*a), BC_YAW*a, 0), spw=(0.20, 0.36, 0.44), neck=10, head=4, clav=(9, 9), hips=(0, y, 0)); W = body_W(P)
    for k, sg in (('L', 1), ('R', -1)):
        f = (1+sg*_bc(ph-0.010))/2; g = (1+sg*_bc(ph+0.020))/2             # голень чуть опережает бедро — стопа идёт по овалу, как на педалях
        bc_leg(P, W, k, 109+107*f, 8+114*g, 0.05-0.13*f)
    return P
BC_S = np.linspace(0, 1, 25); BC_Y = _gf(mat_table(bc_body, BC_S), 1.0, mode='wrap'); BC_Y[-1] = BC_Y[0]
def bicycle_fn(P): ph = (P['t']/BC_T) % 1.0; P.update(bc_body(ph, float(np.interp(ph, BC_S, BC_Y)))); return _head_guess(P)
def bc_pole(f):
    a = _bc((f/FPS/BC_T) % 1.0); l, r = ((1-a)/2)**2.5, ((1+a)/2)**2.5; return ((1.0, 0.36+1.05*l+0.62*r, 0.05-0.45*l), (1.0, 0.36+1.05*r+0.62*l, 0.05-0.45*r))    # локоть, который идёт к колену, чуть вперёд
animate('bicycle_crunch', [(0, dict(s=0)), (BC_T, dict(s=1))], props_fn=lambda c, N: [(MATW, 'show', None)], hand='relax', fn=bicycle_fn, clear=lambda c, N: hands_on_head(c, N, bc_pole))

# ---------------- турник ----------------
HB_Y = 2.32; HB_R = 0.015; HB_X = 0.60; HB_Z = -0.66                  # высота и радиус перекладины; стойки вынесены назад — сбоку человека ничего не закрывает
def pull_frame():
    """Отдельно стоящий турник: профильная сталь, косынки с болтами, хромированная перекладина с насечкой, оранжевые акценты и крылья логотипа."""
    fr, rub, acc, ch, kn, hol, blt = (Geo() for _ in range(7)); TOP = HB_Y+0.035; W_ = 0.075
    def bolt(p, ax, r=0.0095): ax = np.asarray(ax, float); blt.cyl(np.asarray(p, float)+ax*0.003, ax, r, 0.006, seg=6); blt.cyl(np.asarray(p, float)+ax*0.0005, ax, r*1.5, 0.002, seg=16)
    def plate(P3, t):                                                 # косынка: многоугольник P3 (в плоскости x=const), толщина t
        P3 = np.asarray(P3, float); c = P3.mean(0); nx = np.array([1.0, 0, 0]); k = len(P3)
        for s_ in (-1, 1):
            q = P3+nx*s_*t/2; I = []
            for i in range(1, k-1): tr = [0, i, i+1]; I += tr if np.dot(np.cross(q[i]-q[0], q[i+1]-q[0]), nx*s_) > 0 else [0, i+1, i]
            fr._add(q, [nx*s_]*k, I)
        for i in range(k):
            a, b = P3[i], P3[(i+1) % k]; e = nz(b-a); n = np.cross(e, nx); n = n if np.dot(n, (a+b)/2-c) > 0 else -n; q = np.array([a-nx*t/2, a+nx*t/2, b+nx*t/2, b-nx*t/2]); I = [0, 1, 2, 0, 2, 3] if np.dot(np.cross(q[1]-q[0], q[2]-q[0]), n) > 0 else [0, 2, 1, 0, 3, 2]; fr._add(q, [n]*4, I)
    for sg in (-1, 1):
        x = sg*HB_X; xo, xi = x+sg*(W_/2), x-sg*(W_/2)
        rtube(fr, [x, 0.06, HB_Z], [x, TOP+0.01, HB_Z], W_, W_, up=(0, 0, 1), r=0.007)                      # стойка
        rtube(fr, [x, 0.052, HB_Z-0.34], [x, 0.052, 0.62], W_, 0.062, r=0.007)                              # опора: доходит вперёд дальше перекладины
        for z in (HB_Z-0.34, 0.62): rbox(rub, [x, 0.040, z], (W_+0.014, 0.080, 0.045), 0.010, n=3)
        for z in (HB_Z-0.18, -0.10, 0.44): rbox(rub, [x, 0.011, z], (W_-0.010, 0.022, 0.09), 0.006, n=2)     # резиновые подошвы
        rtube(fr, [x, HB_Y, HB_Z+0.02], [x, HB_Y, 0.062], 0.060, 0.070, r=0.007)                            # консоль к перекладине
        rbox(rub, [x, HB_Y, 0.064], (0.066, 0.076, 0.012), 0.005, n=2); rbox(rub, [x, TOP+0.012, HB_Z], (W_+0.006, 0.012, W_+0.006), 0.005, n=2)
        rtube(fr, [x, HB_Y-0.44, HB_Z+0.015], [x, HB_Y-0.030, HB_Z+0.40], 0.048, 0.048, up=(1, 0, 0), r=0.006)     # верхний подкос
        rtube(fr, [x, 0.66, HB_Z+0.015], [x, 0.080, HB_Z+0.46], 0.048, 0.048, up=(1, 0, 0), r=0.006)               # нижний подкос
        for s_, xx in ((1, xo+sg*0.0025), (-1, xi-sg*0.0025)):                                              # косынки внизу и вверху с обеих сторон
            z = HB_Z; plate([[xx, 0.03, z-0.10], [xx, 0.03, z+0.10], [xx, 0.085, z+0.10], [xx, 0.19, z+0.036], [xx, 0.19, z-0.036], [xx, 0.085, z-0.10]], 0.005)
            for yy, zz in ((0.055, z-0.075), (0.055, z+0.075), (0.155, z)): bolt([xx+sg*s_*0.0025, yy, zz], [sg*s_, 0, 0])
            plate([[xx, TOP, z-0.036], [xx, TOP, z+0.15], [xx, HB_Y-0.035, z+0.15], [xx, HB_Y-0.16, z+0.036], [xx, HB_Y-0.16, z-0.036]], 0.005)
            for yy, zz in ((HB_Y+0.008, z), (HB_Y-0.125, z), (HB_Y+0.0, z+0.115)): bolt([xx+sg*s_*0.0025, yy, zz], [sg*s_, 0, 0])
        for i in range(22):                                                                                   # отверстия стойки: спереди и снаружи
            y = 0.30+i*0.085
            if y > HB_Y-0.22: break
            hol.cyl([x, y, HB_Z+W_/2+0.0002], [0, 0, 1], 0.0085, 0.0012, seg=14); hol.cyl([xo+sg*0.0002, y, HB_Z], [1, 0, 0], 0.0085, 0.0012, seg=14); hol.cyl([x, y, HB_Z-W_/2-0.0002], [0, 0, 1], 0.0085, 0.0012, seg=14)
        rbox(acc, [xo+sg*0.0008, 1.30, HB_Z+0.0225], (0.0024, 0.62, 0.007), 0.001, n=2); rbox(acc, [xo+sg*0.0008, 0.052, 0.16], (0.0024, 0.007, 0.70), 0.001, n=2)      # тонкие оранжевые линии
        xc = sg*(HB_X-0.030); rbox(fr, [xc-sg*0.004, HB_Y, 0.0], (0.008, 0.066, 0.066), 0.003, n=3)          # фланец перекладины
        for dy, dz in ((0.024, 0.024), (0.024, -0.024), (-0.024, 0.024), (-0.024, -0.024)): bolt([xc-sg*0.008, HB_Y+dy, dz], [-sg, 0, 0], 0.0055)
        S = [(HB_X-0.066, HB_R), (HB_X-0.066, 0.021), (HB_X-0.063, 0.024), (HB_X-0.038, 0.024)]; g_ = Geo(); lathe(g_, 0, S if sg > 0 else [(-a, b) for a, b in S[::-1]], seg=28); P_, N_, I_ = (np.asarray(q) for q in g_.arrays()); acc._add(P_+[0, HB_Y, 0], N_, I_.ravel().tolist())
    ch.cyl([0, HB_Y, 0], [1, 0, 0], HB_R, 2*HB_X-0.07, seg=28)
    for sg in (-1, 1): kn.cyl([sg*0.275, HB_Y, 0], [1, 0, 0], HB_R+0.0003, 0.38, seg=28)
    xi = HB_X-W_/2+0.004
    rtube(fr, [-xi, HB_Y, HB_Z], [xi, HB_Y, HB_Z], 0.060, 0.070, r=0.007)                                     # верхняя балка
    rtube(fr, [-xi, 0.34, HB_Z], [xi, 0.34, HB_Z], 0.055, 0.060, r=0.007); rtube(fr, [-xi, 0.052, HB_Z-0.27], [xi, 0.052, HB_Z-0.27], 0.060, 0.055, r=0.007)
    PY = HB_Y-0.125; rbox(fr, [0, PY, HB_Z], (2*xi, 0.155, 0.014), 0.004, n=3)                                # щиток с логотипом
    for s_ in (1, -1):
        rbox(acc, [0, PY-0.062, HB_Z+s_*0.0074], (2*xi-0.10, 0.005, 0.0016), 0.0007, n=2); wings(acc, [0, PY+0.010, HB_Z+s_*0.0082], 0.150, (s_, 0, 0), (0, 1, 0))
        for sg in (-1, 1): bolt([sg*(xi-0.035), PY+0.045, HB_Z+s_*0.007], [0, 0, s_], 0.007)
    return add_node('PullFrame', add_mesh([(M_STEEL, fr), (M_RUBBER, rub), (M_ACCENT, acc), (mid['Chrome'], ch), (M_KNURL, kn), (M_DARK, hol), (M_LOCK, blt)]))
PFRAME = pull_frame()
if not PROC_ONLY:                                                      # подтягивания — на том же турнике: клип сдвигается так, чтобы кулаки лежали на перекладине
    _pc, _pn, _pg = PULLUP; _pc['Hips']['translation'] = np.array(_pc['Hips']['translation'], float)+np.array([0, HB_Y-_pg[1], -_pg[2]])/S_ROOT
    write('pullup', _pc, _pn, [(PFRAME, 'show', None)]); print('  pullup moved to the new bar by', (np.array([0, HB_Y, 0])-_pg).round(3))

# ---------------- подъём ног в висе ----------------
HL_G = max(0.225, abs(RP['LeftArm'][0])+0.055); HL_TOP = 102                # хват чуть шире плеч; ноги чуть выше параллели
MASS = (('Hips', 'Spine2', .355), ('Spine2', 'Neck', .142), ('Head', 'HeadTop_End', .081))+tuple(q for s_ in ('Left', 'Right') for q in ((s_+'Arm', s_+'ForeArm', .028), (s_+'ForeArm', s_+'Hand', .022), (s_+'UpLeg', s_+'Leg', .100), (s_+'Leg', s_+'Foot', .0465), (s_+'Foot', s_+'ToeBase', .0145)))
def com(W): return sum(m*(W(a)[:3, 3]*(0.55 if 'Leg' in a or 'Arm' in a else 0.5)+W(b)[:3, 3]*(0.45 if 'Leg' in a or 'Arm' in a else 0.5)) for a, b, m in MASS)/sum(m for *_, m in MASS)
def hl_pose(s, al):
    """s — подъём ног 0..1, al — на сколько градусов руки отклонены назад от вертикали."""
    lum = 30*s; tr = -9*s; leg = 2+(HL_TOP-2)*s; kn = 6+9*np.sin(np.pi*min(1, s))                             # поясница подкручивается, корпус чуть отклонён назад
    P = dict(live=0.5, toefollowL=1, toefollowR=1, pelvis=(tr-lum-3*(1-s), 0, 0), spine=(lum+3*(1-s), 0, 0), spw=(0.46, 0.34, 0.20), neck=-3+7*s, head=2, clav=(13-3*s, 13-3*s), toe=5, footL=(0.1, 0), footR=(-0.1, 0), hips=(0, 0, 0))
    rel = mid_shoulder_rel(P); L = np.sqrt((REACH*0.992)**2-(HL_G-abs(shoulder(P, 'Left')[0]))**2); a = np.radians(al)
    P['hips'] = np.array([0, HB_Y-L*np.cos(a), -L*np.sin(a)])-rel; W = body_W(P)
    for k, sd, sg in (('L', 'Left', 1), ('R', 'Right', -1)):
        hj = W(sd+'UpLeg')[:3, 3]; Lm = LIMB[(sd, 'leg')]; t, c = np.radians(leg+kn*0.45), np.radians(leg-kn*0.55)
        u = nz([-sg*0.02, -np.cos(t), np.sin(t)]); l = nz([-sg*0.02, -np.cos(c), np.sin(c)])
        P['foot'+k] = foot_on_bench(hj+Lm['la']*u+Lm['lb']*l, 32+8*s-np.degrees(c), sd, 5); P['knee'+k] = nz(u-l)
        P['grip'+k] = np.array([sg*HL_G, HB_Y, 0.0]); P['elbow'+k] = np.array([sg*0.8, 0, -0.6]); P['axis'+k] = np.array([1.0, 0, 0]); P['palm'+k] = np.array([0, 0.2, 1.0])
    return P
def _hl_lean(s):
    lo, hi = -10.0, 40.0                                              # центр тяжести всегда под перекладиной — человек не качается
    for _ in range(18):
        m = (lo+hi)/2; P = hl_pose(s, m); n = len(WARN); c, _ = solve_grip(P, 3); del WARN[n:]
        if com(rig.world(c, 0))[2] > 0.0: lo = m
        else: hi = m
    return (lo+hi)/2
HL_S = np.linspace(0, 1, 13); HL_A = np.array([_hl_lean(s_) for s_ in HL_S]); print('  leg raise: grip %.3f, arms lean' % HL_G, HL_A.round(1)); TW_PREV.clear()
_hlA = _PC(HL_S, HL_A)
def hlr_fn(P): P.update(hl_pose(P['s'], float(_hlA(np.clip(P['s'], 0, 1))))); return P
animate('hanging_leg_raise', [(0, dict(s=0)), (0.10, dict(s=0)), (1.30, dict(s=1)), (1.40, dict(s=1)), (3.1, dict(s=0))],
        props_fn=lambda c, N: [(PFRAME, 'show', None)], hand='fist15', grip=True, fn=hlr_fn)

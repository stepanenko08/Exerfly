# Бёрпи: стойка → присед с упором руками → прыжок ногами назад → отжимание → прыжок ногами к рукам → выпрыгивание. Запускается в конце proc_ex.py.
from scipy.interpolate import CubicHermiteSpline as _CH
def _hm(keys):
    """Плавная кривая по точкам (время, значение[, скорость]): скорость, если не задана, подбирается без выбросов."""
    t = np.array([k[0] for k in keys], float); v = np.array([k[1] for k in keys], float); d = _PC(t, v).derivative()(t)
    for i, k in enumerate(keys):
        if len(k) > 2: d[i] = k[2]
        elif i in (0, len(keys)-1): d[i] = 0.0
    return _CH(t, v, d)
BP_HX = PU_HX; BP_WZ = PU_WZ; BP_F0 = BP_WZ-0.320                         # кисти, как в отжимании; подушечки стоп — позади кистей
BP_SX = 0.150                                                            # половина ширины стойки
# моменты, с: ладони на полу, стопы оторвались, планка, вниз, низ, вверх, верх, стопы оторвались, стопы у рук, ладони оторвались, отрыв от пола
B_C, B_L, B_P, B_D0, B_D1, B_U0, B_U1, B_J, B_Q, B_R, B_O, B_T = 0.92, 1.20, 1.60, 1.70, 2.28, 2.34, 2.90, 3.02, 3.42, 3.60, 4.16, 5.40
BP_H = 0.17; _G = 9.81                                                    # высота прыжка, м
def bp_P(pel, sp=0.0, foot=None, clav=0.0, head=0.0, kneeout=4, toe=10, hips=(0, 0.9, 0)):
    f = foot or (0.0, MW_T); P = dict(hips=tuple(hips), pelvis=(pel, 0, 0), spine=(sp, SH_YAW, 0), clav=(clav, clav), headabs=(head, 0, 0), toe=toe, kneeout=kneeout)
    for k, sg in (('L', 1), ('R', -1)): P['foot'+k] = (sg*BP_SX, BP_F0, f[0], f[1])
    return P
def bp_up(pel, sp, knee, heel=0.0, com=-0.060, **kw):
    """Поза стоя/в приседе: высота — по углу колена, глубина — вес над серединой стопы."""
    P = bp_P(pel, sp, foot=(heel, MW_T), **kw); r = mid_shoulder_rel(P); P['hips'] = (0, 0.9, BP_F0+com-0.55*r[2]); P['hips'] = hips_for_knee(P, 'Left', knee); return P
# ---- ладони на коврике: поворот кисти и высота запястья ----
def _bp_palms():
    P = pu_body(PU_TOP)
    for k, sg in (('L', 1), ('R', -1)): P['hand'+k] = np.array([sg*BP_HX, PU_WY, BP_WZ]); P['elbow'+k] = nz(np.array([sg*0.80, 0.25, -0.75])); P['palm'+k] = np.array([0, 0, -1.0])
    TW_PREV.clear(); c, _ = solve(P); curl(c, 1, FLAT); pu_palms(c, 1); W = rig.world(c, 0); TW_PREV.clear(); WARN.clear()
    return {k: (W(sd+'Hand')[:3, 3].copy(), wrot(W(sd+'Hand'))@RW[sd+'Hand'].T) for k, sd in (('L', 'Left'), ('R', 'Right'))}
BP_HAND = _bp_palms(); BP_WY = (BP_HAND['L'][0][1]+BP_HAND['R'][0][1])/2
# ---- корпус, пока ладони на полу: ведут плечи ----
_PT, _PB = _sh(pu_body(PU_TOP)), _sh(pu_body(PU_LOW)); _sx = abs(shoulder(pu_body(PU_TOP), 'Left')[0]); _hd = lambda phi: 90-phi-13
def _sy(r, dz): return BP_WY+np.sqrt((r*ARM_LEN)**2-(BP_HX-_sx)**2-dz**2)
_dzt = _PT[2]-BP_WZ
def _bpk(rows): t = [r[0] for r in rows]; return lambda i: [(a, r[i]) if not isinstance(r[i], tuple) else (a,)+r[i] for a, r in zip(t, rows)]
#        время, плечи (y), плечи (z), таз, грудной отдел, голова
_A = [(B_C, (_sy(0.985, -0.035), -0.55), (BP_WZ-0.035, 0.25), 52, 58, 34), (B_C+0.14, _sy(0.978, 0.0), BP_WZ+0.0, 54, 59, 38), (B_L, _sy(0.984, 0.035), BP_WZ+0.035, 64, 54, 44),
      ((B_L+B_P)/2, _sy(0.992, 0.050), BP_WZ+0.050, 82, 16, 54), (B_P, _sy(0.984, 0.035), BP_WZ+0.035, 90-PU_TOP+1, -2, _hd(PU_TOP)), (B_D0, _PT[1], _PT[2], 90-PU_TOP, 0, _hd(PU_TOP))]
_Z = [(B_U1, _PT[1], _PT[2], 90-PU_TOP, 0, _hd(PU_TOP)), (B_J, _sy(0.986, 0.035), BP_WZ+0.035, 90-PU_TOP-1, 1, _hd(PU_TOP)), ((B_J+B_Q)/2, _sy(0.992, 0.050), BP_WZ+0.050, 82, 18, 52),
      (B_Q, _sy(0.982, 0.020), BP_WZ+0.020, 57, 56, 40), (B_R, (_sy(0.985, -0.030), 0.45), (BP_WZ-0.030, -0.30), 52, 58, 28)]
def bp_floor(rows): g = _bpk(rows); return [_hm(g(i)) for i in range(1, 6)]
_fa, _fz = bp_floor(_A), bp_floor(_Z)
def bp_phase(t):                                                         # отжимание: 1 — вверху, 0 — внизу
    return 1-ease(np.clip((t-B_D0)/(B_D1-B_D0), 0, 1))+ease(np.clip((t-B_U0)/(B_U1-B_U0), 0, 1))
def bp_trunk_floor(t):
    if t <= B_D0: v = [f(t) for f in _fa]
    elif t >= B_U1: v = [f(t) for f in _fz]
    else: phi = PU_LOW+(PU_TOP-PU_LOW)*bp_phase(t); B = pu_body(phi); s = _sh(B); v = [s[1], s[2], 90-phi, 0.0, _hd(phi)]
    P = bp_P(float(v[2]), float(v[3]), head=float(v[4])); r = mid_shoulder_rel(P); return np.array([v[0]-r[1], v[1]-r[2], v[2], v[3], v[4], 0.0], float)      # таз y, z, наклон, грудь, голова, ключицы
# ---- корпус без опоры на руки ----
_e = 0.01; _h0, _h0d = bp_trunk_floor(B_C), (bp_trunk_floor(B_C+_e)-bp_trunk_floor(B_C))/_e; _h1, _h1d = bp_trunk_floor(B_R), (bp_trunk_floor(B_R)-bp_trunk_floor(B_R-_e))/_e
_v = lambda P: np.array([P['hips'][1], P['hips'][2], P['pelvis'][0], P['spine'][0], P['headabs'][0], P['clav'][0]], float)
ST0 = _v(bp_up(0.5, 0, 175.5)); TK = _v(bp_up(-2, -5, 173, heel=50, com=-0.015, head=-10, clav=12)); LD = _v(bp_up(7, -2, 158, heel=36, com=-0.020, head=8, clav=6)); LD[1] = 0.5*LD[1]+0.5*TK[1]
_vy = np.sqrt(2*_G*BP_H); B_F = B_O+(_vy+np.sqrt(_vy**2+2*_G*max(0.0, TK[0]-LD[0])))/_G; _vl = _vy-_G*(B_F-B_O)
_down = [(0.0, ST0, 0*ST0), (0.10, ST0, 0*ST0), (0.36, _v(bp_up(25, 2, 128, head=14))), (0.64, _v(bp_up(39, 26, 86, heel=5, head=28))), (B_C, _h0, _h0d)]
_dt = np.zeros(6); _dt[0] = _vy; _dl = np.zeros(6); _dl[0] = _vl; _dl[2] = 55
_rise = [(B_R, _h1, _h1d), (B_R+0.24, _v(bp_up(37, 22, 82, heel=4, head=12))), (B_O, TK, _dt)]
_land = [(B_F, LD, _dl), (B_F+0.20, _v(bp_up(24, 3, 122, head=12))), (B_F+0.62, _v(bp_up(2, 0, 173))), (B_T-0.06, ST0, 0*ST0), (B_T, ST0, 0*ST0)]
def _vec(keys): F = [_hm([(k[0], k[1][i])+((k[2][i],) if len(k) > 2 else ()) for k in keys]) for i in range(6)]; return lambda t: np.array([float(f(t)) for f in F])
_vd, _vr, _vn = _vec(_down), _vec(_rise), _vec(_land)
def bp_trunk(t):
    if t < B_C: return _vd(t)
    if t <= B_R: return bp_trunk_floor(t)
    if t <= B_O: return _vr(t)
    if t < B_F:
        u = (t-B_O)/(B_F-B_O); q = TK+(LD-TK)*u*u*(3-2*u); q[0] = TK[0]+_vy*(t-B_O)-_G*(t-B_O)**2/2; return q
    return _vn(t)
# ---- стопы: глубина подушечки, высота, наклон, полуширина, разворот, сгиб носка ----
PL_P = PU_HEEL-PU_TOP
_fzt = _hm([(0, BP_F0), (B_L-0.02, BP_F0), (B_L+0.10, BP_F0-0.34*(BP_F0-PU_BZ)), (B_L+0.20, BP_F0-0.72*(BP_F0-PU_BZ)), (B_P-0.09, PU_BZ+0.055*(BP_F0-PU_BZ)), (B_P, PU_BZ, 0), (B_J, PU_BZ, 0), (B_J+0.09, PU_BZ+0.15*(BP_F0-PU_BZ)), (B_Q-0.10, BP_F0-0.18*(BP_F0-PU_BZ)), (B_Q, BP_F0, 0), (B_T, BP_F0)])
_fyt = _hm([(0, 0), (B_L-0.01, 0), (B_L+0.09, 0.050), (B_L+0.20, 0.070), (B_P-0.07, 0.035), (B_P, 0, -0.35), (B_P+0.01, 0, 0), (B_J, 0, 0), (B_J+0.10, 0.055), (B_J+0.20, 0.075), (B_Q-0.07, 0.035), (B_Q, 0, -0.35), (B_Q+0.01, 0, 0), (B_T, 0)])
_fpt = _hm([(0, 0), (0.45, 0), (B_C, 13), (B_L-0.12, 15), (B_L, 30), (B_L+0.13, 72), (B_P-0.05, PL_P+6), (B_P, PL_P), (B_J-0.10, PL_P), (B_J, PL_P+10), (B_J+0.12, 66), (B_Q-0.08, 30), (B_Q, 22), (B_Q+0.10, 12), (B_R, 11), (B_R+0.22, 3), (B_O-0.16, 5), (B_O, 50), (B_O+0.10, 66), (B_F-0.08, 44), (B_F, 36), (B_F+0.11, 0), (B_T, 0)])
_fxt = _hm([(0, 0), (B_L, 0), (B_P-0.04, 1), (B_J, 1), (B_Q-0.04, 0), (B_T, 0)])                                                                  # 0 — стойка, 1 — планка
_ftt = _hm([(0, 0), (B_L, 0), (B_L+0.10, 1), (B_P-0.06, 0), (B_J, 0), (B_J+0.10, 1), (B_Q-0.02, 0), (B_O, 0), (B_O+0.09, 1), (B_F-0.05, 0.1), (B_F, 0), (B_T, 0)])                     # носки в воздухе расслаблены
_knf = _hm([(0, 173), (0.5*(B_F-B_O), 176), (B_F-B_O, 158)])
# ---- руки без опоры: плечо и предплечье вперёд от вертикали, отведение ----
_aA = _hm([(0, -1), (0.12, -1), (0.45, 22), (B_C, 34), (B_R, -4), (B_R+0.14, -8), (B_R+0.30, 26), (B_O-0.10, 100), (B_O+0.04, 156), (B_O+0.18, 169), (B_F-0.04, 156), (B_F+0.12, 78), (B_F+0.28, 18), (B_F+0.44, -10), (B_F+0.68, -3), (B_T-0.08, -1), (B_T, -1)])
_aB = _hm([(0, 13), (0.12, 13), (0.45, 44), (B_C, 44), (B_R, 12), (B_R+0.14, 20), (B_R+0.30, 74), (B_O-0.10, 142), (B_O+0.04, 172), (B_O+0.18, 178), (B_F-0.04, 173), (B_F+0.12, 136), (B_F+0.28, 82), (B_F+0.44, 38), (B_F+0.68, 15), (B_T-0.08, 13), (B_T, 13)])
_aO = _hm([(0, 9), (B_C, 8), (B_R, 12), (B_O, 13), (B_O+0.2, 9), (B_F+0.2, 15), (B_F+0.62, 10), (B_T, 9)])
B_TW = {}
def bp_fn(P):
    t = P['t']; v = bp_trunk(t); x = float(_fxt(t)); L, R = P, None
    Q = bp_P(v[2], v[3], clav=v[5], head=v[4], hips=(0, v[0], v[1]), kneeout=4*(1-x), toe=10*(1-x)); pit = float(_fpt(t)); hv = MW_T+max(0.0, float(_fyt(t))); fz = float(_fzt(t)); hx = BP_SX+(0.10-BP_SX)*x
    if B_O < t < B_F:                                                    # полёт: ноги почти прямые под тазом
        W = body_W(Q); Lm = LIMB[('Left', 'leg')]; a, b = Lm['la'], Lm['lb']; L_ = np.sqrt(a*a+b*b-2*a*b*np.cos(np.radians(float(_knf(t-B_O))))); hj = W('LeftUpLeg')[:3, 3]; an = heel_ball(np.array([hx, BALL_Y, fz]), pit, 'Left', 10); hv = max(MW_T, hj[1]-np.sqrt(L_**2-(hj[0]-an[0])**2-(hj[2]-an[2])**2)-an[1])
    for k, sg in (('L', 1), ('R', -1)):
        Q['foot'+k] = (sg*hx, fz, pit, hv); Q['toep'+k] = pit*0.8*float(np.clip(_ftt(t), 0, 1)); y_ = np.radians(sg*Q['toe']+sg*Q['kneeout']); f = np.array([np.sin(y_), 0, np.cos(y_)]); Q['knee'+k] = nz(f*(1-x)+np.array([0, -1.0, 0.15])*x)
    for _ in range(2):                                                   # подошва не входит в коврик (по коже)
        W = body_W(Q)
        for k, sd in (('L', 'Left'), ('R', 'Right')):
            low = skin(W, R_FOOT[sd])[:, 1].min(); f_ = list(Q['foot'+k]); f_[3] += max(0, MW_T-0.001-low); Q['foot'+k] = tuple(f_)
    w = sm(t, B_C-0.40, B_C)*(1-sm(t, B_R, B_R+0.26)); wr = sm(t, B_C-0.42, B_C-0.07)*(1-sm(t, B_R+0.02, B_R+0.26)); A, B = float(_aA(t)), float(_aB(t)); free = {}
    for k, sg in (('L', 1), ('R', -1)):
        Q = dict(Q); S = shoulder(Q, 'Left' if k == 'L' else 'Right'); curl_fk(Q, k, A, B, float(_aO(t)), 0.10); a = np.radians(A); pf = np.array([sg*0.30, -np.sin(a), -np.cos(a)]); pw = np.array([sg*0.80, 0.25, -0.75])
        h = Q['hand'+k]*(1-w)+BP_HAND[k][0]*w; h[1] += 0.05*np.sin(np.pi*w)*(t < B_C); Q['hand'+k] = h; Q['elbow'+k] = nz(pf*(1-w)+pw*w); Q['palm'+k] = nz(np.array([-sg*1.0, 0, -0.10]))
    keep = dict(TW_PREV); TW_PREV.clear(); TW_PREV.update(B_TW); c, _ = solve(Q); B_TW.update(TW_PREV); W = rig.world(c, 0); TW_PREV.clear(); TW_PREV.update(keep)
    for k, sd in (('L', 'Left'), ('R', 'Right')):
        D0 = wrot(W(sd+'Hand'))@RW[sd+'Hand'].T; Q['Dh'+k] = _part(BP_HAND[k][1]@D0.T, wr)@D0
    if 0 < w < 1:                                                        # кисть не входит в коврик, пока опускается и поднимается
        c = curl(solve(Q)[0], 1, FLAT); W = rig.world(c, 0)
        for k, sd in (('L', 'Left'), ('R', 'Right')): low = np.percentile(skin(W, R_HAND[sd])[:, 1], 1); Q['hand'+k] = Q['hand'+k]+np.array([0, max(0, MW_T-0.002-low), 0])
    P.clear(); P.update(Q); P['t'] = t; P['twc'] = 1; return P
def bp_fingers(clip, N):
    """Пальцы: расслаблены, на коврике — прямая ладонь."""
    for sd in ('Left', 'Right'):
        A, Z = (HANDS[sd]['poses'][q] for q in ('relax', 'flat')); w = np.array([sm(f/FPS, B_C-0.35, B_C-0.05)*(1-sm(f/FPS, B_R+0.05, B_R+0.30)) for f in range(N)])[:, None]
        for bn in A: a, z = np.array(A[bn], float), np.array(Z[bn], float); z = z if a@z >= 0 else -z; q = a*(1-w)+z*w; clip[bn] = {'rotation': q/np.linalg.norm(q, axis=1, keepdims=True)}
print('  burpee: hips stand %.3f takeoff %.3f, floor squat %.3f/%.3f, landing at %.2f s' % (ST0[0], TK[0], _h0[0], _h1[0], B_F))
animate('burpee', [(0, dict(s=0)), (B_T, dict(s=1))], props_fn=lambda c, N: [(MATW, 'show', None)], hand=RELAX, fn=bp_fn, clear=bp_fingers, live=False)

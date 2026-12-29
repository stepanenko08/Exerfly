# Велотренажёр: сам тренажёр (корпус с маховиком, седло, руль, пульт, шатуны, педали с ремешками) и ровное кручение педалей. Запускается в конце proc_ex.py.
BK_CARD = bool(os.environ.get('BK_CARD'))                                 # короткая петля для карточки каталога: 3 с, без взгляда на экран
BK_RPM = 80; BK_REV = 4 if BK_CARD else 8; BK_T = BK_REV*60/BK_RPM        # 8 оборотов за 6 с — 80 оборотов в минуту
BK_BREATHS = 1 if BK_CARD else 3; BK_FPS = 60                             # вдохов за петлю; кадров в секунду
BK_BB = np.array([0, 0.300, 0.0]); BK_LC = 0.170                          # ось каретки, длина шатуна
BK_CX0, BK_CX1 = 0.060, 0.074                                            # шатун по X (внутренняя и внешняя сторона)
BK_SETBACK = 0.215                                                       # тазобедренный сустав позади оси каретки
BK_KNEE = 147.5                                                          # колено в нижней точке, градусов
BK_PEL, BK_SP, BK_HEAD = 6.0, 16.0, 8.0                                 # наклон таза, грудного отдела, взгляд
BK_GX = 0.238; BK_DROP = 32.0; BK_ELB = 142.0                            # руль: кисти от середины, руки вниз от плеч, локоть
BK_FLY = 2                                                               # маховик крутится в 2 раза быстрее шатунов
PED_TOP = 0.013                                                          # верх педали от оси
BK_GRIP_R = 0.0150                                                       # толщина ручки руля (пена)

# ---------------- стопа: ровно вперёд, подушечка над осью педали ----------------
BK_YAW, BK_FOOT = {}, {}
_Wr = rig.world({}, 0)
for _sd in ('Left', 'Right'):
    _v = RP[_sd+'ToeBase']-RP[_sd+'Foot']; BK_YAW[_sd] = float(np.degrees(np.arctan2(_v[0], _v[2])))
    BK_FOOT[_sd] = (skin(_Wr, R_FOOT[_sd])-RP[_sd+'ToeBase'])@Ry(-BK_YAW[_sd]).T          # стопа «прямо», от подушечки
_F = BK_FOOT['Left']; _b = _F[np.abs(_F[:, 2]) < 0.03]
BK_DB = PED_TOP-_b[:, 1].min()+0.0008                                     # от оси педали до подушечки по нормали
_fb = _F[(_F[:, 2] > -0.04) & (_F[:, 2] < 0.06)]; BK_FX = (_fb[:, 0].min(), _fb[:, 0].max())     # ширина стопы у подушечки (левая: внутрь — минус)
BK_XB = max(0.125, BK_CX1+0.008-BK_FX[0]+0.002)                           # подушечка — тут; внутренний край стопы не задевает шатун
BK_PW = (BK_FX[1]-BK_FX[0])+0.010; BK_PC = (BK_FX[0]+BK_FX[1])/2           # ширина педали, её середина от подушечки (левая)
print('  bike: foot yaw L %.1f R %.1f, ball above pedal axis %.3f, foot width %.3f..%.3f, ball x %.3f' % (BK_YAW['Left'], BK_YAW['Right'], BK_DB, *BK_FX, BK_XB))
def bk_pitch(a):                                                          # голеностоп работает: при нажиме стопа почти ровная, внизу и на подъёме пятка выше
    return 10.0-13.0*np.cos(a-np.radians(48))
def bk_spindle(a, sg): return BK_BB+np.array([sg*BK_XB, BK_LC*np.cos(a), BK_LC*np.sin(a)])
def bk_feet(P, th):
    for k, sd, sg, d in (('L', 'Left', 1, 0.0), ('R', 'Right', -1, np.pi)):
        a = th+d; h = bk_pitch(a); b = bk_spindle(a, sg)+Rx(h)@np.array([0, BK_DB, 0])
        P['foot'+k] = (b[0], b[2], h, b[1]-BALL_Y); P['Dfoot'+k] = Rx(h)@Ry(-BK_YAW[sd]); P['toefollow'+k] = True; P['knee'+k] = np.array([0, 0.15, 1.0])
    return P
def bk_body(hips):
    return dict(hips=tuple(hips), pelvis=(BK_PEL, 0, 0), spine=(BK_SP, SH_YAW, 0), spw=(0.30, 0.35, 0.35), headabs=(BK_HEAD, 0, 0), clav=(-3, -3), toe=0)
def _bump(t, a, b, c, d):                                                 # плавно 0 → 1 (a..b), держится, 1 → 0 (c..d)
    q = lambda x: x*x*x*(x*(6*x-15)+10); return q(np.clip((t-a)/(b-a), 0, 1))*(1-q(np.clip((t-c)/(d-c), 0, 1)))
def bk_live(P, th, t):
    """Живой корпус: плечи покачиваются в такт педалям, грудь дышит, взгляд опускается на экран. Всё — целое число циклов за петлю."""
    s = np.sin(th-np.radians(25)); c2 = np.cos(2*(th-np.radians(80)))        # s > 0 — нажимает левая нога; c2 — толчок каждой ноги
    slow = 2*np.pi*t/BK_T; b = np.sin(BK_BREATHS*slow); k = 1+0.22*np.sin(slow+0.8); s2 = np.sin(th-np.radians(55))      # k — усилие чуть «плавает», плечи догоняют таз
    P['pelvis'] = (BK_PEL+0.25*c2, -1.1*s*k, -0.6*s*k)                       # таз почти неподвижен: 1° в такт
    P['spine'] = (BK_SP+1.3*b+0.6*c2*k, SH_YAW+3.0*s2*k, -1.2*s2*k)          # плечи навстречу тазу и к нажимающей ноге
    g = 0.0 if BK_CARD else _bump(t, 2.1, 2.7, 3.9, 4.6)                     # взгляд на экран и обратно
    P['headabs'] = (BK_HEAD+15.0*g+0.9*b+0.8*np.cos(2*(th-np.radians(115))), 1.4*np.sin(slow+2.0)*(1-g)+0.8*s2, -0.9*s2)
    P['neckw'] = 0.5; w = 1.3*(b+1)/2
    P['clav'] = (-3+w+1.3*max(0.0, s2), -3+w+1.3*max(0.0, -s2)); return P
def bk_knee(P, side='Left'):
    n = len(WARN); c, _ = solve({k: v for k, v in P.items() if not k.startswith(('hand', 'grip'))}); del WARN[n:]; W = rig.world(c, 0)
    h, q, a = (W(side+j)[:3, 3] for j in ('UpLeg', 'Leg', 'Foot')); u, v = h-q, a-q; return float(np.degrees(np.arccos(u@v/np.linalg.norm(u)/np.linalg.norm(v)))), W
# ---------------- посадка: высота седла по колену внизу ----------------
_o = body_W(bk_feet(bk_body((0, 0, 0)), 0.0))('LeftUpLeg')[:3, 3]; BK_HZ = BK_BB[2]-BK_SETBACK-_o[2]
_TH = np.radians(np.arange(0, 360, 10))
def _kmax(y): return max(bk_knee(bk_feet(bk_body((0, y, BK_HZ)), t))[0] for t in _TH)
_lo, _hi = 0.80, 1.20
for _ in range(22):
    _m = (_lo+_hi)/2
    if _kmax(_m) > BK_KNEE: _hi = _m
    else: _lo = _m
BK_HIPS = np.array([0, (_lo+_hi)/2, BK_HZ]); _ks = [bk_knee(bk_feet(bk_body(BK_HIPS), t))[0] for t in _TH]
print('  bike: hips %s, knee %.0f..%.0f (bottom at %d deg)' % (BK_HIPS.round(3), min(_ks), max(_ks), np.degrees(_TH[int(np.argmax(_ks))])))
# ---------------- низ ягодиц: своя кость с каждой стороны ----------------
# В сетке низ ягодиц привязан к бедру и ходил бы по седлу на 3–6 см. Часть веса бедра отдана новым костям Left/RightSeatUpLeg (дети UpLeg, в покое совпадают с ним —
# остальные анимации не меняются): в велотренажёре они почти стоят вместе с тазом, и тело лежит на седле, а бедро ходит отдельно.
BK_SEAT = dict(y0=0.0, y1=-0.30, z0=-0.09, z1=0.06, follow=0.0, flex=5.0)     # где кость действует полностью / кончается (от тазобедренного, вниз и вперёд); доля хода бедра; подворот вверх
def _ss(x): x = np.clip(x, 0, 1); return x*x*(3-2*x)
def bk_seat_bones():
    global SK_J, SK_W, SK_N, SK_IBM
    V0 = skin(_Wr, np.ones(len(SK_V), bool)); node = [n for n in dst.nodes if n.skin is not None][0]; J, Wt = SK_J.copy(), SK_W.copy(); ibm = [SK_IBM]
    for sd in ('Left', 'Right'):
        u = JOINTS[sd+'UpLeg']; nm = dst.nodes[u].name; dst.nodes.append(Node(name=nm.replace(sd+'UpLeg', sd+'SeatUpLeg'), translation=[0, 0, 0], rotation=[0, 0, 0, 1], scale=[1, 1, 1], children=[]))
        i = len(dst.nodes)-1; dst.nodes[u].children = (dst.nodes[u].children or [])+[i]; dst.skins[0].joints.append(i); JOINTS[sd+'SeatUpLeg'] = i; rig.idx[sd+'SeatUpLeg'] = i; rig.parent[i] = u
        k = SK_N.index(sd+'UpLeg'); SK_N = SK_N+[sd+'SeatUpLeg']; ibm.append(SK_IBM[k:k+1]); d = V0-RP[sd+'UpLeg']; o = BK_SEAT
        m = _ss((d[:, 1]-o['y1'])/(o['y0']-o['y1']))*_ss((o['z1']-d[:, 2])/(o['z1']-o['z0']))
        for v in np.where((SK_W*(SK_J == k)).sum(1)*m > 1e-3)[0]:
            c = int(np.where((SK_J[v] == k) & (SK_W[v] > 0))[0][0]); e = int(np.argmin(Wt[v]+(np.arange(4) == c)))
            if Wt[v, e] > 1e-3: continue                                      # нет свободного места — вершина остаётся как была
            Wt[v, e] = Wt[v, c]*m[v]; J[v, e] = len(SK_N)-1; Wt[v, c] *= 1-m[v]
    SK_J, SK_W, SK_IBM = J, Wt, np.concatenate(ibm); off = 0
    for p in _ps:
        n = dst.accessors[p.attributes.POSITION].count
        for ai, arr, dt in ((p.attributes.JOINTS_0, J, None), (p.attributes.WEIGHTS_0, Wt, '<f4')):
            a = dst.accessors[ai]; bv = dst.bufferViews[a.bufferView]; dt = np.dtype({5126: '<f4', 5123: '<u2', 5121: 'u1'}[a.componentType]); o = (bv.byteOffset or 0)+(a.byteOffset or 0); st = bv.byteStride or dt.itemsize*4
            for q in range(n): blob[o+q*st:o+q*st+dt.itemsize*4] = arr[off+q].astype(dt).tobytes()
        off += n
    dst.skins[0].inverseBindMatrices = add_acc(SK_IBM.transpose(0, 2, 1).reshape(-1, 16), 'MAT4')
bk_seat_bones(); BK_CTR = {}
from scipy.spatial.transform import Rotation as _RR
def bk_seat(c, W):
    """Поворот костей седалища: почти неподвижны относительно таза."""
    H = wrot(W('Hips'))@RW['Hips'].T
    for sd in ('Left', 'Right'):
        Du = H.T@wrot(W(sd+'UpLeg'))@RW[sd+'UpLeg'].T                        # бедро относительно таза
        Ds = _RR.from_rotvec(_RR.from_matrix(Du@BK_CTR[sd].T).as_rotvec()*BK_SEAT['follow']).as_matrix()@Rx(-BK_SEAT['flex'])@BK_CTR[sd]
        c[sd+'SeatUpLeg'] = {'rotation': mat2q(RW[sd+'UpLeg'].T@Du.T@Ds@RW[sd+'UpLeg'])[None]}
    return c
def bk_pose(th, t):                                                       # поза без рук (для замеров): матрицы костей
    P = bk_live(bk_feet(bk_body(BK_HIPS), th), th, t); n = len(WARN); c, _ = solve(P); del WARN[n:]; W = rig.world(c, 0); return rig.world(bk_seat(c, W), 0) if BK_CTR else W
_d = {sd: [] for sd in ('Left', 'Right')}
for _t in _TH:
    _w = bk_pose(_t, 0.0)
    for sd in _d: _d[sd].append((wrot(_w('Hips'))@RW['Hips'].T).T@wrot(_w(sd+'UpLeg'))@RW[sd+'UpLeg'].T)
BK_CTR = {sd: _RR.from_matrix(np.array(v)).mean().as_matrix() for sd, v in _d.items()}
# ---------------- седло по форме тела ----------------
R_SEAT = region('Hips', 'UpLeg')
BK_SZ = BK_BB[2]-BK_SETBACK-0.040                                         # середина широкой части седла — под низом ягодиц
SD_Z = np.array([-0.090, -0.078, -0.056, -0.030, -0.008, 0.010, 0.030, 0.060, 0.110, 0.140, 0.155])      # седло вдоль, м
SD_W = np.array([0.140, 0.196, 0.226, 0.224, 0.190, 0.130, 0.084, 0.062, 0.052, 0.046, 0.034])            # ширина
SD_H = np.array([0.050, 0.062, 0.070, 0.070, 0.068, 0.064, 0.058, 0.050, 0.044, 0.040, 0.032])            # толщина
SD_DY = np.array([0.008, 0.007, 0.004, 0.0, -0.004, -0.008, -0.012, -0.017, -0.023, -0.028, -0.033])        # нос чуть ниже
SD_P = 3.0; SG = 0.005
_gx, _gz = np.arange(-0.13, 0.1301, SG), np.arange(-0.11, 0.1701, SG)
_lv = [(skin(bk_pose(2*np.pi*BK_REV*q/36+0.0, BK_T*q/36), R_SEAT)) for q in range(36)]
def _under(V):                                                            # низ тела над сеткой седла
    out = np.full((len(_gx), len(_gz)), np.nan); d = V-[0, 0, BK_SZ]; from_ = cKDTree(d[:, [0, 2]])
    for i, x in enumerate(_gx):
        for j, ids in enumerate(from_.query_ball_point(np.c_[np.full(len(_gz), x), _gz], 0.011)):
            if ids: out[i, j] = d[ids, 1].min()
    return out
from scipy.ndimage import gaussian_filter, grey_erosion
_U = np.array([_under(v) for v in _lv]); _bad = np.isnan(_U)
_mv = np.where(_bad.any(0), np.nan, _U.max(0)-_U.min(0)); BK_ENV = np.where(_bad, 9.0, _U).min(0); BK_ENV = np.minimum(BK_ENV, BK_ENV[::-1])
_core = (np.abs(_gx)[:, None] < 0.075) & (np.abs(_gz+0.040)[None] < 0.032); np.save(DST+'.mv.npy', _mv); print('  bike: under body over saddle, moves %.1f mm mean, %.1f max; env %.3f..%.3f' % (np.nanmean(_mv[_core])*1000, np.nanmax(_mv[_core])*1000, BK_ENV[_core].min(), BK_ENV[_core].max()))
BK_SY = float(np.percentile(BK_ENV[_core], 60))                            # верх седла; где тело ниже — мягкая накладка прогнута по телу
_E = gaussian_filter(grey_erosion(np.minimum(BK_ENV, BK_SY+0.03), size=(3, 3)), 1.2)
from scipy.interpolate import RegularGridInterpolator as _RGI
_env = _RGI((_gx, _gz), _E, bounds_error=False, fill_value=9.0)
def sd_section(z, th):
    """Сечение седла: сверхэллипс, верх прогнут под телом. → точки (x, y) по углам th."""
    w, h = np.interp(z, SD_Z, SD_W)/2, np.interp(z, SD_Z, SD_H); cy = BK_SY+np.interp(z, SD_Z, SD_DY)-h/2; c, s_ = np.cos(th), np.sin(th)
    x = np.sign(c)*np.abs(c)**(2/SD_P)*w; y = cy+np.sign(s_)*np.abs(s_)**(2/SD_P)*h/2; lim = np.maximum(_env(np.c_[x, np.full(len(x), z)])-0.0015, cy-h*0.30); return x, np.where(s_ > 0, np.minimum(y, lim), y)
# ---------------- руль: локти мягкие ----------------
open_fist('fist17', BK_GRIP_R+0.001)                                       # пальцы обхватывают пену ручки, не входя в неё
BK_HO = {'L': np.zeros(3), 'R': np.zeros(3)}                                 # сдвиг кулака от оси ручки: ладонь лежит на пене, а не в ней
_P0 = bk_feet(bk_body(BK_HIPS), 0.0); _S = {k: shoulder(_P0, sd) for k, sd in (('L', 'Left'), ('R', 'Right'))}
def bk_arms(P, G):
    for k, sg in (('L', 1), ('R', -1)):
        P['grip'+k] = np.array([sg*BK_GX, G[0], G[1]])+BK_HO[k]; P['axis'+k] = np.array([1.0, 0, 0]); P['palm'+k] = np.array([0, -1.0, 0.25]); P['elbow'+k] = nz(np.array([sg*0.55, -0.70, -0.30]))
    return P
def bk_elbow(G):
    P = bk_arms(dict(_P0), G); n = len(WARN); TW_PREV.clear(); c, _ = solve_grip(P); TW_PREV.clear(); del WARN[n:]; W = rig.world(c, 0); e = []
    for sd in ('Left', 'Right'):
        a, b, h = (W(sd+j)[:3, 3] for j in ('Arm', 'ForeArm', 'Hand')); u, v = a-b, h-b; e.append(np.degrees(np.arccos(u@v/np.linalg.norm(u)/np.linalg.norm(v))))
    return float(np.mean(e))
_sm = (_S['L']+_S['R'])/2; _dr = np.array([np.cos(np.radians(BK_DROP)), -np.sin(np.radians(BK_DROP))])    # (z, y)
_lo, _hi = 0.30, 0.70
for _ in range(18):
    _m = (_lo+_hi)/2; G = np.array([_sm[1], _sm[2]])+_dr[::-1]*_m
    if bk_elbow(G) > BK_ELB: _hi = _m
    else: _lo = _m
BK_G = np.array([_sm[1], _sm[2]])+_dr[::-1]*(_lo+_hi)/2                    # (y, z) середины ручек
print('  bike: shoulders y %.3f z %.3f, grips y %.3f z %.3f, elbow %.0f' % (_sm[1], _sm[2], BK_G[0], BK_G[1], bk_elbow(BK_G)))
def bk_hand_fit():
    """Сдвинуть кулак так, чтобы кисть (ладонь и сжатые пальцы) не входила в пену больше чем на 1–2 мм."""
    n = len(WARN)
    for it in range(6):
        TW_PREV.clear(); c, _ = solve_grip(bk_arms(dict(_P0), BK_G))
        for sd in ('Left', 'Right'):
            for b, q in HANDS[sd]['poses']['fist17'].items(): c[b] = {'rotation': np.array(q)[None]}
        W = rig.world(c, 0); inf = []
        for k, sd, sg in (('L', 'Left', 1), ('R', 'Right', -1)):
            V = skin(W, region(sd+'Hand')); x = V[:, 0]*sg; V = V[(x > 0.174) & (x < 0.300)]; d = V[:, 1:]-BK_G; best = None
            for dy in np.arange(-0.016, 0.0161, 0.001):
                for dz in np.arange(-0.016, 0.0161, 0.001):
                    r_ = np.hypot(d[:, 0]+dy, d[:, 1]+dz); f_ = np.maximum(0, BK_GRIP_R-r_); s_ = f_.max()+0.35*np.hypot(BK_HO[k][1]+dy, BK_HO[k][2]+dz)+(9 if np.hypot(BK_HO[k][1]+dy, BK_HO[k][2]+dz) > 0.010 else 0)
                    if best is None or s_ < best[0]: best = (s_, dy, dz, f_.max())
            BK_HO[k] = BK_HO[k]+np.array([0, best[1], best[2]]); inf.append('%s %.1f mm (shift %.0f %.0f)' % (k, best[3]*1000, BK_HO[k][1]*1000, BK_HO[k][2]*1000))
        if it in (0, 5): print('  bike: hand in foam', ', '.join(inf))
    del WARN[n:]; TW_PREV.clear()
bk_hand_fit()
WARN.clear(); TW_PREV.clear()

# ---------------- тренажёр ----------------
_bui = add_tex(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bike_ui.jpg'), 'rb').read())
dst.materials.append(GMat(name='Bike console UI', emissiveFactor=[1.0, 1.0, 1.0], emissiveTexture=TextureInfo(index=_bui), pbrMetallicRoughness=PbrMetallicRoughness(baseColorFactor=[0.012, 0.013, 0.016, 1], metallicFactor=0.0, roughnessFactor=0.22))); M_BCON = len(dst.materials)-1
M_FOAM = mat('Grip foam', (0.030, 0.030, 0.033), 0.0, 0.88); M_CRANK = mat('Crank steel', (0.30, 0.305, 0.32), 0.6, 0.42)
BK_HX = 0.050                                                            # половина ширины корпуса
BK_FC = np.array([0, 0.385, 0.270]); BK_FR = 0.160                        # маховик: центр, радиус диска сбоку
def _on(c, z):                                                           # точка верха контура c при данном z
    t = c[c[:, 1] > 0.35]; t = t[np.argsort(t[:, 0])]; return float(np.interp(z, t[:, 0], t[:, 1]))
def _sd_sink():                                                             # насколько тело заходит в накладку (мм) — по всем фазам
    a = 0.0; g = []
    for v in _lv:
        d = v-[0, 0, BK_SZ]; q = d[(d[:, 2] > SD_Z[0]) & (d[:, 2] < SD_Z[-1]) & (np.abs(d[:, 0]) < 0.115)]; w = np.interp(q[:, 2], SD_Z, SD_W)/2; q = q[np.abs(q[:, 0]) < w*0.97]; u = np.clip(np.abs(q[:, 0])/np.interp(q[:, 2], SD_Z, SD_W)*2, 0, 1)
        h = np.interp(q[:, 2], SD_Z, SD_H); cy = BK_SY+np.interp(q[:, 2], SD_Z, SD_DY)-h/2; top = np.minimum(cy+h/2*(1-u**SD_P)**(1/SD_P), np.maximum(_env(q[:, [0, 2]])-0.0015, cy-h*0.30)); s_ = np.where(q[:, 1] > cy-h/2, top-q[:, 1], -1); a = max(a, s_.max()); g.append(-s_[s_ > -0.5].max())
    return a*1000, max(g)*1000
print('  bike: saddle top %.3f, body into pad max %.1f mm, gap max %.1f mm' % (BK_SY, *_sd_sink()))
def bike_frame():
    sh, dk, al, led, rub, acc, con, ch, pad, fm = (Geo() for _ in range(10))
    # корпус: каретка и маховик внутри
    H = _smooth_loop([(-0.215, 0.165), (-0.235, 0.300), (-0.200, 0.455), (-0.110, 0.580), (0.020, 0.640), (0.200, 0.655), (0.360, 0.610), (0.480, 0.500), (0.530, 0.340), (0.500, 0.190), (0.400, 0.105), (0.200, 0.080), (0.000, 0.085), (-0.140, 0.110)], 6)
    prism(sh, H, -BK_HX, BK_HX, 0.016, k=3)
    for sg in (-1, 1):
        x = sg*(BK_HX+0.0006)
        lathe_at(dk, [x, *BK_FC[1:]], [sg, 0, 0], [(0, BK_FR+0.016), (0.0012, BK_FR+0.016), (0.0012, BK_FR+0.004), (0, BK_FR+0.004)], 72)          # тёмное кольцо вокруг маховика
        rbox(led, [sg*(BK_HX+0.0004), 0.140, 0.180], (0.002, 0.005, 0.42), 0.001, n=2)                                                           # светящаяся линия внизу
        lathe_at(ch, [sg*(BK_HX-0.004), *BK_BB[1:]], [sg, 0, 0], [(0, 0.034), (0.006, 0.034), (0.008, 0.030), (0.008, 0.0)], 40)                # подшипник каретки
    # подставки на полу: задняя и передняя, резиновые ножки
    for z, w in ((-0.560, 0.270), (0.640, 0.250)):
        X = np.linspace(-w, w, 24); pipe(sh, np.stack([X, np.full(24, 0.048), np.full(24, z)], 1), 0.075, 0.046, side=(0, 0, 1), seg=20, p=3.0, cap=False)
        for sg in (-1, 1):
            lathe_at(rub, [sg*w, 0.048, z], [sg, 0, 0], [(0, 0.0), (0, 0.040), (0.010, 0.040), (0.030, 0.032), (0.036, 0.0)], 28)                  # заглушки
            lathe_at(rub, [sg*(w-0.045), 0.0, z], [0, 1, 0], [(0, 0.0), (0, 0.030), (0.004, 0.032), (0.026, 0.030)], 28)                          # ножки до пола
            rbox(acc, [sg*(w-0.11), 0.048+0.0232, z], (0.05, 0.0018, 0.016), 0.0008, n=2)
    pipe(sh, curve([(0, 0.060, -0.540), (0, 0.075, -0.420), (0, 0.120, -0.250), (0, 0.200, -0.170)], 20), 0.062, 0.052, side=(1, 0, 0), seg=16, p=3.0)  # опора назад
    pipe(sh, curve([(0, 0.060, 0.620), (0, 0.080, 0.540), (0, 0.130, 0.440)], 16), 0.062, 0.052, side=(1, 0, 0), seg=16, p=3.0)                         # опора вперёд
    # подседельная труба: внешняя от корпуса, внутренняя хромированная, фиксатор
    C = np.array([0, BK_SY-0.062, BK_SZ+0.030]); u = nz(C-np.array([0, 0.36, -0.030])); y0 = _on(H, -0.08)
    s0 = (y0-0.04-C[1])/u[1]; s1 = (0.78-C[1])/u[1]
    pipe(sh, np.array([C+u*s for s in np.linspace(s0, s1, 6)]), 0.060, 0.052, side=(1, 0, 0), seg=20, p=3.0)
    pipe(ch, np.array([C+u*s for s in np.linspace(s1+0.02, 0.0, 6)]), 0.036, 0.036, side=(1, 0, 0), seg=16)
    k0 = C+u*(s1+0.012); lathe_at(dk, k0, u, [(-0.014, 0.0), (-0.014, 0.034), (0.0, 0.036), (0.010, 0.032), (0.012, 0.0)], 32)                           # хомут
    kn = k0+np.array([0, 0, -0.035]); lathe_at(dk, kn, [0, 0, -1], [(-0.02, 0.010), (0.0, 0.010), (0.0, 0.022), (0.022, 0.022), (0.026, 0.017), (0.026, 0.0)], 28); lathe_at(acc, kn+[0, 0, -0.0262], [0, 0, -1], [(0, 0.014), (0.0015, 0.014), (0.0015, 0.0)], 28)   # ручка фиксатора
    for i in range(6):                                                    # риски высоты — тонкие кольца
        if s1+0.04+i*0.022 < -0.012: lathe_at(dk, C+u*(s1+0.04+i*0.022), u, [(-0.0012, 0.0178), (-0.0012, 0.0184), (0.0012, 0.0184), (0.0012, 0.0178)], 24)
    rbox(dk, C+[0, 0.012, 0.0], (0.050, 0.026, 0.11), 0.008, n=2)                                                                                     # крепление седла
    # седло: сечения вдоль, мягкий верх, оранжевый кант, крылья сзади
    Z = np.linspace(SD_Z[0], SD_Z[-1], 26); w = np.interp(Z, SD_Z, SD_W); h = np.interp(Z, SD_Z, SD_H); cy = BK_SY+np.interp(Z, SD_Z, SD_DY)-h/2
    A_ = np.linspace(0, 2*np.pi, 44, endpoint=False); Pn = np.array([np.stack([*(lambda q: (q[0], q[1]))(sd_section(z, A_)), np.full(44, BK_SZ+z)], 1) for z in Z]); ns = len(Z)
    I_ = np.array([[i*44+j, i*44+(j+1) % 44, (i+1)*44+(j+1) % 44, i*44+j, (i+1)*44+(j+1) % 44, (i+1)*44+j] for i in range(ns-1) for j in range(44)]).reshape(-1, 3); Pv = Pn.reshape(-1, 3)
    for i, dz in ((0, -0.004), (ns-1, 0.004)):                                    # закруглённые торцы
        c0 = Pn[i].mean(0)+[0, 0, dz]; k0 = len(Pv); Pv = np.vstack([Pv, c0+(Pn[i]-Pn[i].mean(0))*0.86*[1, 1, 0], [c0+[0, 0, dz*0.3]]])
        I_ = np.vstack([I_, [[i*44+j, k0+j, k0+(j+1) % 44] for j in range(44)], [[i*44+j, k0+(j+1) % 44, i*44+(j+1) % 44] for j in range(44)], [[k0+j, k0+44, k0+(j+1) % 44] for j in range(44)]])
    fn = np.cross(Pv[I_[:, 1]]-Pv[I_[:, 0]], Pv[I_[:, 2]]-Pv[I_[:, 0]]); fc = Pv[I_].mean(1); cz = np.clip(fc[:, 2]-BK_SZ, Z[0]+0.01, Z[-1]-0.01); ax = np.c_[np.zeros(len(fc)), np.interp(cz, Z, cy-h*0.05), cz+BK_SZ]; fl = (fn*(fc-ax)).sum(1) < 0
    I_[fl] = I_[fl][:, [0, 2, 1]]; fn[fl] *= -1; vn = np.zeros_like(Pv)
    for q in range(3): np.add.at(vn, I_[:, q], fn)
    pad._add(Pv, vn/np.linalg.norm(vn, axis=1, keepdims=True), I_.ravel())
    for sg in (-1, 1): pipe(acc, np.stack([sg*(w/2+0.0006), cy-h*0.12, BK_SZ+Z], 1)[1:-1], 0.003, 0.004, side=(1, 0, 0), seg=8)
    wings(acc, [0, cy[0]+0.002, BK_SZ+Z[0]-0.0008], 0.075, (-1, 0, 0), (0, 1, 0))
    # стойка пульта: от корпуса вверх к рулю
    T = np.array([0, BK_G[0]+0.020, BK_G[1]+0.150]); B0 = np.array([0, _on(H, 0.36)-0.04, 0.36])
    V = curve([B0, B0+[0, 0.20, 0.01], T-[0, 0.18, 0.025], T], 24); k_ = np.linspace(0, 1, 24)
    pipe(sh, V, 0.070-0.012*k_, 0.090-0.030*k_, side=(1, 0, 0), seg=20, p=3.0)
    for sg in (-1, 1): pipe(led, V[3:18]+np.outer(sg*(0.0352-0.006*k_[3:18]), [1, 0, 0]), 0.002, 0.006, side=(1, 0, 0), seg=8)                         # светящиеся линии по бокам стойки
    lathe_at(dk, V[6]+[0, 0, 0.040], [0, 0.2, 1], [(-0.02, 0.0), (-0.02, 0.026), (0.0, 0.028), (0.026, 0.026), (0.030, 0.020), (0.030, 0.0)], 32)   # ручка нагрузки
    lathe_at(acc, V[6]+[0, 0, 0.040]+nz([0, 0.2, 1])*0.0302, [0, 0.2, 1], [(0, 0.012), (0.0012, 0.012), (0.0012, 0.0)], 24)
    # руль: от стойки в стороны и назад, ручки поперёк, пена, датчики пульса
    Gy, Gz = BK_G
    for sg in (-1, 1):
        R = curve([(0, Gy+0.006, Gz+0.150), (sg*0.070, Gy+0.004, Gz+0.140), (sg*0.118, Gy+0.002, Gz+0.095), (sg*0.140, Gy, Gz+0.040), (sg*0.158, Gy, Gz+0.006), (sg*0.190, Gy, Gz), (sg*0.300, Gy, Gz), (sg*0.318, Gy, Gz)], 50)
        pipe(sh, R, 0.026, 0.026, side=(0, 1, 0), seg=16, cap=False)
        X = np.linspace(0.176, 0.296, 12); pipe(fm, np.stack([sg*X, np.full(12, Gy), np.full(12, Gz)], 1), 2*BK_GRIP_R, 2*BK_GRIP_R, side=(0, 1, 0), seg=20)
        for x0 in (0.170, 0.302): lathe_at(acc, [sg*x0, Gy, Gz], [sg, 0, 0], [(-0.003, 0.0), (-0.003, BK_GRIP_R+0.0012), (0.003, BK_GRIP_R+0.0012), (0.003, 0.0)], 28)
        lathe_at(dk, [sg*0.318, Gy, Gz], [sg, 0, 0], [(0, 0.0), (0, 0.016), (0.008, 0.016), (0.014, 0.010), (0.016, 0.0)], 28)                       # заглушка
        Q_ = R[(np.abs(R[:, 0]) > 0.082) & (np.abs(R[:, 0]) < 0.146)]; pipe(al, Q_, 0.0295, 0.0295, side=(0, 1, 0), seg=16)                             # датчики пульса
    # пульт: экран к человеку, панель кнопок, оранжевая рамка, крылья сзади
    r = np.array([-1.0, 0, 0]); tilt = 36; u = np.array([0, np.sin(np.radians(tilt)), np.cos(np.radians(tilt))]); n = np.cross(r, u)       # экран наклонён к человеку и виден сбоку; n — от экрана к человеку
    cs = T+np.array([0, 0.128, 0.078]); R = np.stack([r, u, n], 1); at = lambda x, y, z: cs+r*x+u*y+n*z
    rbox(sh, at(0, -0.030, -0.030), (0.300, 0.300, 0.050), 0.020, R, n=4); rbox(acc, at(0, -0.030, -0.0045), (0.304, 0.304, 0.004), 0.010, R, n=2)
    rbox(dk, at(0, -0.030, -0.003), (0.292, 0.292, 0.004), 0.015, R, n=2)
    SW = 0.264; ui_quad(con, at(0, 0.038, 0.0004), r, u, SW, SW*600/1024, 0, 600/1024); ui_quad(con, at(0, -0.110, 0.0004), r, u, SW, SW*300/1024, 640/1024, 940/1024)
    wings(acc, at(0, -0.02, -0.0556), 0.130, -r, u)
    rbox(sh, T+[0, -0.012, 0.012], (0.078, 0.076, 0.074), 0.02, n=2); pipe(sh, np.array([T+[0, 0.0, 0.010], T+[0, 0.045, 0.030], T+[0, 0.085, 0.066]]), 0.070, 0.050, side=(1, 0, 0), seg=20, p=3.0)                                                                                # узел руля под пультом
    node = add_node('BikeFrame', add_mesh([(M_SHELL, sh), (M_DARK, dk), (M_HUB, al), (M_LED, led), (M_RUBBER, rub), (M_ACCENT, acc), (M_BCON, con), (mid['Chrome'], ch), (M_PAD, pad), (M_FOAM, fm)]))
    return node
def bike_fly():
    al, dk, acc = Geo(), Geo(), Geo()
    for sg in (-1, 1):
        x = sg*(BK_HX+0.0016)
        lathe_at(al, [x, 0, 0], [sg, 0, 0], [(0, BK_FR), (0.0016, BK_FR), (0.0024, BK_FR-0.002), (0.0024, 0.0)], 72)
        lathe_at(dk, [x+sg*0.0025, 0, 0], [sg, 0, 0], [(0, 0.104), (0.0008, 0.104), (0.0008, 0.0)], 60)
        lathe_at(acc, [x+sg*0.0025, 0, 0], [sg, 0, 0], [(0, BK_FR-0.010), (0.0010, BK_FR-0.010), (0.0010, BK_FR-0.020), (0, BK_FR-0.020)], 72)
        for q in np.radians(np.arange(0, 360, 60)): rbox(dk, [x+sg*0.0028, 0.128*np.cos(q), 0.128*np.sin(q)], (0.0012, 0.018, 0.018), 0.008, n=2)      # отверстия
        wings(acc, [x+sg*0.0036, 0.004, 0], 0.120, (0, 0, -sg), (0, 1, 0))
        lathe_at(dk, [x+sg*0.0025, 0, 0], [sg, 0, 0], [(0, 0.020), (0.004, 0.018), (0.006, 0.0)], 28)
    return add_node('BikeFlywheel', add_mesh([(M_HUB, al), (M_DARK, dk), (M_ACCENT, acc)]), BK_FC)
def bike_crank():
    al, ch, acc, dk = Geo(), Geo(), Geo(), Geo()
    arm = _smooth_loop([(-0.024, 0.0), (-0.017, -0.017), (0.0, -0.024), (0.017, -0.017), (0.024, 0.0), (0.016, BK_LC*0.55), (0.0155, BK_LC), (0.0, BK_LC+0.0155), (-0.0155, BK_LC), (-0.016, BK_LC*0.55)], 6)
    for sg in (-1, 1):
        a, b = sorted((sg*BK_CX0, sg*BK_CX1)); prism(al, arm*np.array([1, sg]), a, b, 0.004, k=2)                                                      # левый шатун вверх, правый вниз
        lathe_at(ch, [sg*BK_CX1, sg*BK_LC, 0], [sg, 0, 0], [(0, 0.0085), (0.012, 0.0085), (0.012, 0.0)], 24)                                            # ось педали
        lathe_at(ch, [sg*BK_CX1, 0, 0], [sg, 0, 0], [(0, 0.020), (0.004, 0.019), (0.006, 0.012), (0.006, 0.0)], 32)
        lathe_at(acc, [sg*(BK_CX1+0.0002), 0, 0], [sg, 0, 0], [(0, 0.0225), (0.0008, 0.0225), (0.0008, 0.0205), (0, 0.0205)], 32)
    for sg in (-1, 1): rbox(dk, [sg*(BK_CX1+0.0002), sg*BK_LC*0.5, 0], (0.0016, 0.088, 0.012), 0.0007, n=2)                                                # паз на шатуне
    lathe_at(ch, [-BK_CX0, 0, 0], [1, 0, 0], [(0, 0.012), (2*BK_CX0, 0.012)], 24)
    return add_node('BikeCrank', add_mesh([(M_CRANK, al), (mid['Chrome'], ch), (M_ACCENT, acc), (M_DARK, dk)]), BK_BB)
def bike_pedal(sd, sg):
    """Педаль с ремешком; начало координат — ось педали (против подушечки стопы)."""
    body, rub, acc, st, ch = Geo(), Geo(), Geo(), Geo(), Geo(); pc = sg*BK_PC; pw = BK_PW
    rbox(body, [pc, 0.0, 0.0], (pw, 0.024, 0.112), 0.006, n=2); rbox(rub, [pc, PED_TOP-0.0015, 0.0], (pw-0.010, 0.003, 0.100), 0.0012, n=2)
    for z in np.arange(-0.040, 0.041, 0.016): rbox(body, [pc, PED_TOP+0.0002, z], (pw-0.018, 0.0016, 0.004), 0.0007, n=2)
    for z in (-0.0565, 0.0565): rbox(acc, [pc, 0.0, z], (pw*0.62, 0.008, 0.002), 0.001, n=2)
    lathe_at(ch, [pc-sg*pw/2, 0, 0], [-sg, 0, 0], [(0, 0.0085), (0.012, 0.0085), (0.012, 0.0)], 24)
    # ремешок по стопе: верх стопы в полосе z0..z1 → выпуклая дуга с зазором 3 мм
    F = BK_FOOT[sd]+np.array([0, BK_DB, 0]); z0, z1 = 0.006, 0.044; band = F[(F[:, 2] > z0-0.01) & (F[:, 2] < z1+0.01)]
    xs = np.linspace(pc-pw/2+0.004, pc+pw/2-0.004, 41); top = []
    for x in xs:
        m = np.abs(band[:, 0]-x) < 0.005; top.append(band[m, 1].max() if m.any() else PED_TOP)
    pts = sorted([(pc-pw/2+0.003, PED_TOP-0.004)]+[(x, y+0.004) for x, y in zip(xs, top)]+[(pc+pw/2-0.003, PED_TOP-0.004)]); up = []
    for p in pts:                                                        # верхняя выпуклая оболочка — дуга без вмятин
        while len(up) > 1 and (up[-1][0]-up[-2][0])*(p[1]-up[-2][1])-(up[-1][1]-up[-2][1])*(p[0]-up[-2][0]) >= 0: up.pop()
        up.append(p)
    up = np.array(up); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(up, axis=0), axis=1))]; sl = np.linspace(0, L[-1], 28)
    arc = np.stack([np.interp(sl, L, up[:, 0]), np.interp(sl, L, up[:, 1])], 1); zc = (z0+z1)/2
    A = np.stack([arc[:, 0], arc[:, 1], np.full(len(arc), zc)], 1); pipe(st, A, z1-z0, 0.0035, side=(0, 0, 1), seg=16, p=6.0)
    d = np.gradient(arc, axis=0); nn = np.stack([-d[:, 1], d[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); nn *= np.sign(nn[len(nn)//2, 1])
    for dz in (-(z1-z0)/2+0.0032, (z1-z0)/2-0.0032): pipe(acc, np.stack([arc[:, 0]+nn[:, 0]*0.0016, arc[:, 1]+nn[:, 1]*0.0016, np.full(len(arc), zc+dz)], 1)[3:-3], 0.0018, 0.0012, side=(0, 0, 1), seg=6)   # оранжевая строчка
    print('  bike: strap %s arc %.3f..%.3f high' % (sd, arc[:, 1].min(), arc[:, 1].max()))
    return add_node('BikePedal'+sd[0], add_mesh([(M_DARK, body), (M_RUBBER, rub), (M_ACCENT, acc), (M_PAD, st), (mid['Chrome'], ch)]))
if not os.environ.get('PONLY') or 'stationary_bike' in os.environ['PONLY']:
    BIKE = bike_frame(); BFLY = bike_fly(); BCRANK = bike_crank(); BPED = {k: bike_pedal(sd, sg) for k, sd, sg in (('L', 'Left', 1), ('R', 'Right', -1))}
BK_TH0 = np.radians(20.0)
def bk_theta(t):                                                          # шатун чуть быстрее на нажиме и чуть медленнее в верхней и нижней точке
    a = BK_TH0+2*np.pi*BK_REV*np.asarray(t, float)/BK_T; return a-0.032*np.sin(2*a)
def bike_props(clip, N):
    t = np.arange(N)/FPS; th = bk_theta(t); qx = lambda a: [np.sin(a/2), 0, 0, np.cos(a/2)]
    out = [(BIKE, 'show', None), (BFLY, 'show', None), (BCRANK, 'show', None), (BCRANK, 'rotation', fix_sign([qx(a) for a in th])), (BFLY, 'rotation', fix_sign([qx(BK_FLY*(a-th[0])) for a in th]))]
    for k, sg, d in (('L', 1, 0.0), ('R', -1, np.pi)):
        a = th+d; out += [(BPED[k], 'show', None), (BPED[k], 'translation', [bk_spindle(x, sg) for x in a]), (BPED[k], 'rotation', fix_sign([qx(np.radians(bk_pitch(x))) for x in a]))]
    return out
def bike_fn(P):
    t = P['t']; th = float(bk_theta(t)); Q = bk_live(bk_feet(bk_body(BK_HIPS), th), th, t); Q = bk_arms(Q, BK_G); Q['t'] = t; P.clear(); P.update(Q); return P
def bike_clear(clip, N):                                                  # после рук и ног — кости седалища
    q = {sd: [] for sd in ('Left', 'Right')}
    for f in range(N):
        c = bk_seat({}, rig.world(clip, f))
        for sd in q: q[sd].append(c[sd+'SeatUpLeg']['rotation'][0])
    for sd in q: clip[sd+'SeatUpLeg'] = {'rotation': fix_sign(q[sd])}
_fps0 = FPS
FPS = BK_FPS
animate('stationary_bike', [(0, dict(s=0)), (BK_T, dict(s=1))], props_fn=bike_props, hand='fist17', grip=True, fn=bike_fn, live=False, clear=bike_clear)
FPS = _fps0
__import__('json').dump(dict(G=BK_G.tolist(), GX=BK_GX, R=BK_GRIP_R, top=PED_TOP, XB=BK_XB, PC=BK_PC, PW=BK_PW, SY=BK_SY, SZ=BK_SZ, hips=BK_HIPS.tolist()), open(DST.replace('.glb', '.bike.json'), 'w'))      # для проверки bike_chk.py

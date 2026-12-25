# Толчок штанги (взятие на грудь + толчок в ножницы): процедурный, из фаз. Запускается в конце proc_ex.py.
CJ_G = _oX+0.085                                                          # хват чуть шире плеч
CJ_ST = 0.150; CJ_SQ = 0.195; CJ_BZ = 0.17                                # стойка на тяге, стойка в подседе, подушечки стоп
CJ_L = min(REACH*0.986, ARM_LEN*0.996+(RP['LeftHandGrip']-RP['LeftHand'])@nz(RP['LeftHandMiddle1']-RP['LeftHand']))-0.004      # прямая рука от плеча до грифа
CJ_Z = DL_BAR_Z                                                           # гриф над серединой стопы (как в становой тяге)
_X = np.array([1.0, 0, 0])
# стопы: (время, левая, правая, разворот носков); стопа = (x, z подушечки, наклон пятки, высота)
_st = lambda x, z=0.0, h=0.0, l=0.0: (x, CJ_BZ+z, h, l)
CJ_FT = [(0.0, _st(CJ_ST), _st(-CJ_ST), 14), (1.22, _st(CJ_ST), _st(-CJ_ST), 14), (1.44, _st(CJ_ST, h=30), _st(-CJ_ST, h=30), 14),
         (1.60, _st((CJ_ST+CJ_SQ)/2, h=14, l=0.030), _st(-(CJ_ST+CJ_SQ)/2, h=14, l=0.030), 17), (1.74, _st(CJ_SQ), _st(-CJ_SQ), 20), (3.98, _st(CJ_SQ), _st(-CJ_SQ), 20),      # подпрыгнул — поставил стопы шире
         (4.17, _st(CJ_SQ, h=26), _st(-CJ_SQ, h=26), 20), (4.29, _st(0.155, 0.17, 6, 0.045), _st(-0.160, -0.27, 40, 0.040), 11), (4.41, _st(0.120, 0.31), _st(-0.125, -0.47, 46), 5),      # ножницы
         (4.98, _st(0.120, 0.31), _st(-0.125, -0.47, 46), 5), (5.18, _st(0.135, 0.16, 3, 0.045), _st(-0.125, -0.47, 50), 8), (5.38, _st(CJ_ST), _st(-0.125, -0.46, 60, 0.004), 10),      # сначала назад передняя нога
         (5.46, _st(CJ_ST), _st(-0.126, -0.42, 60, 0.018), 11), (5.70, _st(CJ_ST), _st(-0.140, -0.20, 26, 0.050), 13), (5.92, _st(CJ_ST), _st(-CJ_ST), 14), (9.0, _st(CJ_ST), _st(-CJ_ST), 14)]
_ftT = [q[0] for q in CJ_FT]; _ftC = _PC(_ftT, [list(q[1])+list(q[2])+[q[3]] for q in CJ_FT])
def cj_feet(t): v = _ftC(t); return dict(fL=tuple(v[:4]), fR=tuple(v[4:8]), toe=float(v[8]))
def cj_P(lean, feet, hips=(0, 0.9, 0), sp=0.0, clav=0.0, head=None, kneeout=6, retract=0.0):
    """Поза корпуса и ног: lean — наклон туловища, sp — прогиб/сгиб грудного отдела, head — куда смотрит голова (0 — прямо)."""
    return dict(hips=tuple(hips), pelvis=(lean*0.94, 0, 0), spine=(lean*0.06+sp, SH_YAW, 0), clav=(clav, clav), headabs=(lean*0.3 if head is None else head, 0, 0), footL=feet['fL'], footR=feet['fR'], toe=feet['toe'], kneeout=kneeout, retract=retract)
def cj_place(P, sz, knee=None, sy=None, side='Left'):
    """Таз так, чтобы плечи были на глубине sz; высота — по углу колена или по высоте плеч."""
    rel = mid_shoulder_rel(P); P['hips'] = (0, P['hips'][1], sz-rel[2])
    if knee is not None: P['hips'] = hips_for_knee(P, side, knee)
    else: P['hips'] = (0, sy-rel[1], sz-rel[2])
    return P
def cj_hang(dz):                                                         # высота плеч над грифом при прямых руках; dz — плечи впереди грифа
    return np.sqrt(CJ_L**2-(CJ_G-_oX)**2-dz**2)
def cj_need(P, y, front=True):                                            # глубина, на которой гриф касается ног и живота
    V = skin(body_W(P), R_LEGS | (R_TRUNK if y > 0.55 else R_LEGS)); return touch(V, [0, y, 0], (0, 0, 1), CJ_G+0.02)
CJ_RACK = None; CJ_RC = -2.0; CJ_PRO = -20.0                                              # со штангой на груди плечи поданы вперёд — локти выше
def cj_rack_loc():
    """Гриф лежит на передних дельтах и ключицах: место в системе грудной клетки."""
    P = cj_place(cj_P(2, cj_feet(3.0), sp=-4, clav=CJ_RC, retract=CJ_PRO), CJ_Z-0.05, 174); W = body_W(P); S = (W('LeftArm')[:3, 3]+W('RightArm')[:3, 3])/2; p = S+np.array([0, 0.074, 0])
    z = touch(skin(W, R_TRUNK | R_ARMS), [0, p[1], 0], (0, 0, 1), 0.17); print('  c&j rack: %.0f mm in front of shoulder joints' % ((z-S[2])*1000)); return (np.linalg.inv(W('Spine2'))@np.r_[0, p[1], z+0.008, 1])
CJ_RACK = cj_rack_loc()
def cj_rack_bar(P): return (body_W(P)('Spine2')@CJ_RACK)[:3]
def cj_racked(t, lean, knee, zbar=CJ_Z, sp=-4, clav=CJ_RC, head=-2, **kw):
    """Штанга на груди: гриф над серединой стопы."""
    P = cj_P(lean, cj_feet(t), sp=sp, clav=clav, head=head, retract=CJ_PRO, **kw); sz = zbar-0.09
    for _ in range(4): P = cj_place(P, sz, knee); sz += zbar-cj_rack_bar(P)[2]
    return P
def cj_start():
    """Старт: гриф на полу у голени, плечи чуть впереди грифа, спина прямая; наклон — наименьший, при котором голени не мешают грифу."""
    for lean in np.arange(44, 72, 0.5):
        P = cj_place(cj_P(lean, cj_feet(0), sp=-2), CJ_Z+0.045, sy=PLATE_R+cj_hang(0.045)); n = cj_need(P, PLATE_R)
        if n < CJ_Z-0.002: break
    W = body_W(P); a, b, c = (W('Left'+q)[:3, 3] for q in ('UpLeg', 'Leg', 'Foot')); print('  c&j start: lean %.1f, knee %.0f, hips %.2f knees %.2f, shin gap %.0f mm' % (lean, np.degrees(np.arccos(nz(a-b)@nz(c-b))), a[1], b[1], (CJ_Z-n)*1000)); return P, lean
_P0, CJ_L0 = cj_start()
def cj_pull(lean, y, dz, **kw):                                           # гриф на высоте y, руки прямые, гриф у ног
    P = cj_P(lean, cj_feet(0), **kw); z = CJ_Z
    for _ in range(5): P = cj_place(P, z+dz, sy=y+cj_hang(dz)); z = 0.5*z+0.5*(cj_need(P, y)+0.006)
    return P
CJ_OZ = CJ_Z-0.030                                                       # вверху плечи под грифом, гриф над опорой
def cj_over(t, lean, knee, clav=13, head=4, sp=-3, **kw): return cj_place(cj_P(lean, cj_feet(t), sp=sp, clav=clav, head=head, **kw), CJ_OZ, knee)
CJ_T = 9.0; _s1, _s2 = cj_pull(CJ_L0-1, 0.47, 0.050, sp=-2), cj_pull(27, 0.68, 0.015, sp=-3, head=2)
CJ = [(0.00, _P0), (0.25, _P0), (0.92, _s1),                                # от пола до колен: спина под тем же углом
      (1.22, _s2),                                                        # подрыв: гриф у середины бедра
      (1.44, cj_place(cj_P(-5, cj_feet(1.44), sp=-3, clav=12, head=-4), CJ_Z-0.105, 171)),      # полное выпрямление на носках, плечи вверх
      (1.62, cj_place(cj_P(8, cj_feet(1.62), sp=-2, clav=9, head=-3), CJ_Z-0.095, 126)),        # уход под штангу
      (1.80, cj_racked(1.80, 14, 92, kneeout=10)), (2.06, cj_racked(2.06, 18, 49, kneeout=12)), (2.15, cj_racked(2.15, 18, 49, kneeout=12)),      # глубокий сед, локти высоко
      (2.60, cj_racked(2.6, 19, 97, kneeout=11)), (3.15, cj_racked(3.15, 2, 174)), (3.60, cj_racked(3.6, 2, 174)),
      (3.97, cj_racked(3.97, 1, 138, head=-3, kneeout=10)),                # подсед: корпус вертикален
      (4.17, cj_racked(4.17, -1, 171, head=-16, clav=3)),                    # выталкивание ногами
      (4.41, cj_over(4.41, 1, 107, kneeout=0)), (4.53, cj_over(4.53, 1, 103, kneeout=0)), (4.95, cj_over(4.95, 1, 106, kneeout=0)),      # приём в ножницы на прямые руки
      (5.38, cj_over(5.38, 1, 138, kneeout=2)), (5.92, cj_over(5.92, 0, 174)), (6.45, cj_over(6.45, 0, 174)),
      (7.05, cj_racked(7.05, 2, 152, head=-15, kneeout=8)), (7.30, cj_racked(7.30, 2, 171)),        # опускание на грудь, колени смягчают
      (7.75, cj_place(cj_P(9, cj_feet(7.75), sp=-2, clav=2), CJ_Z-0.055, 163)), (8.25, _s1), (CJ_T, _P0)]
CJ_H = [(0.0, 1.44), (7.75, CJ_T)]; CJ_R = [(1.80, 4.17), (7.05, 7.30)]; CJ_O = [(4.41, 6.45)]
def cj_tables():
    N = int(round(CJ_T*FPS))+1; tt = np.arange(N)/FPS; T = np.array([q[0] for q in CJ]); pk = lambda f: _PC(T, np.array([f(q[1]) for q in CJ]))(tt)
    ang = lambda P: P['pelvis'][0]; B = np.c_[pk(lambda P: list(P['hips'])), pk(lambda P: [P['pelvis'][0], P['spine'][0], P['clav'][0], P['headabs'][0], P['kneeout'], P['retract']])]
    B[:-1] = _gf(B[:-1], 1.1, axis=0, mode='wrap'); B[-1] = B[0]; WARN.clear(); bar = np.full((N, 3), np.nan)
    def pose(i): F = cj_feet(tt[i]); h = B[i]; return dict(hips=tuple(h[:3]), pelvis=(h[3], 0, 0), spine=(h[4], SH_YAW, 0), clav=(h[5], h[5]), headabs=(h[6], 0, 0), footL=F['fL'], footR=F['fR'], toe=F['toe'], kneeout=h[7], retract=h[8])
    inn = lambda t, L: any(a-1e-6 <= t <= b+1e-6 for a, b in L); need = np.full(N, np.nan)
    for i, t in enumerate(tt):
        P = pose(i); W = body_W(P); S = (W('LeftArm')[:3, 3]+W('RightArm')[:3, 3])/2; dx = CJ_G-(W('LeftArm')[0, 3]-W('RightArm')[0, 3])/2
        if inn(t, CJ_R): bar[i] = (W('Spine2')@CJ_RACK)[:3]
        elif inn(t, CJ_O): bar[i] = [0, S[1]+np.sqrt(CJ_L**2-dx**2-0.004**2), S[2]+0.004]
        elif inn(t, CJ_H):
            z = S[2]; V = skin(W, R_LEGS | R_TRUNK)
            for _ in range(4): y = S[1]-np.sqrt(CJ_L**2-dx**2-(S[2]-z)**2); z = touch(V[(V[:, 1] < 1.0)], [0, y, 0], (0, 0, 1), CJ_G+0.02)+0.005
            bar[i] = [0, y, z]
    ok = ~np.isnan(bar[:, 0]); h = [i for i in range(N) if inn(tt[i], CJ_H)]
    for L in (CJ_H,):                                                     # у ног гриф идёт плавно
        for a, b in L: i = np.where((tt >= a-1e-6) & (tt <= b+1e-6))[0]; z = bar[i, 2]; bar[i, 2] = np.maximum(_gf(z, 2.0, mode='nearest'), z-0.003)
    e = np.where(ok[:-1] & ~ok[1:])[0]
    for a in e:                                                           # переходы: гриф летит по плавной дуге, но не ближе 1,5 см к корпусу и лицу
        b = a+1+np.argmax(ok[a+1:]); n = b-a; u = np.arange(n+1)/n; va, vb = (bar[a]-bar[a-1])*n, (bar[b+1]-bar[b])*n
        q = np.outer(2*u**3-3*u**2+1, bar[a])+np.outer(u**3-2*u**2+u, va)+np.outer(3*u**2-2*u**3, bar[b])+np.outer(u**3-u**2, vb); nd = np.full(n+1, -1.0)
        for j in range(1, n): V = skin(body_W(pose(a+j)), R_TRUNK | region('Head')); nd[j] = touch(V, [0, q[j, 1], 0], (0, 0, 1), 0.13)+0.018 if q[j, 1] < V[:, 1].max()+0.02 else -1
        lack = np.maximum(0, nd-q[:, 2]); up = np.convolve(np.pad(np.max([np.roll(np.pad(lack, 4), k)[4:-4] for k in range(-3, 4)], 0), 3), np.array([1, 3, 6, 7, 6, 3, 1])/27, 'valid'); up[[0, -1]] = 0; q[:, 2] += up; bar[a+1:b] = q[1:-1]
        print('  c&j transition %.2f-%.2f s: bar y %s z %s, pushed %.0f mm' % (tt[a], tt[b], q[::max(1, n//4), 1].round(2), q[::max(1, n//4), 2].round(2), lack.max()*1000))
    bar[0] = bar[-1] = (bar[0]+bar[-1])/2; bar[:, 1] = np.maximum(bar[:, 1], PLATE_R); WARN.clear(); return tt, pose, bar
CJ_tt, cj_pose, CJ_BAR = cj_tables()
_tr = lambda q: _PC([a for a, *_ in q], [list(np.atleast_1d(v)) for _, v in q])
CJ_POLE = _tr([(0, (0.35, 0, -1)), (1.44, (0.6, 0.1, -0.8)), (1.54, (1.0, 0.2, -0.3)), (1.64, (1.0, -0.3, -0.2)), (1.75, (0.95, -0.75, 0.0)), (1.93, (0.30, -0.80, 0.75)), (4.17, (0.30, -0.80, 0.75)), (4.29, (0.8, -0.5, 0.5)), (4.41, (1.0, -0.2, 0.1)), (6.45, (1.0, -0.2, 0.1)),
               (6.75, (0.8, -0.5, 0.5)), (7.05, (0.30, -0.80, 0.75)), (7.20, (0.30, -0.80, 0.75)), (7.37, (0.95, -0.75, 0.0)), (7.47, (1.0, -0.3, -0.2)), (7.57, (1.0, 0.2, -0.3)), (7.75, (0.35, 0, -1)), (CJ_T, (0.35, 0, -1))])
# кисть держит гриф и поворачивается вокруг него вместе с предплечьем: угол «запястье → кулак» (0 — вниз, 90 — вперёд, 180 — вверх, больше — назад к плечу)
def cj_hand(sd, psi):
    """Мировой поворот кисти: пальцы в направлении psi, гриф точно поперёк ладони."""
    h = np.array([0, -np.cos(np.radians(psi)), np.sin(np.radians(psi))]); T = hax(RW[sd+'Hand'], sd); H = nz(RP[sd+'HandMiddle1']-RP[sd+'Hand']); H = nz(H-H@T*T); s = np.sign(np.cross(T, H)@PALM_REST[sd])
    n = np.array([0, -h[2], h[1]])*s; T1 = np.cross(h, n); return np.stack([T1, h, n], 1)@np.stack([T, H, np.cross(T, H)], 1).T
CJ_PSI_O = 187.0
def cj_arms(P, b, psi, pole):
    for k, sd, sg in (('L', 'Left', 1), ('R', 'Right', -1)): D_ = cj_hand(sd, psi); P['Dh'+k] = D_; P['hand'+k] = b+_X*sg*CJ_G-D_@(RP[sd+'HandGrip']-RP[sd+'Hand']); P['elbow'+k] = nz(np.asarray(pole)*[sg, 1, 1])
    return P
def cj_rack_psi(lim=103.0):
    """На груди кисть отведена назад так, чтобы локти были как можно выше, но запястье не гнулось сильнее lim°."""
    i = int(3.4*FPS); best = 235.0
    for psi in np.arange(235, 292, 3.0):
        c, _ = solve(cj_arms(cj_pose(i), CJ_BAR[i], psi, CJ_POLE(3.4))); W = rig.world(c, 0); S, E, H = (W('Left'+q)[:3, 3] for q in ('Arm', 'ForeArm', 'Hand')); h = np.array([0, -np.cos(np.radians(psi)), np.sin(np.radians(psi))]); a = np.degrees(np.arccos(nz(H-E)@h))
        if a > lim: break
        best = psi; el = np.degrees(np.arcsin(nz(E-S)[1]))
    WARN.clear(); print('  c&j rack: hand angle %.0f, upper arm %.0f° to horizon' % (best, el)); return best
CJ_PSI_R = cj_rack_psi()
def cj_psi():
    out = np.full(len(CJ_tt), np.nan)
    for i, t in enumerate(CJ_tt):
        if any(a-1e-6 <= t <= b+1e-6 for a, b in CJ_H): W = body_W(cj_pose(i)); v = CJ_BAR[i]-(W('LeftArm')[:3, 3]+W('RightArm')[:3, 3])/2; out[i] = np.degrees(np.arctan2(v[2], -v[1]))
        elif any(a-1e-6 <= t <= b+1e-6 for a, b in ((1.93, 4.17), (7.05, 7.20))): out[i] = CJ_PSI_R      # локти доворачиваются чуть позже, чем гриф лёг на грудь
        elif any(a-1e-6 <= t <= b+1e-6 for a, b in CJ_O): out[i] = CJ_PSI_O
    for t, v in ((1.54, 26.0), (1.64, 92.0), (1.75, 172.0), (4.28, 205.0), (6.75, 203.0), (7.37, 178.0), (7.47, 96.0), (7.57, 28.0)): out[int(round(t*FPS))] = v
    k = ~np.isnan(out); q = _PC(CJ_tt[k], out[k])(CJ_tt); q[:-1] = _gf(q[:-1], 0.8, mode='wrap'); q[-1] = q[0]; WARN.clear(); return q
CJ_PSI = cj_psi()
CJ_OPEN = _tr([(0, 0), (1.66, 0), (1.90, 0.30), (4.10, 0.30), (4.29, 0), (6.6, 0), (7.05, 0.30), (7.30, 0.30), (7.5, 0), (CJ_T, 0)])                   # на груди пальцы чуть раскрыты
def cj_fn(P):
    t = P['t']; i = int(round(t*FPS))
    P.update(cj_pose(i)); b = CJ_BAR[i]; p = CJ_POLE(t)
    cj_arms(P, b, CJ_PSI[i], p)
    return P
def cj_bar_track(clip, N):
    G = grips(clip, N); e = [np.linalg.norm(((g['gl']+g['gr'])/2-b)[1:])*1000 for g, b in zip(G, CJ_BAR)]; print('  c&j: bar off fists max %.1f mm @%d' % (max(e), int(np.argmax(e))))
    for sd in ('Left', 'Right'):                                          # пальцы: кулак ↔ чуть раскрытая кисть
        A, Z = (HANDS[sd]['poses'][q] for q in ('fist14', 'flat')); w = np.array([float(CJ_OPEN(t)[0]) for t in CJ_tt])[:, None]
        for bn in A: a, z = np.array(A[bn], float), np.array(Z[bn], float); z = z if a@z >= 0 else -z; v = a*(1-w)+z*w; clip[bn] = {'rotation': v/np.linalg.norm(v, axis=1, keepdims=True)}
    return [(BAR, 'show', None), (BAR, 'translation', CJ_BAR), (BAR, 'rotation', [look(-_X)]*N)]
animate('clean_and_jerk', [(0, dict(s=0)), (CJ_T, dict(s=1))], props_fn=cj_bar_track, hand='fist14', fn=cj_fn, live=False)

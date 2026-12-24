# Ровный край одежды: треугольники вокруг подола шорт и под краем рукавов получают новую развёртку —
# прямую полоску «угол вокруг ноги/руки × расстояние от края» в свободном месте текстуры (раньше развёртка на краю
# была так искажена, что при обычном размере край выглядел бахромой).
# Сетка сначала разрезается точно по границам полоски, поэтому полоски узкие и помещаются в свободное место текстуры.
# python3 hem_strip.py m|f <ath_hands.glb> <папка текстур> <выход.glb> <выход: папка текстур>
import sys, os, shutil, cv2
from check import *
from scipy import ndimage
who, CH, TX, OC, OT = sys.argv[1:6]
m = M(CH); g = m.g; pr = g.meshes[0].primitives[0]; F = m.rd(pr.indices).astype(int).reshape(-1, 3); UV = m.rd(pr.attributes.TEXCOORD_0).astype(float); W = m.rig.world({}, 0)
X = m.skin(W, np.ones(len(m.V), bool)).astype(float); X *= 100; H = np.ptp(X[:, 1]); print(who, 'height %.3f' % H); J = {n: W(n)[:3, 3]*100 for n in m.names}
col = cv2.imread(TX+'/texture_pbr_20250901.png').astype(np.float32); nrm = cv2.imread(TX+'/texture_pbr_20250901_normal.png'); S = col.shape[0]; SN = nrm.shape[0]
used = np.zeros((S, S), np.uint8)
for t in np.round(UV[F]*S*16-8).astype(np.int32): cv2.fillConvexPoly(used, t, 255, cv2.LINE_8, 4)
used = cv2.dilate(used, np.ones((9, 9), np.uint8)) > 0
def place(w, h):
    """Свободный прямоугольник w×h в текстуре."""
    I = cv2.integral(used.astype(np.uint8)); s = I[h:, w:]-I[:-h, w:]-I[h:, :-w]+I[:-h, :-w]; y, x = np.where(s == 0)
    if not len(y): return None
    i = (y+x).argmin(); used[y[i]:y[i]+h, x[i]:x[i]+w] = True; return x[i], y[i]
def samp(uv): return ndi_sample(uv.reshape(-1, 2)*S-.5)
def ndi_sample(p):
    n = len(p); w = 1024; q = np.zeros((-(-n//w)*w, 2), np.float32); q[:n] = p; q = q.reshape(-1, w, 2)
    return np.concatenate([cv2.remap(col, c[..., 0], c[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(-1, 3) for c in np.array_split(q, max(1, len(q)//20000+1))])[:n]
PX = 0.0005                                                      # м на пиксель (4096)
VV, NNr, JJ, WW = m.V.astype(float), m.Nn.astype(float), m.J.copy(), m.W.copy(); JR = m.rd(pr.attributes.JOINTS_0); src_dtype = JR.dtype
def split(hv, lev, fr):
    """Разрезать треугольники (маска fr) по линии hv = lev; новые точки общие для соседей — щелей нет."""
    global F, UV, X, VV, NNr, JJ, WW, FR
    s_ = hv[F]-lev; s_[np.abs(s_) < 2e-5] = 0; cr = fr & (s_.min(1) < 0) & (s_.max(1) > 0); new = {}; add = []; tri = []; base = len(X)
    def mid(a, b):
        k_ = (min(a, b), max(a, b))
        if k_ not in new: a, b = k_; t = (lev-hv[a])/(hv[b]-hv[a]); new[k_] = base+len(add); add.append((a, b, t))
        return new[k_]
    for i in np.where(cr)[0]:
        f = F[i]; q = s_[i]; pos, neg = [], []
        for c_ in range(3):
            a, b = f[c_], f[(c_+1) % 3]; qa, qb = q[c_], q[(c_+1) % 3]
            if qa >= 0: pos.append(a)
            if qa <= 0: neg.append(a)
            if qa*qb < 0: v = mid(a, b); pos.append(v); neg.append(v)
        for P_ in (pos, neg):
            for j in range(1, len(P_)-1): tri.append((P_[0], P_[j], P_[j+1]))
    if not add: return hv
    a, b, t = (np.array(z) for z in zip(*add)); a = a.astype(int); b = b.astype(int); t = t[:, None]; L_ = lambda v: np.concatenate([v, v[a]*(1-t)+v[b]*t])
    X, VV, UV = L_(X), L_(VV), L_(UV); NNr = L_(NNr); NNr /= np.linalg.norm(NNr, axis=1, keepdims=True); nj, nw_ = [], []
    for i in range(len(a)):
        d = {}
        for v, k_ in ((a[i], 1-t[i, 0]), (b[i], t[i, 0])):
            for j, w in zip(JJ[v], WW[v]): d[j] = d.get(j, 0)+w*k_
        z = sorted(d.items(), key=lambda q: -q[1])[:4]; z += [(0, 0.)]*(4-len(z)); w = np.array([q[1] for q in z]); nj.append([q[0] for q in z]); nw_.append(w/w.sum())
    JJ = np.concatenate([JJ, np.array(nj)]); WW = np.concatenate([WW, np.array(nw_)]); F = np.concatenate([F[~cr], np.array(tri)]); return L_(hv[:, None])[:, 0]
SRC = np.arange(len(X)); DONE = []; NOV = {}                       # NOV — исправленные нормали для вершин полоски
def tri_colors(T, n=5):
    b = np.array([(i, j, n-i-j) for i in range(n+1) for j in range(n+1-i)], float)/n; q = np.einsum('sk,tkc->tsc', b, UV[F[T]]); return samp(q.reshape(-1, 1, 2)).reshape(len(T), -1, 3), np.einsum('sk,tkc->tsc', b, X[F[T]])
def cyl(a, b, sel):
    ax = b-a; ax /= np.linalg.norm(ax); e1 = np.cross(ax, [0, 0, 1.]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); v = X-a; t = v@ax; r = v-np.outer(t, ax)
    return t, np.arctan2(r@e2, r@e1), np.linalg.norm(r, axis=1)
def wrapd(x): return (x+np.pi) % (2*np.pi)-np.pi
def limb(name, a, b, reg, t0, t1, skin_only, NS):
    PY = .001 if skin_only else PX                                 # кожа гладкая — по высоте хватает 1 мм на пиксель
    t, th, rad = cyl(J[a], J[b], reg); fr = reg[F].all(1); tm = t[F]; near = np.where(fr & (tm.max(1) > t0) & (tm.min(1) < t1))[0]
    C, P = tri_colors(near); lum = C.mean(2); ax = J[b]-J[a]; ax /= np.linalg.norm(ax); ts = (P-J[a])@ax; e1 = np.cross(ax, [0, 0, 1.]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); r_ = P-J[a]-ts[..., None]*ax; an = np.arctan2(r_@e2, r_@e1)
    NB = 48; B = np.floor((an+np.pi)/(2*np.pi)*NB).astype(int) % NB; dark = lum < 70; edge = np.full(NB, np.nan)
    for q in range(NB):
        z = ts[(B == q) & dark]
        if len(z) > 8: edge[q] = np.percentile(z, 98.5)
    med = np.nanmedian(edge); edge = np.where(np.isfinite(edge), edge, med); e_m = ndimage.median_filter(edge, 9, mode='wrap'); edge = ndimage.gaussian_filter1d(np.clip(edge, e_m-.003, e_m+.002), 1.6, mode='wrap')
    E = lambda q: np.interp((q+np.pi)/(2*np.pi)*NB-.5, np.arange(-1, NB+1), np.r_[edge[-1], edge, edge[0]])
    h = t-E(th); hf = h[F]; R0 = np.median(rad[reg & (np.abs(h) < .02)]); print('  ', name, 'edge t %.3f..%.3f  radius %.3f' % (edge.min(), edge.max(), R0))
    lo, hi = (.0022, .034 if 'shorts' in name else .026) if skin_only else (-.009, .009)
    for lev in (lo, hi):
        fr = reg[F].all(1); h2 = split(h, lev, fr); n1 = len(X)
        if n1 > len(h): reg = np.r_[reg, np.ones(n1-len(h), bool)]; h = h2
    t, th, rad = cyl(J[a], J[b], reg); hf = h[F]; T = np.where(reg[F].all(1) & (hf.max(1) <= hi+3e-5) & (hf.min(1) >= lo-3e-5))[0]
    if skin_only:                                                  # свет на коже под краем: нормали берём с чистой кожи чуть ниже (иначе «подтёки»)
        ring = np.where(reg & (h > hi-.002) & (h < hi+.022))[0]; gx = np.linspace(-np.pi, np.pi, 72, endpoint=False); wg = np.exp(-.5*(wrapd(th[ring][None]-gx[:, None])/.16)**2)*(1+0*h[ring][None]); RN = np.einsum('gn,nk->gk', wg, NNr[ring]); RN /= np.linalg.norm(RN, axis=1, keepdims=True)
        vs = np.unique(F[T]); q_ = ((th[vs]+np.pi)/(2*np.pi)*72) % 72; i_ = np.floor(q_).astype(int); f_ = (q_-i_)[:, None]; n_ = RN[i_ % 72]*(1-f_)+RN[(i_+1) % 72]*f_; w_ = np.clip((hi-h[vs])/.012, 0, 1)[:, None]; w_ = w_*w_*(3-2*w_); n_ = NNr[vs]*(1-w_)+n_*w_; NOV.update(zip(vs.tolist(), n_/np.linalg.norm(n_, axis=1, keepdims=True)))
    if 'sleeve' in name:                                           # изнанка края рукава телесного цвета → цвет ткани
        fr = reg[F].all(1); hs_ = h[F]; P_ = X[F]; fn = np.cross(P_[:, 1]-P_[:, 0], P_[:, 2]-P_[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12); q_ = np.where(fr & (hs_.max(1) < .012) & (hs_.min(1) > -.008) & (fn@ax > .5) & (hs_.max(1) < .008))[0]
        sr = np.where(reg & (h > .012) & (h < .026))[0]; gb = lambda a_: np.floor((a_+np.pi)/(2*np.pi)*24).astype(int) % 24; bs = gb(th[sr]); sk_r = np.array([np.median(rad[sr][bs == z]) if (bs == z).sum() > 2 else np.nan for z in range(24)]); sk_r = np.where(np.isfinite(sk_r), sk_r, np.nanmedian(sk_r))
        ot = np.where(reg & (h > -.016) & (h < -.004))[0]; bo = gb(th[ot]); ou = np.array([np.percentile(rad[ot][bo == z], 85) if (bo == z).sum() > 2 else np.nan for z in range(24)]); ou = np.where(np.isfinite(ou), ou, np.nanmedian(ou)); sm_ = lambda v: ndimage.gaussian_filter1d(v, .8, mode='wrap'); ou, sk_r = sm_(ou), sm_(sk_r)
        q_ = np.where(fr & (hs_.max(1) < .013) & (hs_.min(1) > -.010))[0]; an_ = np.arctan2(np.sin(th[F[q_]]).sum(1), np.cos(th[F[q_]]).sum(1)); it = lambda v: np.interp((an_+np.pi)/(2*np.pi)*24-.5, np.arange(-1, 25), np.r_[v[-1], v, v[0]]); o_, k_ = it(ou), it(sk_r); mr = rad[F[q_]].mean(1); gp = np.maximum(o_-k_, .002)
        C_, _p = tri_colors(q_); lipn = (fn[q_]@ax > .5) & (rad[F[q_]].min(1) > k_+.0025) & (hs_[q_].max(1) < .008); outr = (who == 'f' and sd == 'Right') & (hs_[q_].max(1) < .009) & (mr > k_+.6*gp) & (gp > .004) & (fn[q_]@ax > -.35); q_ = q_[(lipn | outr) & (C_.mean((1, 2)) > 40)]; T = np.setdiff1d(T, q_)
        if len(q_): at = place(24, 24); C_, _p = tri_colors(near); C_ = C_.reshape(-1, 3); col[at[1]:at[1]+24, at[0]:at[0]+24] = np.median(C_[C_.mean(1) < 50], 0); [DONE.append((f_, c_, F[f_, c_], (at[0]+12+c_)/S, (at[1]+12+(c_ == 1))/S)) for f_ in q_ for c_ in range(3)]
        print('     sleeve lip triangles', len(q_))
    # раскраска полоски: по углу и расстоянию от края, из старой текстуры
    nw = int(round(2*np.pi*R0/PX)); nh = int(round((hi-lo)/PY)); C, P = tri_colors(T, 14); ts = (P-J[a])@ax; r_ = P-J[a]-ts[..., None]*ax; an = np.arctan2(r_@e2, r_@e1); hs = ts-E(an)
    ix = np.clip(((an+np.pi)/(2*np.pi)*nw).astype(int), 0, nw-1).ravel(); iy = np.clip(((hs-lo)/PY).astype(int), 0, nh-1).ravel(); C = C.reshape(-1, 3); hs = hs.ravel(); L = C.mean(1); red = C[:, 2] > C[:, 1]+22
    ok_s = (L > (100 if skin_only else 88)) & (hs > (.006 if skin_only else .0032)); ok_c = (L < 62) & (hs < -.0032) & ~((C[:, 2] > 130))
    def field(ok, sx, sy):
        n = np.zeros((nh, nw), np.float32); c = np.zeros((nh, nw, 3), np.float32); np.add.at(n, (iy[ok], ix[ok]), 1); np.add.at(c, (iy[ok], ix[ok]), C[ok]); out = None
        for s_ in (1, 2.5, 6, 16):                                 # мелкое сглаживание, пустоты — из более грубого
            f = lambda q: ndimage.gaussian_filter(q, (sy*s_, sx*s_), mode=('nearest', 'wrap')); w = f(n); v = np.stack([f(c[..., i]) for i in range(3)], 2)/np.maximum(w, 1e-9)[..., None]; a_ = np.clip(w/.02, 0, 1)[..., None]
            out = (v, a_) if out is None else (out[0]*out[1]+v*(1-out[1]), np.maximum(out[1], a_))
        return out[0]
    sk = field(ok_s, 10, 7*PX/PY); hh = lo+(np.arange(nh)+.5)*PY
    raw = field(L > -1, 1.2, 1.2); wb = np.clip((hh-(hi-(.010 if skin_only else .004)))/(.0095 if skin_only else .0035), 0, 1); wb = (wb*wb*(3-2*wb))[:, None, None]; sk = sk*(1-wb)+raw*wb
    if skin_only: im = sk*(1-.16*np.exp(-np.maximum(hh, 0)/.004))[:, None, None]          # мягкая тень под краем рукава / шорт
    else:
        cl = field(ok_c, 8, 6); a_ = np.clip(.5-hh/(PX*2.2), 0, 1)[:, None, None]; wl = np.clip(((lo+.004)-hh)/.0035, 0, 1); wl = (wl*wl*(3-2*wl))[:, None, None]; cl = cl*(1-wl)+raw*wl
        im = cl*a_+sk*(1-.10*np.exp(-np.maximum(hh, 0)/.003))[:, None, None]*(1-a_)
    # куски по углу
    ac = np.arctan2(np.sin(th[F[T]]).sum(1), np.cos(th[F[T]]).sum(1)); sg = np.floor((ac+np.pi)/(2*np.pi)*NS).astype(int) % NS
    for q in range(NS):
        TT = T[sg == q]
        if not len(TT): continue
        c0 = -np.pi+(q+.5)*2*np.pi/NS; d = wrapd(th[F[TT]]-c0); d = d-0; x0 = d.min()-3*PX/R0; x1 = d.max()+3*PX/R0; w_ = int(np.ceil((x1-x0)*R0/PX)); at = place(w_+8, nh+8)
        if at is None: sys.exit('no free room %d x %d' % (w_, nh))
        ax_, ay_ = at[0]+4, at[1]+4; gx = (np.arange(-4, w_+4)+.5)*PX/R0+x0+c0; cx = ((gx+np.pi) % (2*np.pi))/(2*np.pi)*nw-.5; rows = np.clip(np.arange(-4, nh+4), 0, nh-1); i0 = np.floor(cx).astype(int); fx = (cx-i0)[None, :, None]
        im_ = im[rows]; col[ay_-4:ay_+nh+4, ax_-4:ax_+w_+4] = im_[:, i0 % nw]*(1-fx)+im_[:, (i0+1) % nw]*fx
        s_ = SN/S; cv2.rectangle(nrm, (int((ax_-4)*s_), int((ay_-4)*s_)), (int((ax_+w_+4)*s_), int((ay_+nh+4)*s_)), (255, 128, 128), -1)
        for i_, f_ in enumerate(TT):
            for c_ in range(3):
                v = F[f_, c_]; DONE.append((f_, c_, v, (ax_+(d[i_, c_]-x0)*R0/PX)/S, (ay_+np.clip((h[v]-lo)/PY, .5, nh-.5))/S))
    print('     triangles', len(T), 'h %.3f..%.3f' % (lo, hi), 'patch', nw, 'x', nh)
def flush():
    """Новые вершины для полоски (своя развёртка)."""
    global F, UV, X, VV, NNr, JJ, WW
    D_ = np.array([(q[0], q[1], q[2]) for q in DONE]); u = np.array([q[3:] for q in DONE]); key = np.c_[D_[:, 2], np.round(u*S*8)].astype(np.int64); _, fi, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); v = D_[fi, 2]; F[D_[:, 0], D_[:, 1]] = len(X)+inv.ravel()
    X, VV, NNr, JJ, WW = (np.concatenate([q, q[v]]) for q in (X, VV, NNr, JJ, WW)); n0_ = len(X)-len(v); [NNr.__setitem__(n0_+i, NOV[z]) for i, z in enumerate(v.tolist()) if z in NOV]; NOV.clear(); UV = np.concatenate([UV, u[fi]]); DONE.clear()
def rg(*q):
    ids = [i for i, n in enumerate(m.names) if any(n.endswith(k) or n.startswith(k) for k in q)]; return (WW*np.isin(JJ, ids)).sum(1) > .5
for sd in ('Left', 'Right'):
    L = np.linalg.norm(J[sd+'Leg']-J[sd+'UpLeg']); limb(sd+' shorts', sd+'UpLeg', sd+'Leg', rg(sd+'UpLeg', sd+'Leg') & (X[:, 0]*J[sd+'UpLeg'][0] > 0), L*.45, L*(.68 if who == 'f' else .75), who == 'm', 5); flush()
    L = np.linalg.norm(J[sd+'ForeArm']-J[sd+'Arm']); limb(sd+' sleeve', sd+'Arm', sd+'ForeArm', rg(sd+'Arm', sd+'ForeArm'), .02, L*.85, True, 4); flush()
print('  vertices', len(m.V), '->', len(X), 'triangles', len(F))
blob = bytearray(g.binary_blob())
from pygltflib import BufferView, Accessor
def put(ai, arr):
    a = g.accessors[ai]; dt = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a.componentType]; arr = np.ascontiguousarray(arr, dt)
    if arr.dtype.itemsize*(arr.shape[1] if arr.ndim > 1 else 1) % 4 and arr.ndim > 1: raise SystemExit('align')
    while len(blob) % 4: blob.append(0)
    g.bufferViews.append(BufferView(buffer=0, byteOffset=len(blob), byteLength=arr.nbytes, target=g.bufferViews[a.bufferView].target)); blob.extend(arr.tobytes()); a.bufferView = len(g.bufferViews)-1; a.byteOffset = 0; a.count = len(arr)
A = pr.attributes
wa = g.accessors[A.WEIGHTS_0]; assert wa.componentType == 5126
put(A.POSITION, VV); put(A.NORMAL, NNr); put(A.JOINTS_0, JJ); put(A.WEIGHTS_0, WW); put(A.TEXCOORD_0, UV)
ia = g.accessors[pr.indices]; ia.componentType = 5125; put(pr.indices, F.reshape(-1, 1))
# выбросить старые данные, на которые больше никто не ссылается
keep = sorted({a.bufferView for a in g.accessors if a.bufferView is not None} | {i.bufferView for i in g.images if i.bufferView is not None}); nb_ = bytearray(); rem = {}; bvs = []
for i in keep:
    bv = g.bufferViews[i]; o = bv.byteOffset or 0
    while len(nb_) % 4: nb_.append(0)
    d_ = bytes(blob[o:o+bv.byteLength]); bv.byteOffset = len(nb_); nb_.extend(d_); rem[i] = len(bvs); bvs.append(bv)
for a in g.accessors: a.bufferView = None if a.bufferView is None else rem[a.bufferView]
for i in g.images: i.bufferView = None if i.bufferView is None else rem[i.bufferView]
g.bufferViews = bvs; blob = nb_
g.buffers[0].byteLength = len(blob); g.set_binary_blob(bytes(blob)); g.save(OC); shutil.copy(CH.replace('.glb', '.hand.json'), OC.replace('.glb', '.hand.json'))
os.makedirs(OT, exist_ok=True); cv2.imwrite(OT+'/texture_pbr_20250901.png', col.clip(0, 255).round().astype(np.uint8)); cv2.imwrite(OT+'/texture_pbr_20250901_normal.png', nrm)

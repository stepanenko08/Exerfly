# Проверка велотренажёра: python3 bike_chk.py модель_м.glb,модель_ж.glb — кисти в ручках руля, подошва на педали, колени (мм / градусы)
import sys, json
from check import *
for fn in sys.argv[1].split(','):
    m = M(fn); B = json.load(open(fn.replace('.glb', '.bike.json'))); c, N = m.clip('stationary_bike'); Gy, Gz = B['G']
    hand = {k: m.reg(k+'Hand') for k in ('Left', 'Right')}; foot = {k: m.reg(k+'Foot', k+'Toe') for k in ('Left', 'Right')}; gr, pd, gap, kx = [], [], [], []
    for f in range(0, N, 2):
        W = m.rig.world(c, f)
        for k, sg in (('Left', 1), ('Right', -1)):
            H = m.skin(W, hand[k]); s = (np.abs(H[:, 0]) > 0.178) & (np.abs(H[:, 0]) < 0.296); d = np.hypot(H[s, 1]-Gy, H[s, 2]-Gz); gr.append(B['R']-d.min())
            nd = 'BikePedal'+k[0]; t = c[nd]['translation'][f]; q = qmat(c[nd]['rotation'][f]); F = (m.skin(W, foot[k])-t)@q            # стопа в осях педали
            x0 = sg*B['PC']-B['PW']/2; x1 = sg*B['PC']+B['PW']/2; s = (F[:, 0] > x0) & (F[:, 0] < x1) & (np.abs(F[:, 2]) < 0.056); pd.append(B['top']-F[s, 1].min())
            s2 = s & (np.abs(F[:, 2]) < 0.03); gap.append(F[s2, 1].min()-B['top'])
            kx.append(W(k+'Leg')[0, 3]-W(k+'UpLeg')[0, 3])
    print(fn, 'hand into grip max %.1f mm | sole into pedal max %.1f mm, ball gap %.1f..%.1f mm | knee x off hip %.0f..%.0f mm' % (max(gr)*1000, max(pd)*1000, min(gap)*1000, max(gap)*1000, min(kx)*1000, max(kx)*1000))

# Сгиб таза к бедру: python3 flex.py модель_м.glb,модель_ж.glb burpee,squat 2 (шаг в кадрах) — больше ~135° сетка шорт сминается
import sys; from check import *
for fn in sys.argv[1].split(','):
    m=M(fn); W0=m.rig.world({},0); u0={}
    for a in sys.argv[2].split(','):
        c,N=m.clip(a); out=[]
        for f in range(0,N,int(sys.argv[3])):
            W=m.rig.world(c,f); R=lambda W:W('Hips')[:3,:3]/np.linalg.norm(W('Hips')[:3,:3],axis=0); D=R(W)@R(W0).T; v=D.T@(W('LeftLeg')[:3,3]-W('LeftUpLeg')[:3,3]); hp=W('LeftUpLeg')[:3,3]; out.append((round(f/30,2),round(np.degrees(np.arctan2(v[2],-v[1]))),round(float(hp[1]),2),round(float(W('LeftLeg')[1,3]),2)))
        print(fn,a,'max flex',max(o[1] for o in out)); 
        if a=='burpee': print([o for o in out if .5<o[0]<1.6 or 3<o[0]<4.1])

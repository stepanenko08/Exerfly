import sys; from check import *
for fn in sys.argv[1].split(','):
    m=M(fn)
    for a in sys.argv[2].split(','):
        c,N=m.clip(a); P=np.array([[m.rig.world(c,f)(b)[:3,3] for b in('LeftHand','RightHand','LeftForeArm','RightForeArm','Head','Hips','LeftFoot','RightFoot','LeftLeg')] for f in range(N)])
        v=np.diff(P,axis=0); ac=np.linalg.norm(np.diff(v,axis=0),axis=2)*1000
        rot={b:np.degrees(2*np.arccos(np.clip(np.abs((d['rotation'][1:]*d['rotation'][:-1]).sum(1)),0,1))) for b,d in c.items() if 'rotation' in d and len(d['rotation'])==N}
        w=sorted(((r.max(),b,int(r.argmax())) for b,r in rot.items()),reverse=True)[:4]
        print(fn,a,N,'loop gap mm %.1f'%(1000*np.linalg.norm(P[0]-P[-1],axis=1).max()),'max accel mm/f² %.1f @%d'%(ac.max(),ac.max(1).argmax()),'max turn/frame',[(round(float(x),1),b,f) for x,b,f in w],'foot drift %.1f mm'%(1000*np.ptp(P[:,6:8],0).max()))

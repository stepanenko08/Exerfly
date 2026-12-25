import sys; from check import *
m=M(sys.argv[1]); c,N=m.clip(sys.argv[2])
for b in('LeftArm','LeftForeArm','LeftHand','LeftUpLeg','RightLeg','Spine','Head'):
    r=c[b]['rotation']; a=np.degrees(2*np.arccos(np.clip(np.abs((r[1:]*r[:-1]).sum(1)),0,1))); i=np.argsort(-a)[:6]; print(b,[(int(k),round(float(a[k]))) for k in sorted(i)])

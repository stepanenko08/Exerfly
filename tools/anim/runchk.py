# Проверка бега: python3 runchk.py м.glb,ж.glb — подошва и полотно, скольжение опорной стопы, кисть у тела, рывки, разница между шагами
import sys; from check import *
from scipy.spatial import cKDTree
V_=10/3.6; DK=.20; ST=.345; T1=44/60
for fn in sys.argv[1].split(','):
    m=M(fn); c,N=m.clip('treadmill_run'); lo=[]; sl=[]; hd=[]; up=[]
    ft={k:m.reg(k+'Foot',k+'Toe') for k in('Left','Right')}; hn={k:m.reg(k+'Hand') for k in ft}; body=m.reg('Hips','Spine','UpLeg'); prev={}
    for f in range(N):
        W=m.rig.world(c,f)
        for k,dp in(('Left',0),('Right',.5)):
            ph=(f/60/T1+dp)%1; F=m.skin(W,ft[k])
            if ph<ST: lo.append((F[:,1].min()-DK)*1000)
            b=W(k+'ToeBase')[:3,3]
            if .06<ph<.24 and k in prev and prev[k][0]==f-1: sl.append(((b-prev[k][1])[2]*60+V_)*1000/60)
            prev[k]=(f,b)
            if ph>.7 and ph<.78: up.append((F[:,1].min()-DK)*1000)
        if f%4==0:
            P,n=m.skin(W,body,True); t=cKDTree(P)
            for k in hn: H=m.skin(W,hn[k]); d,i=t.query(H); hd.append((np.einsum('ij,ij->i',H-P[i],n[i]).min()*1000,f,k))
    S=np.array([[m.rig.world(c,f)(b)[:3,3] for b in('LeftFoot','RightFoot','LeftLeg','RightLeg','LeftHand','Head','Hips')] for f in range(N)])*1000; a=np.linalg.norm(np.diff(S,2,axis=0),axis=2)
    w=np.concatenate([np.ones(1)]); L=S[-1]-S[0]; j=np.linalg.norm((S[1]-S[0])-(S[-1]-S[-2]),axis=1).max()
    print(fn,N,'| опора: подошва %.1f..%.1f мм | скольжение за кадр до %.2f мм | стопа в проносе над полотном от %.0f мм | кисть до тела мин %.0f мм @%s | рывок стопа %.0f колено %.0f кисть %.0f голова %.0f | стык %.2f мм, скорость на стыке %.1f'%(min(lo),max(lo),max(map(abs,sl)),min(up),min(hd)[0],min(hd)[1:],a[:,:2].max(),a[:,2:4].max(),a[:,4].max(),a[:,5].max(),np.abs(L).max(),j)); 
    print('   ход головы x,y,z мм',np.ptp(S[:,5],0).round(),'таза',np.ptp(S[:,6],0).round())

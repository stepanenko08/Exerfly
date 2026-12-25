# Пресс и кор: зазоры с ковриком, локоть-колено, линия тела в планке, руки и центр тяжести в висе
import sys; from check import *
T=.012
for fn in sys.argv[1].split(','):
    m=M(fn); R={k:m.reg(*q) for k,q in dict(hips=('Hips','UpLeg'),lowback=('Spine',),mid=('Spine1',),upper=('Spine2','LeftShoulder','RightShoulder'),head=('Head','Neck'),handL=('LeftHand',),handR=('RightHand',),armL=('LeftArm','LeftForeArm'),armR=('RightArm','RightForeArm'),footL=('LeftFoot','LeftToe'),footR=('RightFoot','RightToe')).items()}
    ang=lambda a,b,c:np.degrees(np.arccos(np.clip((a-b)@(c-b)/np.linalg.norm(a-b)/np.linalg.norm(c-b),-1,1)))
    for a in sys.argv[2].split(','):
        c,N=m.clip(a); print('==',fn,a,N)
        rows=[]
        for f in range(0,N,max(1,N//12)):
            W=m.rig.world(c,f); p=lambda n:W(n)[:3,3]; r={k:(m.skin(W,s)[:,1].min()-T)*1000 for k,s in R.items()}
            if a=='bicycle_crunch':
                kl=m.skin(W,m.reg('LeftLeg','LeftUpLeg')); kr=m.skin(W,m.reg('RightLeg','RightUpLeg')); el=m.skin(W,R['armL']); er=m.skin(W,R['armR'])
                r['eR-kL']=cKDTree(kl).query(er)[0].min()*1000; r['eL-kR']=cKDTree(kr).query(el)[0].min()*1000
            if a.startswith('plank'): s_=(p('LeftArm')+p('RightArm'))/2; h=(p('LeftUpLeg')+p('RightUpLeg'))/2; k=(p('LeftFoot')+p('RightFoot'))/2; r['line']=ang(s_,h,k); r['sh-wr z']=(s_[2]-p('LeftHand')[2])*1000; r['elb']=ang(p('LeftArm'),p('LeftForeArm'),p('LeftHand'))
            if a in('hanging_leg_raise','pullup'): r={'elb':ang(p('LeftArm'),p('LeftForeArm'),p('LeftHand')),'knee':ang(p('LeftUpLeg'),p('LeftLeg'),p('LeftFoot')),'foot y':m.skin(W,R['footL'])[:,1].min()*1000,'back z':m.skin(W,m.reg('Hips','Spine','Spine1','Spine2'))[:,2].min()*1000,'grip':np.linalg.norm(np.mean([p('LeftHandGrip')],0)[1:]-[2.32,0])*1000}
            rows.append((f,r))
        ks=list(rows[0][1]); print('   f '+' '.join('%7s'%k for k in ks))
        for f,r in rows: print('%4d '%f+' '.join('%7.0f'%r[k] for k in ks))

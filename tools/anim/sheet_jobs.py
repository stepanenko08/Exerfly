import json,sys,subprocess
js="global.window=global;require('../../js/data.js');process.stdout.write(JSON.stringify(EXERFLY))"
D=json.loads(subprocess.check_output(['node','-e',js]))
def cams(a,az=(90,25,205),k=1.0,fov='30deg'):
    for e in D['EXERCISES']:
        for v in e['model']['variants']:
            if v['anim']==a:
                m=e['model']; r=float(m['orbit'].split()[2][:-1])*k; return [[f'{z}deg {80 if z!=205 else 72}deg {r:.2f}m',m['target'],fov] for z in az]
if __name__=='__main__':
    fr={'squat':[0,.2,.44,.63,.8],'lunge':[0,.12,.22,.35,.6],'lunge_bodyweight':[0,.12,.22,.35,.6],'pistol_squat':[0,.215,.36,.517,.62],'pullup':[0,.12,.25,.377,.6],'hip_thrust':[0,.2,.429,.6,.8]}
    K=dict(leg_press=.9,overhead_squat=.95,back_squat=.95)
    jobs=[]
    for a in sys.argv[2:]:
        for s in('m.glb','f.glb'): jobs.append(dict(out=f'out/{a}_{s[0]}.jpg',src=[s],anim=a,fr=fr.get(a,[0,.25,.5,.65,.85]),cams=cams(a,k=K.get(a,.82))))
    json.dump(jobs,open(sys.argv[1],'w'))

"""4052 H. Separate rotor vs H intersections from the path of the passenger."""
import sys
import json
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'72TS-Transfer-Check-r07'))
import check as c
import transfer_gpu as gpu


def test(mode):
    assert '5060 Ti' in gpu.dev
    src=HERE.parent/'72TS-Check-Detail-r07/4052/72TS4052-H-Detail-r07.glb'
    g=c.Clip(src)
    assert g.sha=='8aafbda83c1ae295e6e672df208420fde8a680779b692fe8d1a66f8e53c5bb8d'
    fixed,rotor={},{}
    for n in g.hw:
        if not n.startswith('4052_') or 'Door_' in n: continue
        assert not {'translation','rotation'}.intersection(g.node[n])
        move='Blade_' in n or 'leaf_' in n
        if mode=='rods': move='Select_rod' in n
        if mode=='half': move=n[5:] in ('TS_leaf_2','Blade_2','Blade_3')
        if mode=='rear':
            move=n[5:]=='Blade_3'
            if n[5:]=='TS_leaf_2':
                t=g.tri[n]
                select=t[:,:,1]>t[:,:,0]
                assert (select==select[:,:1]).all() and select[:,0].sum()==10736
                fixed['Side']=t[~select[:,0]]
                rotor['Rear']=t[select[:,0]]
                continue
        if mode=='rods' and ('Blade_' in n or 'leaf_' in n): continue
        (rotor if move else fixed)[n[5:]]=g.tri[n]
    assert len(rotor)==dict(turn=6,rods=2,half=3,rear=2)[mode]
    events={}
    frames=[]
    steps=(0,5,10,15,20,22.5,25,30,35,40,45)
    for deg in (range(46) if mode=='rear' else steps):
        a=np.radians(deg)/2
        R=c.rotation([0,0,np.sin(a),np.cos(a)])
        turn={n:t@R.T for n,t in rotor.items()}
        result=gpu.crossing(turn,fixed,np.zeros(3),np.zeros(3))
        hits=[]
        for e in result['events']:
            key=e['part']+'/'+e['obstacle']
            hits.append(key)
            if key not in events:
                events[key]=dict(deg=deg,faces=e['face'],triangles=e['triangles'])
        print(deg,result['pairs'],hits,flush=True)
        frames.append(dict(deg=deg,triangle_pairs=result['pairs'],groups=hits))
    info=dict(source=g.sha,device=gpu.dev,rotor=list(rotor),fixed=list(fixed),
              poses=frames,first_examples=events)
    data=(json.dumps(info,indent=2,allow_nan=False)+'\n').encode()
    dst=HERE/(mode+'.json')
    if not dst.exists():
        with dst.open('xb') as f:
            f.write(data)
    assert dst.read_bytes()==data


if __name__=='__main__':
    for mode in sys.argv[sys.argv.index('--')+1:]:
        test(mode)

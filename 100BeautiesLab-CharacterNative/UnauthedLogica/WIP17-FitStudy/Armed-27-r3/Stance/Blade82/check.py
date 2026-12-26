"""Read only compare.py output. Run via Blender -b --factory-startup -P check.py."""
from pathlib import Path
from mathutils.bvhtree import BVHTree
import json
import numpy as np
here=Path(__file__).resolve().parent
scratch=Path('.cache/stance-blade82')
views=json.loads((here/'views.json').read_bytes())

def tree(a):
    return BVHTree.FromPolygons(a.tolist(),np.arange(len(a)).reshape(-1,3).tolist(),all_triangles=True)

def extent(a):
    return np.array([a.min(0),a.max(0)])

def cross(data,pairs,key,static,frames):
    out={}
    for bone,transform in pairs:
        v=data[bone]
        frames_m=frames[:,list(data['bones']).index(transform)]
        for f,t in enumerate(frames_m,1):
            moved=v@t[:3,:3].T+1000*t[:3,3]
            lo,hi=extent(moved)
            bvh=None
            for n,(s,z) in static.items():
                name=key+' '+bone+' × '+n
                rec=out.setdefault(name,dict(frames=0,candidates=0,hitFrames=[]))
                rec['frames']+=1
                if np.any(lo>z[1]) or np.any(hi<z[0]):continue
                rec['candidates']+=1
                if bvh is None:bvh=tree(moved)
                if s.overlap(bvh):rec['hitFrames'].append(f)
    return out

def collision(k):
    data=dict(np.load(scratch/(k+'.npz')))
    def fixed(names):
        return {n:(tree(data[n]),extent(data[n])) for n in names}
    targets=['leftShoulder','rightShoulder','chest','leftUpperLeg','rightUpperLeg',
             'leftLowerLeg','rightLowerLeg','leftFoot','rightFoot','head','leftUpperArm']
    if k!='R3':targets.append('Panels')
    result=cross(data,[('Blade','leftHand')],'ArmsCycle',fixed(targets),data['arms'])
    if k!='R3':
        front=fixed(['Panels'])
        for cycle,names in [('arms',['leftHand','leftLowerArm','Low','High','Carry']),
                            ('tray',['leftDoor','rightDoor','Slide','Tray','Core'])]:
            result.update(cross(data,[(n,n) for n in names],cycle,front,data[cycle]))
    print(k, {n:r['hitFrames'] for n,r in result.items() if r['hitFrames']})
    return result
summary={k:collision(k) for k in ('R3','A','B')}
(here/'overlap.json').write_text(json.dumps(dict(source=views['source'],pairs=summary),indent=2)+'\n',encoding='utf8')
assert not any(q['hitFrames'] for k in ('A','B') for q in summary[k].values())

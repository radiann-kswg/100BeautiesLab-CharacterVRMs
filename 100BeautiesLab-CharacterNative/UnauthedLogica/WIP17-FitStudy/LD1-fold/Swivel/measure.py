"""Compare F145 axis extents, in mm, for the actual two VRMs before and after the trial."""
import runpy
from swivel import asm, here, cache, modes
asm.out=cache/'swivel'/'755IU-LD1'
entry=runpy.run_module('measure_r3',run_name='__main__')
s=entry['s']
import numpy as np, json

def inspect(path,include_belt=True):
    s.m=q=s.File(path)
    s.ib=q.get(q.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    s.parent={c:i for i,node in enumerate(q.nodes) for c in node.get('children',[])}
    modes_out={}
    for mode in modes:
        poses=s.pose(mode)
        m={}
        for k,v,*_ in s.parts():
            if k in ('Core','BaseRail','Tray','SlideA','SlideB'):continue
            if not include_belt and k.startswith('Belt'):continue
            side=k[6] if k.startswith(('Barrel','Clevis','Bridge')) else k[4] if k.startswith('Fold') else k[-1]
            assert side in ('L','R')
            group='link' if k.startswith('Fold') else 'bridge' if k.startswith(('Bridge','Clevis')) else 'armour'
            mat=poses[k][-1]
            m.setdefault((side,group),[]).append((v@mat[:3,:3].T+mat[:3,3])*1000)
        values={}
        for sides in (['LR'] if mode=='ToGatling' else ['L','R']):
            def bounds(g):
                pts=np.vstack([v for side in sides for v in m[side,g]])
                return np.stack((pts.min(0),pts.max(0)))
            box=bounds('armour')
            link=bounds('link')
            values[sides]=dict(armour=box.round(3).tolist(),link=link.round(3).tolist(),
                 bridge=bounds('bridge').round(3).tolist(),
                 aboveBelow=[round(float(max(0,link[1,1]-box[1,1])),3),round(float(max(0,box[0,1]-link[0,1])),3)],
                 protrusion=np.maximum(0,(link-box)*np.array([[-1],[1]])).max(0).round(3).tolist())
            print(path.parent.parent.name,mode,sides,values[sides]['protrusion'])
        modes_out[mode]=values
    return modes_out
out={'units':'mm, world xyz at F145; each body includes belt, excludes bridge, fold, tray and core',
     'before':inspect(here.parent/'Clearance/755IU-LD1'/asm.src.name),
     'after':inspect(asm.out/asm.src.name),
     'withoutBeltBefore':inspect(here.parent/'Clearance/755IU-LD1'/asm.src.name,False),
     'withoutBeltAfter':inspect(asm.out/asm.src.name,False)}
(asm.out/'extent.json').write_text(json.dumps(out,indent=1)+'\n',encoding='utf8',newline='\n')

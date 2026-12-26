"""Run under Blender after study.py. Test the added static shapes at integer frames."""
from pathlib import Path
import json
import numpy as np
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
r3=Path(__file__).resolve().parents[2]
cache=r3.parents[3]/'.cache/stance-drive06'
base=r3/'Axis/7274IS06'

def tree(a):
    xyz=a.reshape(-1,3)
    return BVHTree.FromPolygons(xyz.tolist(),np.arange(len(xyz)).reshape(-1,3).tolist(),all_triangles=True)

def verify(stage):
    mod=np.load(cache/f'06-{stage}.npz')
    part=np.load(cache/f'parts-{stage}.npz')
    new=mod['new']*1000.
    fixed=np.vstack((new,mod['moved']*1000.))
    hits={}
    record={}
    for action in ('tray','cycle'):
        data=json.loads(next(base.glob('*-'+action+'.json')).read_bytes())
        for t in data['tracks']:
            for k in (('Tray','Core') if t['bone']=='Tray' else [t['bone']]):
                all_static=fixed if action=='tray' else new
                xyz=part[k]; pivot=part['pivot'+k]
                body=tree(xyz)
                low,high=xyz.min((0,1)),xyz.max((0,1))
                if action=='tray':
                    plow=np.min(all_static[:,:,0],axis=1)
                    phigh=np.max(all_static[:,:,0],axis=1)
                    all_static=all_static[(phigh>=low[0]) & (plow<=high[0])]
                tr=np.array(t['data']).reshape(data['frames'],-1)
                record[k]=len(tr)
                if not len(all_static):continue
                for i,v in enumerate(tr):
                    if t['rotation']:
                        mat=np.array(Quaternion([v[3], *v[:3]]).to_matrix())
                        local=(all_static-pivot)@mat+pivot
                    else:
                        local=all_static-(v-tr[0])*1000
                    keep=np.flatnonzero(((local.max(1)>=low)&(local.min(1)<=high)).all(1))
                    if len(keep)==0: continue
                    pairs=tree(local[keep]).overlap(body)
                    if pairs:
                        f=hits.setdefault(k,{'frames':[],'range_mm':{}})
                        f['frames'].append(i+1)
                        if len(f['frames'])==1:
                            src=all_static[keep[np.unique(np.array(pairs)[:,0])]]
                            f['range_mm']=[src.min((0,1)).tolist(),src.max((0,1)).tolist()]
    return dict(frames=record,affected=hits)
out={}
for stage in ('A','B'):
    out[stage]=verify(stage)
    print(stage,{k:(len(a['frames']),a['range_mm']) for k,a in out[stage]['affected'].items()},flush=True)
(cache/'probe.json').write_text(json.dumps(out,indent=2)+'\n')

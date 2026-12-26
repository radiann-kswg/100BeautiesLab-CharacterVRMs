"""Check the mating faces of the trial parts inside each rigid group, at rest."""
from pathlib import Path
from mathutils.bvhtree import BVHTree
import sys, bpy, json
import numpy as np

u=Path(__file__).resolve().parents[4]
for n in ('89','189'):
    folder=u.parents[1]/'.cache/wip17/detail27/ports'/('7274IS'+n)
    bpy.ops.wm.open_mainfile(filepath=str(next(folder.glob('*.blend'))),load_ui=False,use_scripts=False)
    links={};mesh={}
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH':continue
        key=obj.vertex_groups[0].name
        if key!='chest' and not key.startswith('Port'):continue
        m=obj.data
        v=np.empty(len(m.vertices)*3,'f')
        m.vertices.foreach_get('co',v)
        v=v.reshape(-1,3)*1000
        ind=np.empty(len(m.loops),'i')
        m.loops.foreach_get('vertex_index',ind)
        for label,i,count in json.loads(obj['parts']):
            item=obj.name+' / '+label
            ix,faces=np.unique(ind[i*3:(i+count)*3],return_inverse=True)
            points=v[ix]
            mesh[item]=(key,points.min(0),points.max(0),
                BVHTree.FromPolygons(points.tolist(),faces.reshape(-1,3).tolist(),all_triangles=True))
    def added(k):
        return k.startswith(('Outline ','Service ')) or 'Armor Journal' in k or k.startswith('Port')
    for k,(bone,a,b,tree) in mesh.items():
        if not added(k):continue
        links[k]=[j for j,(other,x,y,target) in mesh.items()
            if j!=k and bone==other and np.all((a<=y)&(b>=x)) and tree.overlap(target)]
    roots={k for k in mesh if not added(k) or 'Armor Breech' in k}
    while True:
        new=roots|{k for k,vals in links.items() if set(vals)&roots}
        if len(new)==len(roots):break
        roots=new
    missing=sorted(set(links)-roots)
    print(n,'tested',len(links),'unseated',missing,flush=True)
    (folder/'connections.json').write_text(json.dumps(dict(unseated=missing,contacts=links),indent=1)+'\n',encoding='utf8')
    assert not missing

"""Open the saved archive model with Blender and run this script. Check close neighbours of selected supports."""
import bpy,sys,hashlib,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
from functools import lru_cache
from collections import defaultdict
D=Path(bpy.data.filepath).parent
sc=bpy.context.scene
by=defaultdict(list)
for o in sc.objects:
    if o.type=='MESH': by[o.parent.name,o.name.split(' • ')[1].split('.')[0]].append(o)
@lru_cache(None)
def bvh(o): return BVHTree.FromPolygons([v.co for v in o.data.vertices],[t.vertices[:] for t in o.data.loop_triangles],all_triangles=True)
pairs=[]
def link(p,q,u,v):
    assert by[p,u] and by[q,v],(p,q,u,v)
    pairs.append((p,q,u,v))
link('Lift1','Drum','Neck sleeve','Neck sleeve')
for i in range(2,10): link('Lift%d'%i,'Lift%d'%(i-1),'Neck sleeve','Neck sleeve')
link('Helm','Lift9','Gorget','Neck sleeve')
link('Rotor','Drum','Race','Track')
if 'Tier1' in sc.objects:
    for i in range(1,4): link('Tier%d'%i,'Tier%d'%(i-1) if i>1 else 'Drum','Lower guide','Stack')
def trace(prefix,num,g,h,src,dst):
    link(prefix+'0',g,'Tube',src)
    for i in range(1,num): link(prefix+str(i),prefix+str(i-1),'Tube','Tube')
    link(h,prefix+str(num-1),dst,'Tube')
for j in (-1,1):
    trace('Arm%d.'%j,4,'Drum','Desk','Socket','Wrist')
for i in range(8):
    trace('StayShelf%d.'%i,5 if i>=4 else 2,'Rotor' if i>=4 else 'Drum','Shelf%d'%i,'Stay foot','Pivot')
for a in [45,135,225,315]:
    p='Pier%d.'%a; s='Stay%d.'%a
    link(p+'1','Drum','Ram','Ram')
    for i in [2,3]: link(p+str(i),p+str(i-1),'Ram','Ram')
    link(s+'1',p+'3','Telescope','Telescope')
    for i in [2,3,4]: link(s+str(i),s+str(i-1),'Telescope','Telescope')
    link('Base%d'%a,s+'4','Axle','Telescope')
    trace('Suspension%d.'%a,9,'Drum','Wheel%d'%a,'Suspension foot','Knuckle')
def dmin(obs,targets,mat,lim):
    best=lim
    for o in obs:
        for t in targets:
            tree=bvh(t)
            for v in o.data.vertices:
                d=tree.find_nearest(mat@v.co,best)[3]
                if d is not None: best=min(best,d)
                if best<.001: return best
    return best
result={}; cache={}
for frame in range(1,89):
    sc.frame_set(frame)
    for p,q,u,v in pairs:
        rel=sc.objects[q].matrix_world.inverted()@sc.objects[p].matrix_world
        key=(p,q,u,v,*(round(x,5) for row in rel for x in row))
        if key not in cache:
            a=by[p,u]; b=by[q,v]
            d=dmin(a,b,rel,1e5)
            cache[key]=dmin(b,a,rel.inverted(),d)
        name=f'{p} {u} / {q} {v}'
        if name not in result or cache[key]>result[name]['upper_mm']:
            result[name]=dict(frame=frame,upper_mm=cache[key])
r=dict(blend_sha256=hashlib.sha256((Path(bpy.data.filepath)).read_bytes()).hexdigest(),frames=88,links=len(pairs),max_sampled_upper_mm=max(a['upper_mm'] for a in result.values()),above_3={k:x for k,x in result.items() if x['upper_mm']>3},pairs=result)
print('LINKS',r['links'],r['max_sampled_upper_mm'],r['above_3'],flush=True)
(D/'supports.json').write_text(json.dumps(r,indent=2),encoding='utf8')


"""Open 72IUS8216.blend with Blender and run this script. Check close neighbours of selected supports."""
import bpy,sys,hashlib,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
from functools import lru_cache
from collections import defaultdict
D=Path(__file__).resolve().parent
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
link('Lift0','Drum','Neck sleeve','Floor')
for i in range(1,5): link('Lift%d'%i,'Lift%d'%(i-1),'Neck sleeve','Neck sleeve')
link('Helm','Lift4','Gorget','Neck sleeve')
for j in [-1,1]:
    for k in [-1,1]:
        key='Post%d.%d.'%(j,k)
        link(key+'0','Drum','Guide','Post foot')
        for i in range(1,4): link(key+str(i),key+str(i-1),'Guide','Guide')
        link('Canopy',key+'3','Capital','Guide')
def chain(key,n,start,end,origin):
    link(key+'0','Drum','Tube',start)
    for i in range(1,n): link(key+str(i),key+str(i-1),'Tube','Tube')
    link(origin,key+str(n-1),end,'Tube')
for side in ('DB','IO'):
    for i in range(4):
        gate=side+str(i)
        chain('Arm'+gate+'.',4,'Gate foot','Pivot',gate)
for a in [45,135,225,315]:
    s='Stay%d.'%a; p='Runner%d'%a
    link(p,'Drum','Ram','Strut')
    link(s+'1',p,'Telescope','Telescope')
    for i in range(2,5): link(s+str(i),s+str(i-1),'Telescope','Telescope')
    link('Base%d'%a,s+'4','Axle','Telescope')
    chain('Suspension%d.'%a,6,'Suspension foot','Knuckle','Wheel%d'%a)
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
r=dict(blend_sha256=hashlib.sha256((D/'72IUS8216.blend').read_bytes()).hexdigest(),frames=88,links=len(pairs),max_sampled_upper_mm=max(a['upper_mm'] for a in result.values()),above_3={k:x for k,x in result.items() if x['upper_mm']>3},pairs=result)
print('LINKS',r['links'],r['max_sampled_upper_mm'],r['above_3'],flush=True)
(D/'supports.json').write_text(json.dumps(r,indent=2),encoding='utf8')


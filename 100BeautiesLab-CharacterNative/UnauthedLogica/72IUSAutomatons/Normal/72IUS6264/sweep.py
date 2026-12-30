"""Open, straight pose of the saved machine. Find the first clash on each lock."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from steering import *
D=Path(bpy.data.filepath).parent
s=bpy.context.scene
s.frame_set(88)
def tree(v,t): return BVHTree.FromPolygons(v.tolist(),t,all_triangles=True)
wheels={a:[] for a in CORNERS}
fixed=[]
for ob in s.objects:
    if ob.type!='MESH' or min((ob.matrix_world@Vector(c)).z for c in ob.bound_box)>100: continue
    g=ob.parent.name
    v=np.array([(ob.matrix_world@q.co)[:] for q in ob.data.vertices])
    t=[q.vertices[:] for q in ob.data.loop_triangles]
    if g.startswith('Wheel'): wheels[int(g[5:])].append((ob.name,v,t))
    else: fixed.append((ob.name,tree(v,t),v.min(0),v.max(0),v))
lo=np.array([p[2] for p in fixed]); hi=np.array([p[3] for p in fixed])
def test(angle,stats=None):
    boxes=[]
    for a in CORNERS:
        m=np.array(steer(a,angle))
        allv=[]
        for name,v,t in wheels[a]:
            x=v@m[:3,:3].T+m[:3,3]
            l,h=x.min(0),x.max(0)
            allv.append(x)
            for i in np.where(((l<=hi)&(h>=lo)).all(axis=1))[0]:
                if tree(x,t).overlap(fixed[i][1]): return (name,fixed[i][0])
            if stats is not None and 'Tyre' in name:
                for i,(label,b,_,__,pts) in enumerate(fixed):
                    kind=next((k for k in ['Base','Suspension','Pier','Stay'] if label.startswith(k)),None)
                    if not kind: continue
                    gap=float(np.linalg.norm(np.maximum(0,np.maximum(l-hi[i],lo[i]-h))))
                    if gap>=stats.get(kind,[1e6])[0]: continue
                    tx=tree(x,t)
                    dist=stats.get(kind,[1e6])[0]
                    for vertices,target,lower,upper in [(x,b,lo[i],hi[i]),(pts,tx,l,h)]:
                        sep=np.maximum(0,np.maximum(lower-vertices,vertices-upper))
                        for point in vertices[(sep*sep).sum(axis=1)<dist*dist]:
                            d=target.find_nearest(point,dist)[3]
                            if d is not None: dist=min(dist,d)
                    if dist<stats.get(kind,[1e6])[0]: stats[kind]=[dist,angle,name,label]
                key='tyre_swept_'+str(a)
                old=stats.get(key,[l,h])
                stats[key]=[np.minimum(l,old[0]).tolist(),np.maximum(h,old[1]).tolist()]
        v=np.vstack(allv)
        low,high=v.min(0),v.max(0)
        for other,u,w in boxes:
            gap=float(np.linalg.norm(np.maximum(0,np.maximum(low-w,u-high))))
            assert gap>0
            if stats is not None and gap<stats.get('wheel_aabb_lower',[1e6])[0]: stats['wheel_aabb_lower']=[gap,angle,a,other]
        boxes.append((a,low,high))
result={'source_sha256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'step_deg':.25,'sides':[]}
for side in (1,-1):
    good=0
    for i in range(361):
        bad=side*i/4
        hit=test(bad)
        if hit:
            for _ in range(12):
                mid=(good+bad)/2
                if test(mid): bad=mid
                else: good=mid
            break
        good=bad
    result['sides'].append(dict(last_clear=good,first_hit=bad if hit else None,pair=hit))
    print('BOUND',result['sides'][-1],flush=True)
limit=int(min(abs(q['last_clear']) for q in result['sides'])*10)/10
stats={}
for angle in [0,limit,-limit,*range(-int(limit),int(limit)+1)]:
    assert not test(angle,stats)
result.update(inner_deg=limit,outer_deg=degrees(yaw(225,limit)),sampled_mm=stats)
print('SWEEP',result,flush=True)
(D/'sweep.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
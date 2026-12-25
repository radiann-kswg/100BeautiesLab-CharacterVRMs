"""Saved blend vs VRM, frame symmetry, exact sampled BVH overlaps, per part pair."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from readback import *
from mathutils.bvhtree import BVHTree
from collections import Counter,defaultdict
x=load()
source=out/(tag+'-jointed.blend')
bpy.ops.wm.open_mainfile(filepath=str(source),use_scripts=False,load_ui=False)
s=bpy.context.scene
rig,=[o for o in s.objects if o.type=='ARMATURE']
assert (s.frame_start,s.frame_end,s.render.fps)==(1,205,24)
objs={o.name:o for o in s.objects if o.type=='MESH'}
assert set(objs)==set(x.bind)

def shell_volumes(mesh):
    # Weld split normals on a copy. Test each edge-connected shell separately.
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
    volumes=[]
    for face in bm.faces:
        if face.tag:continue
        face.tag=True
        stack=[face]
        origin=face.verts[0].co.copy()
        volume=0.
        while stack:
            f=stack.pop()
            for e in f.edges:
                assert e.is_manifold,(mesh.name,'open or non-manifold shell')
                for other in e.link_faces:
                    if not other.tag:
                        other.tag=True
                        stack.append(other)
            a,*rest=[v.co-origin for v in f.verts]
            volume+=sum(a.dot(b.cross(c)) for b,c in zip(rest,rest[1:]))
        volumes.append(volume*1e9/6)
        assert volumes[-1]>=0,(mesh.name,'inward shell (mm^3)',volumes[-1])
    bm.free()
    return volumes

volumes={}
for k,o in objs.items():
    assert len(o.vertex_groups)==1 and o.vertex_groups[0].name==x.nodes[x.bind[k]]['name']
    assert not o.data.shape_keys and not o.hide_render and not o.hide_viewport
    assert all(len(v.groups)==1 and v.groups[0].weight==1 for v in o.data.vertices)
    assert len(o.modifiers)==1 and o.modifiers[0].object==rig
    assert np.max(abs(np.array(o.matrix_world)-np.eye(4)))<1e-7
    v=np.zeros(len(o.data.vertices)*3,'f')
    o.data.vertices.foreach_get('co',v)
    assert set(map(tuple,v.reshape(-1,3)))==set(map(tuple,x.rest[k]))
    blend_volumes=shell_volumes(o.data)
    mesh=bpy.data.meshes.new('VRM '+k)
    mesh.from_pydata(x.rest[k].tolist(),[],x.F[k])
    volumes[k]=shell_volumes(mesh)
    bpy.data.meshes.remove(mesh)
    assert len(blend_volumes)==len(volumes[k]),k
action=rig.animation_data.action
assert not any(fc.data_path.endswith('scale') for layer in action.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves)
doc,get=decode(out/(tag+'-WIP.vrm'))
assert doc['extensions']['VRMC_vrm']['specVersion']=='1.0'
assert not any('targets' in p for m in doc['meshes'] for p in m['primitives'])
if n=='ID1':
    arms={s+k for s in ('left','right') for k in ('Shoulder','UpperArm','LowerArm','Hand')}
    assert arms.issubset(rig.data.bones.keys())
    assert not arms.intersection(x.nodes[i]['name'] for i in x.bind.values())
    assert all((rig.data.bones[k].head_local-rig.data.bones['chest'].head_local).length<.07 for k in arms)
    for part,expected in [('Foot sole',4),('neck tube',4),('chest BCD input',4),('chest output lamp',10)]:
        assert sum(part in k for k in objs)==expected,part
for part,mat in [('neck visor',A),('neck lens',T),('head logo ',D),
                 ('chest output lamp' if n=='ID1' else 'lamp bezel',T)]:
    selected=[k for k in objs if part in k]
    assert selected and all(x.color[k][:3]==palette[mat][:3] for k in selected)
for key, strength in emission.items():
    assert next(m for m in doc['materials'] if m['name']==key)['emissiveFactor']==[c*strength for c in palette[key][:3]]
logos=[k for k in objs if k.startswith('head logo ')]
assert len(logos)==7
for k in logos:
    bm=bmesh.new()
    bm.from_mesh(objs[k].data)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges) and bm.calc_volume(signed=True)>0,k
    bm.free()
logo=np.vstack([x.rest[k] for k in logos])*1000
gap=float(logo[:,1].min()-x.rest['head mark '+number][:,1].max()*1000)
width=float(np.ptp(logo[:,0]))
assert gap>0 and abs(width-60)<.01
motion=json.loads((out/(tag+'-motion.json')).read_text())
assert (motion['fps'],motion['frames'])==(24,205)
anim,=doc['animations']
assert len(anim['channels'])==len(motion['tracks'])
for chan,t in zip(anim['channels'],motion['tracks']):
    target=chan['target']
    assert target['path']==('rotation' if t['rotation'] else 'translation') and x.nodes[target['node']]['name']==t['bone']
    data=get(anim['samplers'][chan['sampler']]['output'])
    flip=[1,-1,-1,1] if t['rotation'] else [-1,1,1]
    assert np.max(abs(np.array(t['data'])-(data*flip).ravel()))<1e-8
C=np.array(x.conversion)
names=list(objs);idx=np.array([x.bind[k] for k in names])
groups={i:[k for k in names if x.bind[k]==i] for i in set(idx)}
rest={i:np.concatenate([x.rest[k] for k in ks]) for i,ks in groups.items()}
def transform(v,m):return (v@np.array(m)[:3,:3].T+m[:3,3])*1000
frames={};err=delta=hold=floorerr=0
def compare(f):
    global err
    s.frame_set(f)
    trans={i:C@m@C.T for i,m in x.mats(f-1).items() if i in groups}
    for i,m in trans.items():
        pb=rig.pose.bones[x.nodes[i]['name']]
        mat=np.array(pb.matrix@pb.bone.matrix_local.inverted())
        err=max(err,float(np.max(abs(m-mat))))
    return trans
for f in range(1,206):
    frames[f]=compare(f)
    if f>103 or 88<=f<=118:
        other=frames[88 if 88<=f<=118 else 206-f]
        for i,m in frames[f].items():
            diff=m-other[i]
            if diff.any():
                d=float(np.linalg.norm(transform(rest[i],diff),axis=1).max())
                if 88<=f<=118:hold=max(hold,d)
                else:delta=max(delta,d)
    if f<=88:
        floorerr=max(floorerr,abs(float(min(transform(rest[i],m)[:,2].min() for i,m in frames[f].items()))))
def bounds(f):
    pts=np.vstack([transform(rest[i],m) for i,m in frames[f].items()])
    return dict(min_z_mm=float(pts[:,2].min()),height_mm=float(np.ptp(pts[:,2])),
                radius_mm=float(np.linalg.norm(pts-[0,0,174.7],axis=1).max()))
poses={f:bounds(f) for f in [1,88,118,205]}
print(poses,err,delta,hold,floorerr,flush=True)
assert err<.00001 and max(delta,hold)<.001 and floorerr<.01
assert all(poses[f]['radius_mm']<=175 for f in [1,205])
assert all(abs(poses[f]['height_mm']-H)<.01 for f in [88,118])


sample=sorted(set(range(1,206,3))|{88,118,205})
def contact(f):
    vs=[transform(x.rest[k],frames[f][x.bind[k]]) for k in names]
    low=np.array([v.min(0) for v in vs])
    high=np.array([v.max(0) for v in vs])
    cand=np.triu(idx[:,None]!=idx[None,:],1)
    for a,b in zip(low.T,high.T):
        cand&=(a[:,None]<=b[None,:])&(b[:,None]>=a[None,:])
    trees={}
    def tree(i):
        if i not in trees:trees[i]=BVHTree.FromPolygons(vs[i].tolist(),x.F[names[i]],all_triangles=True)
        return trees[i]
    pairs={}
    edges=defaultdict(set)
    for i,j in zip(*np.nonzero(cand)):
        count=len(tree(i).overlap(tree(j)))
        if count:
            pairs[names[i]+' | '+names[j]]=count
            edges[idx[i]].add(idx[j]);edges[idx[j]].add(idx[i])
    seen=set()
    def visit(i):
        if i not in seen:
            seen.add(i)
            for j in edges[i]:visit(j)
    visit(x.bind[next(k for k in names if k.startswith('chest '))])
    isolated=sorted(x.nodes[i]['name'] for i in groups if i not in seen)
    # A sleeve with running clearance has no intersecting triangles. Establish
    # additional edges only on a real vertex-to-triangle distance <= 3 mm.
    if isolated:
        near=np.triu(idx[:,None]!=idx[None,:],1)
        for a,b in zip(low.T,high.T):
            near&=(a[:,None]<=b[None,:]+3)&(b[:,None]>=a[None,:]-3)
        candidates=list(zip(*np.nonzero(near)))
        while len(seen)<len(groups):
            before=len(seen)
            for i,j in candidates:
                if (idx[i] in seen)==(idx[j] in seen):continue
                if any(tree(a).find_nearest(v,3.)[0] is not None for a,b in ((i,j),(j,i)) for v in vs[b]):
                    visit(idx[i]);visit(idx[j])
            if before==len(seen):break
    gap=sorted(x.nodes[i]['name'] for i in groups if i not in seen)
    return dict(no_path_within_3mm=gap,part_pairs=len(pairs),triangle_pairs=sum(pairs.values()),by_part=pairs,
                no_surface_path_to_chest=isolated)
checks={}
for f in sample:
    other=88 if 88<=f<=118 else 206-f
    if other in checks and all(np.array_equal(m,frames[other][i]) for i,m in frames[f].items()):
        checks[f]=checks[other]
    else:checks[f]=contact(f)
    if f in (1,43,88):print('sample',f,checks[f]['part_pairs'],checks[f]['triangle_pairs'],checks[f]['no_path_within_3mm'],flush=True)
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
report=dict(model=tag,logo=dict(width_mm=width,number_gap_y_mm=gap,closed_paths=7),sha256={p.name:digest(p) for p in out.iterdir() if p.suffix in ('.json','.vrm','.blend') and p.name!='check.json'},
    shells=dict(closed=sum(map(len,volumes.values())),negative=0,crown_mm3=volumes['head crown'][0]),
    fps=24,frames=205,pose=poses,parts=len(names),bones=len(rig.data.bones),triangles=sum(map(len,x.F.values())),
    single_weight=True,scale_keys=0,shape_keys=0,vrm_vs_blend_matrix_max=err,
    reverse_max_mm=delta,hold_max_mm=hold,floor_error_max_mm=floorerr,
    center_mm=[0,0,174.7],sample_frames=sample,
    note='BVHTree overlap across distinct bones only. Includes pivots, sleeves and mounting surfaces. No surface path can include nested parts or running clearances. No continuous collision or containment test.',
    overlap=checks)
(out/'check.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')


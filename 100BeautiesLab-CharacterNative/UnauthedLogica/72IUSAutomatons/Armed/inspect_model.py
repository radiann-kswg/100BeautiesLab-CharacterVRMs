"""Audit saved geometry, poses, visible blank fields and the matching Normal F1."""
import bpy,bmesh,sys,hashlib,json,numpy as np
from pathlib import Path
from collections import Counter,defaultdict
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
D=Path(bpy.data.filepath).parent
s=bpy.context.scene
quick='quick' in sys.argv
center=np.array(s['core_mm'])
obs=sorted([o for o in s.objects if o.type=='MESH'],key=lambda o:o.name)
labels=[o.name for o in obs]
groups=[o.parent.name for o in obs]
joints={o.name:dict(parent=o.parent.name if o.parent else None,pivot=list(o['pivot_mm']),degrees=list(o['guard_deg'])) for o in s.objects if o.type=='EMPTY'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verts(o):
    v=np.empty(len(o.data.vertices)*3,'f'); o.data.vertices.foreach_get('co',v)
    return v.reshape(-1,3).astype(float)
def faces(o):
    f=np.empty(len(o.data.loop_triangles)*3,'i'); o.data.loop_triangles.foreach_get('vertices',f)
    return f.reshape(-1,3)
def world(a,m):return a@m[:3,:3].T+m[:3,3]
def tree(a,t):return BVHTree.FromPolygons(a.tolist(),t.tolist(),all_triangles=True)
coords=[verts(o) for o in obs]; tri=[faces(o) for o in obs]
report=dict(blend=sha(bpy.data.filepath),unit='mm',triangles=sum(map(len,tri)),meshes=len(obs),joints=joints,issues={},frames=[],core_center=center.tolist())
for o in obs:
    bm=bmesh.new(); bm.from_mesh(o.data)
    bad=sum(not e.is_manifold for e in bm.edges)
    volume=bm.calc_volume(signed=True)
    if bad or volume<=0 or o.modifiers or o.data.shape_keys:report['issues'][o.name]=[bad,volume]
    bm.free()
print('TOPOLOGY',report['triangles'],report['issues'],flush=True)
def joined(xyz):
    t=[];owner=[]; n=0
    for i,(v,f) in enumerate(zip(xyz,tri)):
        t.append(n+f); n+=len(v); owner.extend([i]*len(f))
    return tree(np.vstack(xyz),np.vstack(t)),owner
def blank(xyz):
    model,owner=joined(xyz)
    counts=Counter()
    for d in [(0,1,0),(1,0,0),(0,-1,0),(-1,0,0)]:
        right=np.cross(d,[0,0,1])
        for z in np.arange(3,1450 if D.name.startswith("72IUS6") else 2100,6):
            for x in np.arange(-897 if D.name.startswith("72IUS6") else -717,900 if D.name.startswith("72IUS6") else 720,6):
                p=right*x-np.array(d)*2000+[0,0,z]
                ix=model.ray_cast(p,d)[2]
                if ix is not None:counts[obs[owner[ix]].data.name.split('.')[0]]+=1
    fields=['Tailcoat','Bib','Helmet','Epaulette','Split skirt','Breeches','Boot','Shoe','Sleeve','Forearm','Gauntlet','Gorget','Porcelain apse','Shield','Skirt','Banner','Knee','Glove','Staff']
    return dict(percent=100*sum(counts[k] for k in fields)/sum(counts.values()),fields=fields,counts=counts)
frames=[1,26,47,79,96] if quick else list(range(1,97))
poses={}
for f in frames:
    s.frame_set(f)
    poses[f]={k:np.array(s.objects[k].matrix_world) for k in joints}
report['orthogonality_error']=max(float(np.abs(m[:3,:3].T@m[:3,:3]-np.eye(3)).max()) for pose in poses.values() for m in pose.values())
report['return_error']=max(float(np.abs(poses[1][k]-poses[96][k]).max()) for k in joints)
moving={}
for g in joints:
    inv={f:np.linalg.inv(poses[f][g]) for f in frames}
    for h in joints:
        moving[g,h]=any(np.abs(inv[f]@poses[f][h]-inv[1]@poses[1][h]).max()>.001 for f in frames)
fixed={};hits=defaultdict(list);cache={};gap=1e9
for f in frames:
    if not quick and f>1 and all(np.array_equal(m,poses[f-1][k]) for k,m in poses[f].items()):
        report['frames'].append(dict(report['frames'][-1],frame=f))
        for records in hits.values():
            if records[-1][0]==f-1:records.append([f,*records[-1][1:]])
        continue
    xf=poses[f]; xyz=[world(a,xf[g]) for a,g in zip(coords,groups)]
    low=np.stack([a.min(0) for a in xyz]); high=np.stack([a.max(0) for a in xyz])
    trees={}
    def get(i):
        if i not in trees: trees[i]=tree(xyz[i],tri[i])
        return trees[i]
    if f==1:
        base_xyz=xyz
        report['body_top']=max(hi[2] for hi,g in zip(high,groups) if g!='Organ')
        if not quick:report['plain']=blank(xyz); print('PLAIN',report['plain']['percent'],flush=True)
    dist=np.linalg.norm(np.maximum(0,np.maximum(low-center,center-high)),axis=1)
    for i in np.where(dist<201)[0]:
        r=get(i).find_nearest(center)[3]
        if 'Seat' not in labels[i] and r<gap:gap=r; report['nearest']=[labels[i],r,f]
    pairs=np.stack(np.where(np.triu(np.all(low[:,None,:]<=high[None,:,:],axis=2)&np.all(high[:,None,:]>=low[None,:,:],axis=2),1)),axis=1)
    nh=0; nt=0
    for i,j in pairs:
        g,h=groups[i],groups[j]; active=moving[g,h]
        if not active and f!=1:continue
        key=i,j
        token=(xf[g].tobytes(),xf[h].tobytes())
        if key not in cache or cache[key][0]!=token:
            count=len(get(i).overlap(get(j))); inside=False
            if not count:
                for a,b in ((i,j),(j,i)):
                    if np.all(low[a]>=low[b]) and np.all(high[a]<=high[b]):
                        normals=[]
                        for d in [(1,.357,.188),(-.18,1,.31),(.38,-.299,1)]:
                            normal=get(b).ray_cast(xyz[a][0],d)[1]
                            normals.append(normal is not None and normal.dot(d)>0)
                        if all(normals):inside=True
            cache[key]=(token,count,inside)
        _,count,inside=cache[key]
        if count or inside:
            label=labels[i]+' / '+labels[j]
            if active:hits[label].append([f,count,inside]); nh+=1; nt+=count
            else:fixed[label]=[count,inside]
    report['frames'].append(dict(frame=f,height=high[:,2].max()-low[:,2].min(),floor=low[:,2].min(),pairs=nh,tri_pairs=nt))
report.update(fixed=fixed,moving=hits)
print('MOVING',[(k,len(v)) for k,v in hits.items()],'FIXED',len(fixed),'gap',gap,'frame1',report['frames'][0],flush=True)
model,owner=joined(base_xyz)
path=D.parents[1]/'Normal'/D.name/(D.name+'.blend')
bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
sc=bpy.context.scene;sc.frame_set(1)
core=[o for o in sc.objects if o.type=='MESH']
pts=[]; contact=Counter()
for o in core:
    a=world(verts(o),np.array(o.matrix_world))-[0,0,174.7]
    pts.append(a)
    for i,j in model.overlap(tree(a+center-[0,0,.3],faces(o))):contact[labels[owner[i]]]+=1
points=np.vstack(pts)
report['normal']=dict(source_sha256=sha(path),offset_z=-.3,frame=1,meshes=len(core),diameter=2*np.linalg.norm(points,axis=1).max(),bottom=points[:,2].min(),surface_hits=contact)
print('CORE',report['normal'],flush=True)
(D/('quick.json' if quick else 'inspection.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')


"""Conservative separating-plane gaps at all saved integer frames, in mm."""
from pathlib import Path
import bpy, json, hashlib
import numpy as np
import math
D=Path(bpy.data.filepath).parent
s=bpy.context.scene
s.frame_set(1)
def verts(o):
    v=np.empty(len(o.data.vertices)*3,'f')
    o.data.vertices.foreach_get('co',v)
    m=np.array(o.matrix_world)
    return v.reshape(-1,3)@m[:3,:3].T+m[:3,3]
def hull(points):
    # 2D convex hull preserves extreme projections in this plane.
    def half(seq):
        chain=[]
        for x,y in seq:
            while len(chain)>1:
                a,b=chain[-2]; c,d=chain[-1]
                if (c-a)*(y-b)>(d-b)*(x-a):break
                chain.pop()
            chain.append((x,y))
        return chain[:-1]
    pts=sorted(set(map(tuple,points)))
    return np.array(half(pts)+half(reversed(pts)))
def cloud(fn):
    return np.vstack([verts(o) for o in s.objects if o.type=='MESH' and fn(o.parent.name,o.data.name.split('.')[0])])
arms=cloud(lambda g,n:g.startswith(('Wrist.','Elbow.','Shoulder.')))
skirt=cloud(lambda g,n:g=='Carriage' and n in ('Skirt','Hem','Lead','Piping'))
panel=cloud(lambda g,n:g=='Tabard' and n!='Hanger')
angles=np.radians(np.arange(0,360,2))
axes=np.array([np.cos(angles),np.sin(angles)])
def support(points):return (hull(points)@axes).max(0)
tabard_gap=float(((-hull(panel[:,1:])@axes).min(0)-support(-skirt[:,1:])).max())
obstacles={'arms':support(arms[:,:2]),'skirt':support(skirt[:,:2])}
doors={}
for o in s.objects:
    if o.type=='EMPTY' and o.name.startswith('Door.'):
        co=cloud(lambda g,n:g==o.name)
        doors[o.name]=hull(co[:,:2]-np.array(o.matrix_world)[:2,3])
frames=[]
for f in range(1,97):
    s.frame_set(f)
    gaps={}
    for name,points in doors.items():
        m=np.array(s.objects[name].matrix_world)
        assert abs(m[2,2]-1)<1e-6
        near=((points@m[:2,:2].T+m[:2,3])@axes).min(0)
        gaps[name]={key:float((near-far).max()) for key,far in obstacles.items()}
    frames.append(gaps)
out=dict(blend=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
         tabard_skirt_mm=tabard_gap,door_min_mm={k:min(d[k] for row in frames for d in row.values()) for k in obstacles},
         frames_1_to_96=frames)
print('SEPARATING PLANE GAP',tabard_gap,out['door_min_mm'])
(D/'clearance.json').write_text(json.dumps(out,indent=2))
assert min(tabard_gap,*out['door_min_mm'].values())>0

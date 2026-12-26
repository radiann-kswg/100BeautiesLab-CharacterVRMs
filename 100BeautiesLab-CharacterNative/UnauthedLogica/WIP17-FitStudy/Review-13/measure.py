"""Read only the 13 roughs' static extents. Do not evaluate any project scripts."""
import bpy, json, sys, hashlib
import numpy as np
from pathlib import Path
src,dest=map(Path,sys.argv[sys.argv.index('--')+1:])
digest=lambda:hashlib.sha256(src.read_bytes()).hexdigest()
sha=digest()
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()),use_scripts=False,load_ui=False)
sc=bpy.context.scene
assert abs(sc.unit_settings.scale_length-.001)<1e-8
dg=bpy.context.evaluated_depsgraph_get()
def points(col):
    for obj in col.objects:
        assert obj.type in ('MESH','CURVE')
        ev=obj.evaluated_get(dg)
        mesh=ev.to_mesh()
        try:
            v=np.empty(len(mesh.vertices)*3,np.float32)
            mesh.vertices.foreach_get('co',v)
            m=np.asarray(ev.matrix_world)
            yield v.reshape(-1,3)@m[:3,:3].T+m[:3,3]
        finally:
            ev.to_mesh_clear()
def cloud(key):
    return np.concatenate(list(points(bpy.data.collections[key])))
out={'sha256':sha,'units':{}}
for col in sc.collection.children:
    if not col.name.startswith('IS'):continue
    n=col.name[2:]
    s=cloud(n+' stand');c=cloud(n+' core')
    center=np.array([round(np.median(c[:,0])/1100)*1100,0,-337])
    rec={'host':col['base'],'nominal_mm':col['height_mm'],'top_mm':s[:,2].max(),'bottom_mm':s[:,2].min(),'radius_mm':np.linalg.norm(c-center,axis=1).max(),'body_count':len(bpy.data.collections[n+' stand'].objects),'core_count':len(bpy.data.collections[n+' core'].objects)}
    out['units'][n]=rec
    print('STUDY',n,rec['nominal_mm'],*[round(rec[k],4) for k in ['top_mm','bottom_mm','radius_mm']],rec['body_count'],rec['core_count'])
assert len(out['units'])==13
t=cloud('60 twin')
out['prop_extent_mm']=[np.ptp(cloud('60 gatling')[:,0])]+[np.ptp(t[t[:,1]*side>0,0]) for side in [-1,1]]
print('STUDY props',out['prop_extent_mm'])
assert sha==digest()
# 280 only. Test a higher hover without changing either bar length or the footprint.
# The source bar primitive has 8 mm of end stock past each pivot.
bars={};pods=[]
for obj in bpy.data.collections['280 stand'].objects:
    label=obj.name.split(' ',1)[1].split('.')[0]
    if label in ('Thigh','Strut'):
        mat=np.array(obj.matrix_world,dtype=float)
        mid=mat[:3,3];delta=mat[:3,2]*(obj.dimensions.z/2-8)
        bars.setdefault(label,[]).append((mid-delta,mid+delta))
    if label=='Pod':pods.append(obj.name)
assert len(pods)==len(bars['Thigh'])==len(bars['Strut'])==3
norm=np.linalg.norm
sol=[]
for hip,knee in bars['Thigh']:
    low,foot=min(bars['Strut'],key=lambda p:norm(p[0]-knee))
    assert norm(low-knee)<.001
    a,b=norm(hip-knee),norm(knee-foot)
    end=foot+np.array([0.,0.,16.])
    d=norm(end-hip); axis=(end-hip)/d
    radial=(end-hip)*[1.,1.,0.]
    outward=radial-axis*radial.dot(axis)
    along=(d*d+a*a-b*b)/(2*d)
    assert abs(a-b)<d<a+b and norm(outward)>.01
    mid=hip+axis*along+outward/norm(outward)*np.sqrt(a*a-along*along)
    err=max(abs(norm(mid-hip)-a),abs(norm(end-mid)-b))
    assert err<1e-6
    sol.append(dict(hip_mm=hip.tolist(),old_knee_mm=knee.tolist(),new_knee_mm=mid.tolist(),
                    new_ankle_mm=end.tolist(),length_error_mm=err,knee_shift_mm=norm(knee-mid)))
out['hover280']={'trial':'3 static link chains only, scene coordinates in mm','delta_z_mm':16,'chains':sol}
print('KNEES', [round(r['knee_shift_mm'],3) for r in sol])
result=json.dumps(out,ensure_ascii=False,indent=2,default=float)
with dest.open('x',encoding='utf8') as f:f.write(result+'\n')

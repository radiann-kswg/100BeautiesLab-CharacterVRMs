"""Separate Blender prototype of deployed heels. Input snapshot and VRMs are never edited."""
from pathlib import Path
import sys,bpy,json,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home))
sys.dont_write_bytecode=True
from measure import get
keys,objects,vv,tt,materials,moves,error=get()
heels=[i for i,k in enumerate(keys) if k.startswith('285 Heel ')]
soles=[i for i,k in enumerate(keys) if k.startswith('285 Sole ')]
assert len(heels)==4
# Drive a sidecar trial using the same 301 poses. Sole ends at y=185, 90-deep shoes run on its end face.
# The shoe is always outboard of the foot. Only the last 12 mm of travel is vertical.
def drop(k):
    u=min(max((k-113)/12,0),1)
    return u*u*(3-2*u)
for j in heels:
    v=vv[j]
    center=(v.max(0)+v.min(0))/2
    sign=np.sign(center[1])
    v[:,1]=(v[:,1]-center[1])*.6+230*sign
    v[:,2]-=12
    moves[:,j,1,3]=0
    moves[:,j,2,3]=[12*(1-drop(k)) for k in range(301)]
mins=np.array([v.min(0) for v in vv])
maxs=np.array([v.max(0) for v in vv])
H=(maxs-mins)*.5
C=(maxs+mins)*.5
pairs=set(); contact=set()
for k in range(1201):
    i=k//4;f=k/4-i
    T=moves[i]*(1-f)+moves[min(300,i+1)]*f
    p=np.einsum('ijk,ik->ij',T[:,:3,:3],C)+T[:,:3,3]
    h=np.einsum('ijk,ik->ij',np.abs(T[:,:3,:3]),H)
    # All inspected parts are below 65mm. Nearby moving foot ornaments translate.
    for j in heels:
        for r in np.flatnonzero((h[j]+h-np.abs(p[j]-p)).min(1)>=-.001):
            if j==r:continue
            x,y=sorted((keys[j],keys[r]))
            if min(h[j]+h[r]-abs(p[j]-p[r]))<.002:
                contact.add((x,y));continue
            def tree(q):
                return BVHTree.FromPolygons(vv[q]@T[q,:3,:3].T+T[q,:3,3],tt[q],all_triangles=True)
            if tree(j).overlap(tree(r)):pairs.add((x,y))
    assert min(p[j,2]-h[j,2] for j in heels)>-.001
# Show the four feet, without importing the full animation or modifying the base model.
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.frame_end=601;sc.render.fps=24
sc.unit_settings.system='METRIC'
for j,label in enumerate(keys):
    if not label.startswith(('285 Heel ','285 Sole ','285 Boot ','285 Ankle step ')):continue
    mesh=bpy.data.meshes.new(label)
    mesh.from_pydata((vv[j]*.001).tolist(),[],tt[j].tolist())
    o=bpy.data.objects.new(label,mesh)
    sc.collection.objects.link(o)
    o.color=(.05,.69,.67,1) if j in heels else (.28,.32,.39,1)
    assert np.max(np.abs(moves[:,j,:3,:3]-np.eye(3)))<.0001
    for k in range(601):
        o.location=moves[min(k,600-k),j,:3,3]*.001
        o.keyframe_insert('location',frame=k+1)
    for layer in o.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for val in fc.keyframe_points:val.interpolation='LINEAR'
sc.frame_set(301)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active;sp.overlay.show_overlays=False;sp.shading.color_type='OBJECT'
        sp.region_3d.view_rotation=Vector((.85,-1,.46)).to_track_quat('Z','Y')
        sp.region_3d.view_location=(0,0,.10);sp.region_3d.view_distance=1.8
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type='NONE'
bpy.ops.wm.save_as_mainfile(filepath=str(home/'Study/Heel-WIP.blend'),compress=True)
# Conservative central rectangle from two pairs of front/back pads, taking 20 mm off all bounds.
# Keep the old CoM distribution for sensitivity, flag how far CoM would have to move to change the verdict.
loads=json.loads((home/'loads.json').read_text())
def calc(case):
    x,y,z=case['comMm']
    return round(min(427-abs(x),255-abs(y))-.1*z,3)
report=dict(step=.25,frames=601,motion='piecewise linear matrix interpolation',overlap=sorted(pairs),touch=sorted(contact),
             weightModel='retain original total and CoM as scenario inputs',reserveMm=[calc(c) for c in loads['stability']])
print(report)
(home/'Study/heel.json').write_text(json.dumps(report,indent=2)+'\n','utf8')

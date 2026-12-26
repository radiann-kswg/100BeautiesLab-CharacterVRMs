"""Test a front service route in memory on the static study. Units are mm; +Z up.
No saves to the source, no weapon actuation. Centre of nominal core at the origin.
Usage: blender ... -P sweep.py -- armed.blend new-result.json [forward_mm] [step_deg] [mount_offset_mm] [fixed_lamp_drop_mm]
"""
import sys,bpy,json,hashlib,math
import numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d
from mathutils import Vector
def outline(v):
    pts=[Vector((p[1],-p[2])) for p in v]
    idx=convex_hull_2d(pts)
    return [[round(float(t),2) for t in pts[j]] for j in idx]
def project(pool):
    return {k:outline(v) for k,(v,_,_) in pool.items()
            if v[:,0].min()<=105 and v[:,0].max()>=-105 and v[:,2].max()>=-405}
args=sys.argv[sys.argv.index('--')+1:]
src,dst=map(Path,args[:2])
lead=float(args[2]) if len(args)>2 else 48
step=float(args[3]) if len(args)>3 else 1
# Alternative packaging applied in memory before the motion, never keyed or saved to the source.
seat=float(args[4]) if len(args)>4 else 0.
drop=float(args[5]) if len(args)>5 else 0.
sha=lambda:hashlib.sha256(src.read_bytes()).hexdigest()
digest=sha()
assert digest=='35e12cbf2d0d9297459ff3a995ba3238f8edb65976e56ec1bdd2dcdf1ac8238b'
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()),use_scripts=False,load_ui=False)
dg=bpy.context.evaluated_depsgraph_get()
out=dict(sha256=digest,lead_mm=lead,angle_step_deg=step,mount_offset_mm=seat,fixed_lamp_drop_mm=drop,units={})
def bvh(v,f):return BVHTree.FromPolygons(v.tolist(),f,all_triangles=True)
def group(n,label,mid):
    tag=label.split('.')[0]
    if tag=='Panel':return mid[1]<0
    if n==382 and drop and tag in ('Indicators','Lamp','Cn+4','OVR'):return False
    if n in (181,381):
        if tag in ('Seat','Bolt'):return abs(abs(mid[0])-193)<.2 and mid[1]<-270
        return tag in ('Apron','Chest','Stripe','Input','Keel')
    return tag in ('Rounded head','Chin split','Visor','Brow','Bezel','Glass','Ear','Slot','Chest','Grille','Bridge','Sill','Indicators','Lamp','Cn+4','OVR')
def pose(dist,deg):
    angle=math.radians(deg)
    c=math.cos(angle);s=math.sin(angle)
    rot=np.array([[1,0,0],[0,c,s],[0,-s,c]])
    return rot,hinge-hinge@rot.T+[0,-dist,0]
for ix,n in enumerate((181,381,182,382)):
    z=939 if n in (181,381) else 938
    origin=np.array([(ix-1.5)*1570,0,z])
    hinge=np.array([0,-178-seat,220])
    if n==382 and drop:
        cable=bpy.data.objects['382 End lamps']
        assert abs(cable.data.splines[0].points[-1].co.z-746)<.01
        cable.data.splines[0].points[-1].co.z-=drop
        bpy.context.view_layer.update()
    movers={};fixed={}
    for obj in bpy.data.collections[str(n)].objects:
        ob=obj.evaluated_get(dg);m=ob.to_mesh()
        try:
            v=np.array([ob.matrix_world@p.co for p in m.vertices])-origin
            m.calc_loop_triangles();f=[list(p.vertices) for p in m.loop_triangles]
            key=obj.name.split(' ',1)[1]
            moving=group(n,key,(v.min(0)+v.max(0))/2)
            if moving:v[:,1]-=seat
            if n==382 and drop and key.split('.')[0] in ('Indicators','Cn+4','OVR','Lamp'):
                v[:,2]-=drop
            (movers if moving else fixed)[key]=(v,f,bvh(v,f))
        finally:ob.to_mesh_clear()
    if n==382 and drop:
        # The relocated lamp strip must still meet the power lead.
        assert fixed['Indicators'][2].overlap(fixed['End lamps'][2])
    low=np.array([p.min(0) for p,_,_ in fixed.values()])
    high=np.array([p.max(0) for p,_,_ in fixed.values()])
    names=list(fixed)
    stages=[(float(d),0.) for d in np.linspace(0,lead,int(np.ceil(lead))+1)]
    stages.extend((lead,float(d)) for d in np.linspace(0,90,int(np.ceil(90/step))+1)[1:])
    events={};minimum=[1e4]
    for tick,(dist,deg) in enumerate(stages):
        rot,delta=pose(dist,deg)
        local=-delta@rot
        for name,(v,f,tree) in movers.items():
            val=tree.find_nearest(local)[3]
            if val<minimum[0]:minimum=[val,name,dist,deg]
            p=v@rot.T+delta
            ix2=np.flatnonzero(((high>=p.min(0))&(low<=p.max(0))).all(1))
            if not len(ix2):continue
            mb=bvh(p,f)
            for j in ix2:
                if not mb.overlap(fixed[names[j]][2]):continue
                events.setdefault(name+' / '+names[j],[]).append(tick)
    def summarize(condition):
        return {k:[stages[v[0]],stages[v[-1]],len(v)] for k,v in events.items() if condition(v)}
    initial=summarize(lambda v:v[0]==0)
    new=summarize(lambda v:v[0]>0 or np.any(np.diff(v)>1))
    # With the front fully open, sample the complete tray axis including both ends.
    nearest=(1e4,'',0)
    for pool in (fixed,movers):
        for key,(v,f,tree) in pool.items():
            for j in range(981):
                point=np.array([0,-j*.5,0])
                u=(point-delta)@rot if pool is movers else point
                val=tree.find_nearest(u)[3]
                if val<nearest[0]:nearest=(val,key,j*.5)
    r=out['units'][str(n)]=dict(hinge_relative_mm=hinge.tolist(),moving=list(movers),samples=len(stages),
        initial_contacts=initial,new_or_reappearing=new,closed_core_min=minimum,path_min=nearest,
        open_margin_lower_bound_mm=nearest[0]-175-.25)
    if '--profile' in args:
        sys.dont_write_bytecode=True
        fit=Path(__file__).resolve().parents[1]
        sys.path.insert(0,str(fit.parent/'WIP13'))
        from capture import Capture
        folder=fit/f'Pilot-{n}' if n>=300 else fit.parent/'WIP16/series16'
        cap=Capture(folder/f'7274IS{n}')
        D=cap.mats(0)
        cloud=np.concatenate([v@D[cap.bind[k]][:3,:3].T+D[cap.bind[k]][:3,3] for k,v in cap.V.items()])
        core=cloud[:,[0,2,1]]*[1000,-1000,1000]-[0,0,174.7]
        r['diagram']=dict(fixed=project(fixed),front=project(movers),core=outline(core))
    print(n,len(movers),len(initial),len(new),minimum,nearest,list(new)[:8],flush=True)
assert sha()==digest
with dst.open('x') as f:json.dump(out,f,indent=2)

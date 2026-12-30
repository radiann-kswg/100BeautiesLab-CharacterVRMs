"""Build one armed r02 from the corresponding approved scene (Blender, mm)."""
import sys, math, bmesh
from pathlib import Path
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parents[1])]
from vrm_io import *
from mathutils import Vector
from math import sin,cos,tan,pi
study=ROOT.parent/'WIP17-FitStudy/72IUS-Dock-r01'

def seat_ring(socket):
    # Each face is tangent at a vertex of the fourth parallel of Belly.
    a=math.radians(4*2.94)
    def top(r):return 174.7*(1-1/cos(a))+r*tan(a)-.00025
    profile=[(27,-.55),(39,-.55),(40,.45),(40,top(40)-1),(39,top(39)),(27,top(27)),(26,top(27)-.8),(26,.35)]
    v=[];f=[];n=len(profile)
    for i in range(72):
        t=(i+.5)*pi/36
        for j,(r,z) in enumerate(profile):
            v.append((r*cos(t)/cos(pi/72),r*sin(t)/cos(pi/72),z))
            k=(j+1)%n;b=(i+1)%72*n
            f.append((i*n+j,b+j,b+k,i*n+k))
    me=bpy.data.meshes.new('Seat ring')
    me.from_pydata(v,[],f);me.update();assert not me.validate()
    me.materials.append(bpy.data.materials['Silver'])
    o=bpy.data.objects.new('Dock • Seat ring',me)
    socket.users_collection[0].objects.link(o);o.parent=socket.parent;o.location=socket.location
    me.set_sharp_from_angle(angle=math.radians(26))
    for face in me.polygons:face.use_smooth=True

def clean_wall(sc):
    center=Vector(sc['core_mm'])
    changes={}
    for o in list(sc.objects):
        if o.type!='MESH':continue
        if o.name.startswith('Core.F1.'):
            bpy.data.objects.remove(o,do_unlink=True);continue
        if 'Apse hoop' in o.name:
            assert o.parent.name=='Apse'
            for v in o.data.vertices:
                x,y,z=v.co;r=math.hypot(x,z)
                if r<182:
                    v.co.x*=1+1.35/r;v.co.z*=1+1.35/r
            o.data.update()
            changes[o.name]='inner radius +1.35 mm'
        if 'Bracket.High' in o.name and 'Mount' in o.name:
            m=o.matrix_world.copy()
            n=Vector((138 if '.L' in o.name else -138,-130,-19)).normalized()
            plane=m.inverted()@(center+n*182)
            normal=(m.to_3x3().transposed()@n).normalized()
            bm=bmesh.new();bm.from_mesh(o.data)
            bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],
                plane_co=plane,plane_no=normal,dist=.00001,clear_inner=True)
            edges=[e for e in bm.edges if e.is_boundary]
            assert edges
            bmesh.ops.triangle_fill(bm,edges=edges,use_beauty=True)
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            assert all(e.is_manifold for e in bm.edges)
            bm.to_mesh(o.data);bm.free();o.data.update()
            changes[o.name]='tangent cut at 182 mm'
    return changes

def build(num):
    d,model,p,src=info(num,True);d.mkdir(parents=True,exist_ok=True)
    up=num.startswith('6')
    origin=study/('6264-pair/'+num if up else '8214-pair/candidate/'+num)
    candidate,=origin.glob('*.blend')
    ref=js(origin/'check.json')
    assert sha(candidate)==ref['files'][candidate.name]
    bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    sc=bpy.context.scene;sc.frame_set(1)
    sc.render.threads_mode='FIXED';sc.render.threads=2
    changes={}
    if up:
        changes=clean_wall(sc)
        assert len(changes)==(3 if num=='62256' else 1),changes
        tray=sc.objects['Dock.Tray']
        socket=bpy.data.objects.new('DockSocket',None);tray.users_collection[0].objects.link(socket)
        socket.parent=tray;socket.location=(0,0,-175);socket.empty_display_size=8
        for ob in (tray,sc.objects['Dock.Outer'],sc.objects['Dock.Inner'],sc.objects['Dock.Hatch']):
            for layer in ob.animation_data.action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for fc in bag.fcurves:
                            for key in fc.keyframe_points:key.interpolation='LINEAR'
    else:socket=sc.objects['DockSocket']
    # Relieve the pole. The ring is let into the moving plate by 0.35 mm.
    plate,=[o for o in sc.objects if o.name.endswith(' • Seat')]
    assert plate.parent==socket.parent
    m=plate.matrix_world.copy()
    plate.data.transform(m.inverted()@Matrix.Translation((0,0,-.2))@m)
    seat_ring(socket)
    sc.frame_set(1)
    assert (socket.matrix_world.translation-Vector(sc['core_mm'])+Vector((0,0,175))).length<.001
    assert sc.frame_end==301
    bpy.ops.wm.save_as_mainfile(filepath=str(src),compress=True)
    dump(d/'inspection.json',dict(blend=sha(src),candidate=candidate.relative_to(study).as_posix(),
        candidateSHA256=sha(candidate),commit='198d0425',changed=changes,
        triangles=sum(len(o.data.loop_triangles) for o in sc.objects if o.type=='MESH')),True)
    export(num,True)

if __name__=='__main__':
    num=sys.argv[sys.argv.index('--')+1]
    assert num in HEIGHT
    if num!='8214':
        base=info('8214',True)[0]
        r=js(base/'vrm-check.json')
        assert r['movingPairs']==0 and all(sha(base/k)==v for k,v in r['files'].items())
    build(num)
    from dock_check import verify_armed
    verify_armed(num)

"""Bind R3 closed geometry to each solo armored tray in separate test blends, then check the feed path."""
import sys,bpy,numpy as np,json,hashlib
from mathutils import Vector as V,Matrix as M
from mathutils.bvhtree import BVHTree
from pathlib import Path
home=Path(__file__).resolve().parent
out=home/'Study'
assert bpy.app.background
def openmodel(p):
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    return bpy.context.scene
def check(unit,z):
    ident='7274IS'+unit
    src=home.parent/'Normal-284-285-r3/Models'/ident/(ident+'-R3.blend')
    dest=home.parent/'Armed-284-285-r07'/(ident+'-Armored-WIP.blend')
    sc=openmodel(src);sc.frame_set(205)
    dep=bpy.context.evaluated_depsgraph_get()
    core=[];tris=[];mats=[];colors={}
    for o in sc.objects:
        if o.type!='MESH':continue
        e=o.evaluated_get(dep);m=e.to_mesh();m.calc_loop_triangles()
        colors[o.name]=tuple(m.materials[0].diffuse_color)
        for t in m.loop_triangles:
            tris.append(tuple(int(v)+len(core) for v in t.vertices));mats.append(o.name)
        core.extend([e.matrix_world@v.co-V((0,0,174.7)) for v in m.vertices])
        e.to_mesh_clear()
    radius=max(v.length for v in core)
    assert radius<175
    sc=openmodel(dest);sc.frame_set(1)
    rig,=[o for o in sc.objects if o.type=='ARMATURE']
    objects=list(sc.objects)
    trees={};ranges={};static={}
    for o in objects:
        if o.type!='MESH':continue
        joint=o.vertex_groups[0].name
        if joint=='Core':
            bpy.data.objects.remove(o,do_unlink=True);continue
        ranges[o.name]=json.loads(o['parts'])
        m=o.data
        trees[o.name]=(joint,BVHTree.FromPolygons([v.co*1000 for v in m.vertices],[p.vertices[:] for p in m.polygons],all_triangles=True))
    center=V((0,40,z))
    closed=BVHTree.FromPolygons(core,tris,all_triangles=True)
    mesh=bpy.data.meshes.new('Folded R3')
    mesh.from_pydata([(v+center)*.001 for v in core],[],tris);mesh.update()
    obj=bpy.data.objects.new('Folded R3',mesh)
    sc.collection.objects.link(obj)
    slots={}
    for name,color in colors.items():
        if color not in slots:
            mat=bpy.data.materials.new('R3 '+name);mat.diffuse_color=color
            slots[color]=len(mesh.materials);mesh.materials.append(mat)
    for poly,mat in zip(mesh.polygons,mats):poly.material_index=slots[colors[mat]]
    obj.vertex_groups.new(name='Core').add(range(len(core)),1,'REPLACE')
    obj.modifiers.new('FollowTray','ARMATURE').object=rig
    nearest={};tests=0;cross={};tested=set()
    for tick in range(817):
        sc.frame_set(1+tick//4,subframe=(tick%4)*.25)
        D={}
        for bone in rig.pose.bones:
            mat=bone.matrix@bone.bone.matrix_local.inverted()
            mat.translation*=1000
            D[bone.name]=mat
        origin=D['Core']@center
        for name,(bone,tree) in trees.items():
            inv=D[bone].inverted()
            q=inv@origin
            pt,norm,index,dist=tree.find_nearest(q)
            key=next(a for a,s,c in ranges[name] if s<=index<s+c)
            tests+=1
            if key not in nearest or dist<nearest[key][0]:nearest[key]=[dist,tick/4+1]
            if dist>radius+.005:continue
            tr=inv@D['Core']
            token=(name,tuple(round(x,4) for row in tr for x in row))
            if token in tested:continue
            tested.add(token)
            bary=BVHTree.FromPolygons([tr@(v+center) for v in core],tris,all_triangles=True)
            if tree.overlap(bary):cross.setdefault(key,[]).append(1+tick/4)
    sc.frame_set(88)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ident+'-Transfer.blend')),compress=True)
    top=sorted([[round(t-radius,5),name,k] for name,(t,k) in nearest.items()])[:10]
    print(ident,radius,top[:4],list(cross)[:5],flush=True)
    return dict(inputs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [src,dest]},radius=radius,poses=817,
      sphereQueries=tests,uniqueFinePoses=len(tested),hitsAtUniqueTransforms=cross,closestMarginsMm=top)
report={k:check(k,z) for k,z in [('284',900),('285',990)]}
(out/'transfer.json').write_text(json.dumps(report,indent=2)+'\n','utf8')

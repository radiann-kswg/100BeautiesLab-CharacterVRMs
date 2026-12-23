"""Record the two read-only Alice comparison rigs from the merged Blender files."""
import bpy,sys,json,numpy as np
from pathlib import Path
out=Path.cwd()
study=Path(sys.argv[sys.argv.index('--')+1]).resolve()
def datafile(tag,links,V,F,bones,M,colors):
    print(tag,len(links),len(bones),flush=True)
    np.savez(out/(tag+'.npz'),links=json.dumps(links),bones=bones,motion=M,colors=json.dumps(colors),**{'v'+k:v for k,v in V.items()},**{'f'+k:v for k,v in F.items()})
def native_model(tag,path):
    bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
    s=bpy.context.scene
    arm=next(x for x in s.objects if x.type=='ARMATURE')
    assert s.frame_start==1 and s.frame_end==205 and s.render.fps==24
    b=list(arm.pose.bones.keys())
    v={};F={};B={};colors={}
    for o in s.objects:
        if o.type!='MESH' or o.hide_render:continue
        k=o.name
        assert len(o.vertex_groups)==1 and not o.data.shape_keys
        B[k]=o.vertex_groups[0].name
        m=o.data;m.calc_loop_triangles();W=np.array(o.matrix_world)
        v[k]=np.array([p.co[:] for p in m.vertices])@W[:3,:3].T+W[:3,3]
        F[k]=np.array([p.vertices[:] for p in m.loop_triangles])
        colors[k]=tuple(o.active_material.diffuse_color) if o.active_material else (.65,.68,.70,1)
    inv=np.linalg.inv(np.array([p.bone.matrix_local for p in arm.pose.bones]))
    mats=[]
    for f in range(1,206):
        s.frame_set(f)
        M=np.array([p.matrix for p in arm.pose.bones])@inv
        mats.append(M)
        if f in (1,10,42,88,205):
            dg=bpy.context.evaluated_depsgraph_get()
            err=0
            for k in B:
                o=s.objects[k].evaluated_get(dg);mesh=o.to_mesh();W=np.array(o.matrix_world)
                p=np.empty(len(mesh.vertices)*3,dtype='f');mesh.vertices.foreach_get('co',p)
                a=p.reshape(-1,3)@W[:3,:3].T+W[:3,3]
                h=M[b.index(B[k])]
                err=max(err,np.abs(a-(v[k]@h[:3,:3].T+h[:3,3])).max())
                o.to_mesh_clear()
            assert err<.000002,err
    datafile(tag,B,v,F,b,np.stack(mats),colors)
native_model('base',study/'retime/7274IS181-WIP-retimed.blend')
native_model('v1',study/'coverless/7274IS181-WIP-coverless-v1.blend')

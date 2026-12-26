import bpy,sys,os,math,shutil,glob
from mathutils import Vector
out=sys.argv[sys.argv.index('--')+1]; files=sys.argv[sys.argv.index('--')+2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
for f in files:
    f=f.replace('\\','/');form,u=f.split('/')[-3:-1]
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    t=out+'/_%s%s.glb'%(u,form);shutil.copyfile(f,t);bpy.ops.import_scene.gltf(filepath=t);os.remove(t)
    for a in bpy.data.objects:
        if a.animation_data:
            a.animation_data.action=None
            for tr in a.animation_data.nla_tracks: tr.mute=True
        if a.type=='ARMATURE':
            for b in a.pose.bones: b.location=(0,0,0);b.rotation_quaternion=(1,0,0,0);b.rotation_euler=(0,0,0);b.scale=(1,1,1)
    s=bpy.context.scene;bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();P=[]
    for o in bpy.data.objects:
        if o.type=='MESH' and o.name[:3]!='Ico' and o.users_collection and o.visible_get():
            e=o.evaluated_get(dg);P+=[e.matrix_world@Vector(c) for c in e.bound_box]
    lo=Vector(map(min,zip(*P)));hi=Vector(map(max,zip(*P)));c=(lo+hi)/2;r=max((p-c).length for p in P)
    d=Vector((math.sin(math.radians(32)),-math.cos(math.radians(32)),.28)).normalized()
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));s.collection.objects.link(cam);cam.data.type='ORTHO';cam.location=c+d*r*4;cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();cam.data.clip_end=r*10
    bpy.context.view_layer.update();inv=cam.matrix_world.inverted();Q=[inv@p for p in P]
    x=[q.x for q in Q];y=[q.y for q in Q];cam.location+=cam.matrix_world.to_3x3()@Vector(((min(x)+max(x))/2,(min(y)+max(y))/2,0));cam.data.ortho_scale=max(max(x)-min(x),max(y)-min(y))*1.04;s.camera=cam
    for az,el,e in((60,45,3.2),(-50,25,1.4),(180,40,2)):
        l=bpy.data.objects.new('l',bpy.data.lights.new('l','SUN'));l.data.energy=e;l.data.angle=.2;s.collection.objects.link(l)
        v=Vector((math.sin(math.radians(az)),-math.cos(math.radians(az)),math.tan(math.radians(el))));l.rotation_euler=v.to_track_quat('Z','Y').to_euler()
    if not s.world: s.world=bpy.data.worlds.new('w')
    s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.75,.8,.86,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.7
    s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=24;s.render.film_transparent=True;s.view_settings.view_transform='AgX'
    s.render.resolution_x=s.render.resolution_y=560;s.render.image_settings.file_format='WEBP';s.render.image_settings.color_mode='RGBA';s.render.image_settings.quality=86
    s.render.filepath='%s/%s-%s.webp'%(out,u.replace('7274IS','').replace('755IU-',''),form.lower());bpy.ops.render.render(write_still=True);print('SHOT',u,form,[round(v,2) for v in hi-lo],flush=True)

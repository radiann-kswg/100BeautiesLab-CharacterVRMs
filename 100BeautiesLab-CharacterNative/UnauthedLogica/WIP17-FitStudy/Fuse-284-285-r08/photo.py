"""Orthographic Cycles stills from the authored .blend action. Requires an OptiX GPU."""
from pathlib import Path
from mathutils import Vector
import bpy,sys
home=Path(__file__).resolve().parent
assert bpy.app.background
bpy.ops.wm.open_mainfile(filepath=str(home/'7274IS284-285-FuseR08-WIP.blend'),load_ui=False,use_scripts=False)
sc=bpy.context.scene
pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX'
pref.refresh_devices()
for d in pref.devices:d.use=d.type=='OPTIX'
selected=[d.name for d in pref.devices if d.use]
assert selected
print('OPTIX ONLY',selected,flush=True)
sc.render.engine='CYCLES'
sc.cycles.device='GPU'
sc.cycles.samples=12
sc.cycles.use_denoising=True
sc.cycles.max_bounces=4
sc.render.image_settings.file_format='PNG'
sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Studio')
sc.world.color=(.3,.38,.5)
def point(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
for energy,size,loc,color in [(405,3.5,(2.8,-3.5,4.6),(1,.89,.78)),(175,4,(-3,-2.2,2.6),(.63,.79,1)),(560,2,(-1,2.2,4),(.73,.94,1))]:
    lamp=bpy.data.lights.new('Softbox','AREA')
    lamp.energy=energy;lamp.shape='DISK';lamp.size=size;lamp.color=color
    obj=bpy.data.objects.new('Light',lamp)
    sc.collection.objects.link(obj);obj.location=loc;point(obj,(0,0,1.1))
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.001))
stage=bpy.data.materials.new('Floor')
stage.diffuse_color=(.078,.114,.16,1)
bpy.context.object.data.materials.append(stage)
cam=bpy.data.objects.new('Portrait',bpy.data.cameras.new('Orthographic'))
sc.collection.objects.link(cam);sc.camera=cam
cam.data.type='ORTHO'
for frame,angle,target,w,h,width,tag in [
    (301,(2.8,-8.5,2.5),(0,0,1.14),1050,1200,2.91,'joined'),
    (301,(2.3,-9,1.25),(0,-.05,2.107),1250,900,1.05,'helm'),
    (301,(0,-9,.4),(0,0,1.21),1024,1280,2.82,'front'),
    (1,(1.4,-8.5,2.1),(-.935,0,.76),1360,850,3.65,'paired'),
    (119,(-3.7,-8,2.5),(0,0,1.46),840,1200,3.54,'clear'),
    (301,(-4.5,7,2.9),(0,.05,1.10),900,1050,2.92,'rear'),
    (301,(0,-8,0),(-.55,-.19,1.93),860,470,.355,'serial'),
    (301,(0,-8,0),(.55,-.19,1.93),860,470,.355,'maker'),
    (301,(0,-8,.14),(0,-.29,1.4685),700,700,.48,'matrix')]:
    sc.frame_set(frame)
    cam.location=Vector(target)+Vector(angle)
    point(cam,target)
    cam.data.ortho_scale=width
    sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.render.filepath=str(home/(tag+'.png'))
    bpy.ops.render.render(write_still=True)
    print('CAPTURED',tag,flush=True)

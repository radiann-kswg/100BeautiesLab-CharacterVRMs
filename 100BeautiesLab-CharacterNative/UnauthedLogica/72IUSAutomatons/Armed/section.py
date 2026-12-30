"""One temporary cutaway for checking the fit. Never save either scene."""
import bpy,bmesh
from mathutils import Vector as V, Matrix as M
from pathlib import Path
D=Path(bpy.data.filepath).parent
exec((D.parent/'studio.py').read_text('utf8'))
s=bpy.context.scene; gpu(s); s.frame_set(1)
guard=D.name.endswith('14')
p=V(s['core_mm'])
# Remove the near half of the casing on the in-memory inspection copy.
for o in list(s.objects):
    if o.type!='MESH':continue
    if o.parent.name not in (['Apse','Organ','Coattails','Waist'] if guard else ['Carriage','Wheel.LF','Wheel.LB','Waist','Apse']):
        o.hide_render=True
        continue
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=p,plane_no=(-1,0,0),clear_outer=True,dist=.0001)
    bm.transform(o.matrix_world.inverted()); bm.to_mesh(o.data); bm.free()
path=D.parents[1]/'Normal'/D.name/(D.name+'.blend')
with bpy.data.libraries.load(str(path),link=False) as (src,dst):
    dst.scenes=src.scenes
src_scene=dst.scenes[0]; bpy.context.window.scene=src_scene
src_scene.frame_set(1); bpy.context.view_layer.update()
bounds=[]
count=0
for o in src_scene.objects:
    if o.type!='MESH':continue
    copy=bpy.data.objects.new('F1 '+o.name,o.data); s.collection.objects.link(copy)
    copy.matrix_world=M.Translation(p-V((0,0,175)))@o.matrix_world
    bounds.extend([(copy.matrix_world@v.co-p).z for v in copy.data.vertices])
    count+=1
bpy.context.window.scene=s
print('Normal F1 meshes',count,min(bounds),max(bounds))
assert abs(min(bounds)+175)<.001 and 173<max(bounds)<175
s.render.resolution_x=s.render.resolution_y=1000
view(s,72,8,p.z,660 if guard or D.name.startswith('72IUS6') else 835)
s.camera.location.y+=p.y
s.render.filepath=str(D/'core-fit.png')
bpy.ops.render.render(write_still=True)


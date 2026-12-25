"""Load back the model, check each plate, and test a GLB Boolean on a fresh coupon."""
import bpy, bmesh,json
from mathutils import Vector as V
from pathlib import Path
here=Path(__file__).resolve().parent
out={}
def check(me,shells=1):
    bm=bmesh.new();bm.from_mesh(me)
    assert all(e.is_contiguous and e.is_manifold for e in bm.edges)
    assert all(v.is_manifold for v in bm.verts)
    assert len(bm.verts)-len(bm.edges)+len(bm.faces)==2*shells
    assert bm.calc_volume(signed=True)>0
    assert min(f.calc_area() for f in bm.faces)>0
    vol=bm.calc_volume()
    bm.free()
    return vol
def load(name):
    bpy.ops.wm.open_mainfile(filepath=str(here/name),load_ui=False,use_scripts=False)
load('WIP17-mark-proof.blend')
plates=[o for o in bpy.data.objects if 'plate_face_mm' in o]
assert len(plates)==8
report={}
for o in plates:
    check(o.data)
    if not o['mark_width_mm']:continue
    floor=[p for p in o.data.polygons if p.material_index==1 and p.center.z>70]
    assert all(abs(f.center.y+11.4)<.001 and f.normal.y<-.9999 for f in floor)
    width=max(o.data.vertices[i].co.x for f in floor for i in f.vertices)-min(o.data.vertices[i].co.x for f in floor for i in f.vertices)
    assert abs(width-118)<.002
    report[o.name[:3]]=round(sum(f.area for f in floor),2)
assert len(report)==4 and len(set(report.values()))==1
out['manifold_plates']=len(plates)
out['mark_floor_mm2']=report
load('LR-stamp-tool.blend')
curve,=[o for o in bpy.data.objects if o.type=='CURVE']
assert len(curve.data.splines)==7 and all(s.use_cyclic_u for s in curve.data.splines)
assert sum(len(s.bezier_points) for s in curve.data.splines)==79
curve.hide_set(False)
bpy.context.view_layer.update()
me=curve.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
out['bezier_area_mm2']=round(sum(f.area for f in me.polygons)*1e6,3)
obj,=[o for o in bpy.data.objects if o.type=='MESH']
v=check(obj.data,7)
out['tool_area_mm2']=round(v*1e9/1.2,3)
assert abs(out['tool_area_mm2']/out['bezier_area_mm2']-1)<.003
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(here/'LR-stamp-tool.glb'),merge_vertices=True)
tool,=[o for o in bpy.data.objects if o.type=='MESH']
# glTF splits vertices at normal seams. Weld only equal positions.
bm=bmesh.new();bm.from_mesh(tool.data)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-8)
bm.to_mesh(tool.data);bm.free()
assert abs(check(tool.data,7)/v-1)<.0001
assert (tool.dimensions-V((.1,.0012,.08191282))).length<1.e-6
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,.004,0))
panel=bpy.context.object
panel.dimensions=(.13,.008,.11)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
m=panel.modifiers.new('Stamp','BOOLEAN')
m.operation='DIFFERENCE';m.solver='EXACT';m.object=tool
bpy.ops.object.modifier_apply(modifier=m.name)
cut=check(panel.data)
out['coupon_removed_mm3']=round((.13*.008*.11-cut)*1.e9,3)
assert abs(out['coupon_removed_mm3']/(v*1.e9/2)-1)<.001
out['GLB_stamp_boolean']='pass'
print(out)
(here/'readback.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')

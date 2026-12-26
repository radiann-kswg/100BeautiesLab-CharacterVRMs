# Blender 5.3: outline the author's exact PenchantManufacture numeral-zero face.
import bpy,json,sys
from pathlib import Path
font,out=sys.argv[-2:]
f=bpy.data.fonts.load(font)
layouts={}
for n in '05 06 14 93 124 225 280 20 27 30 112 273'.split():
    for label in (n,'АМ-ЛГ 7274ИС'+n,'72','74'):
        d=bpy.data.curves.new('Mark','FONT')
        d.font=f;d.body=label;d.resolution_u=4;d.size=100
        ob=bpy.data.objects.new('Mark',d);bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        me=ob.to_mesh()
        me.calc_loop_triangles()
        layouts[label]=[[list(me.vertices[i].co[:2]) for i in t.vertices] for t in me.loop_triangles]
        ob.to_mesh_clear()
        bpy.data.objects.remove(ob,do_unlink=True)
Path(out).write_text(json.dumps(layouts))

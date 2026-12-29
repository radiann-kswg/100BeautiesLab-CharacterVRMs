"""blender -b --factory-startup -P tri.py -- 240 ...   三角形を部品名ごと（コアの部品は別）に数える"""
import bpy, sys, collections, pathlib
H=pathlib.Path(__file__).resolve().parent
for U in sys.argv[sys.argv.index("--")+1:]:
    bpy.ops.wm.open_mainfile(filepath=str(H/f"rig-{U}.blend")); T=collections.Counter(); core=0; dg=bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.objects:
        if o.type!="MESH" or not o.parent: continue
        m=o.data
        for p in m.polygons:
            t=len(p.vertices)-2; k=m.materials[p.material_index].name if m.materials else "-"
            if "Core" in o.name and "sill" not in o.name and "tray" not in o.name: core+=t
            else: T[k]+=t
    print("TRI",U,"body",sum(T.values()),"core",core,T.most_common(6))

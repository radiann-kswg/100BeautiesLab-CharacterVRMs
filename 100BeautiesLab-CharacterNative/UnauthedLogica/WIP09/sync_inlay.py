"""Update the editable original with just the split panels. Never run on a live Blender session."""
from pathlib import Path
import sys,json,hashlib,bpy
assert bpy.app.background
sys.path.insert(0,str(Path(__file__).parent))
from capture import Capture
def sync(root):
    name=root.name
    dst=root/(name+'-WIP.blend')
    bpy.ops.wm.open_mainfile(filepath=str((Path('BeforeCrown')/dst).resolve()),use_scripts=False)
    s=bpy.context.scene
    bpy.context.preferences.filepaths.save_version=0
    take=Capture(root)
    info=json.loads((root/'audit.json').read_text(encoding='utf8'))
    if 'Armored' in name:
        std=root.parent.parent/name.split('-')[0]
        info['source_sha256']=hashlib.sha256((std/(std.name+'-WIP.blend')).read_bytes()).hexdigest()
        (root/'audit.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
    to_update=list(info['inlay'].values())
    if info.get('type_badge'):to_update.append(info['type_badge'])
    for k in to_update+list(info['inlay']):
        host=info['inlay'].get(k,k)
        ref=s.objects[host]
        key=ref.vertex_groups[0].name
        assert take.nodes[take.bind[k]]['name']==key
        if k==host:o=ref;mat=ref.data.materials[0]
        else:
            o=ref.copy()
            o.name=k
            s.collection.objects.link(o)
            mat=bpy.data.materials.get('Burnt umber')
            if mat is None:
                mat=bpy.data.materials.new('Burnt umber')
                mat.diffuse_color=take.color[k];mat.use_nodes=True
                mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=take.color[k]
                mat.metallic=.1;mat.roughness=.6
            o['InlayHost']=host
        mesh=bpy.data.meshes.new(k)
        mesh.from_pydata(take.rest[k].tolist(),[],take.F[k]);mesh.update()
        mesh.materials.append(mat);o.data=mesh
        if key not in o.vertex_groups:o.vertex_groups.new(name=key)
        o.vertex_groups[key].add(range(len(mesh.vertices)),1.0,'REPLACE')
        if 'mantle' in k or 'belt' in k:
            for poly in mesh.polygons:poly.use_smooth=True
            mesh.set_sharp_from_angle(angle=.4014)
    assert set(take.bind)=={o.name for o in s.objects if o.type=='MESH'}
    s['Engraving']='LustrousTechnica Instrument / PenchantManufacture. Armed exterior has serial and type only. Maker on removable core.'
    s['Source VRM SHA256']=take.source
    bpy.ops.wm.save_as_mainfile(filepath=str(dst.resolve()),compress=True)
    print('INLAY',name,len(to_update),len(take.bind),flush=True)
for num in sys.argv[sys.argv.index('--')+1:]:
    n='7274IS'+num
    sync(Path('series09')/n)
    sync(Path('series09/Armored')/(n+'-Armored'))
    if num=='181':sync(Path('ArmStudy')/n)

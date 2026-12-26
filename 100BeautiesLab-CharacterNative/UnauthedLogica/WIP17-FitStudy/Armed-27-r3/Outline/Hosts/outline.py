"""Blender 5.3, local shape variants from Paired. Coordinates are glTF millimetres."""
from pathlib import Path
import json, shutil, sys
import bpy, bmesh
import numpy as np

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
r3 = here.parents[1]
sys.path.insert(0, str(r3/'Paired'))
from paired import Mill, File, digest, tag, tris, extents
import seats

dest = Path('.cache/wip17/detail27/hostshape').resolve()


def profile(m, bone, finish, label, side, yz, xmin, xmax, bevel):
    """A solid side profile, with true edge bevels, mirrored about the spine."""
    mesh = bmesh.new()
    def shape(x,y,z):
        if bone.endswith('Front'):
            x-=max(y-1340,0)*.47
            run=max(z-150,0)
            x-=(x-379)*.36*min(1,run/192)
            y-=(.33 if label=='front stay' else .135)*run
            z+=.30*run
        elif bone.endswith('Back'):
            x-=max(1330-y,0)*.45
            z=-95+(z+95)*.74
        return x*side,y,z
    loops = [[mesh.verts.new(shape(x,y,z)) for z,y in yz] for x in [xmin,xmax]]
    for loop in loops:
        mesh.faces.new(loop)
    for i in range(len(yz)):
        a,b = loops
        mesh.faces.new((a[i-1],a[i],b[i],b[i-1]))
    bmesh.ops.recalc_face_normals(mesh, faces=list(mesh.faces))
    bmesh.ops.bevel(mesh, geom=list(mesh.edges), offset=bevel, segments=1,
                    affect='EDGES', clamp_overlap=True)
    bmesh.ops.triangulate(mesh, faces=list(mesh.faces))
    mesh.verts.index_update()
    assert all(edge.is_manifold for edge in mesh.edges)
    m.put(bone, finish, label, [list(v.co) for v in mesh.verts],
          [[v.index for v in f.verts] for f in mesh.faces])
    mesh.free()


def gate(m):
    # A horizontal sill, a four-channel rear comb and an open notch over
    # the existing stamped panel on the outside. Keep both handle uprights.
    bone = 'chest'
    for s in [-1,1]:
        def rail(finish, label, p, lo, hi, r):
            profile(m, bone, finish, label, s, p, lo, hi, r)
        rail('Ivory','header',[(123,1314),(218,1314),(242,1336),(242,1382),
             (223,1394),(148,1394),(123,1373)],298,634,4)
        rail('Graphite','strobe lip',[(231,1341),(249,1341),(253,1348),
             (253,1365),(246,1372),(231,1372)],309,624,2)
        rail('Logic','shut line',[(247,1349),(256,1349),(256,1359),(247,1359)],324,609,1.5)
        # The U-shaped guard around the serial is open along its lower edge.
        rail('Ivory','open stamp saddle',[(-243,1201),(-196,1154),(-133,1154),
             (-133,1302),(118,1302),(118,1154),(186,1154),(227,1201),
             (227,1382),(191,1400),(-195,1400),(-243,1376)],526,557,5)
        # An actual through-window beyond the chest. The upper and lower
        # rails remain distinct when the forearm passes in front.
        rail('Graphite','upper return',[(-291,1380),(-241,1330),(197,1330),
             (219,1352),(219,1383),(192,1400),(-249,1400)],545,637,4)
        rail('Ivory','outer jamb',[(143,1104),(193,1104),(224,1135),
             (224,1331),(141,1331)],608,636,3)
        rail('Graphite','sill',[(142,1102),(194,1102),(222,1130),(200,1147),
             (144,1147)],513,620,3)
        # Lower opening sits behind the upper arm and above the folded foot.
        rail('Ivory','low jamb',[(-244,795),(-194,779),(-143,816),
             (-143,1071),(-206,1092),(-244,1046)],371,423,4)
        rail('Graphite','low sill',[(-218,777),(-172,777),(-148,805),
             (-154,821),(-216,821)],228,408,3)
        rail('Logic','low key',[(-219,783),(-202,783),(-202,811),(-219,811)],340,400,2)
        rail('Ivory','aft support',[(-411,1285),(-373,1247),(-286,1247),
             (-201,1324),(-201,1388),(-352,1388),(-411,1346)],298,554,5)
        for j in range(4):
            x=295+65*j
            rail('Graphite','input channel '+str(j+1),
                 [(-550,1231),(-472,1208),(-213,1290),(-121,1318),
                  (-121,1389),(-479,1389),(-550,1339)],x,x+54,4)
            rail('Ivory','channel cover '+str(j+1),
                 [(-520,1349),(-483,1373),(-175,1373),(-175,1398),
                  (-492,1398),(-520,1377)],x+8,x+46,3)
            rail('Graphite','fore return '+str(j+1),
                 [(131,1378),(220,1378),(212,1400),(153,1400)],x,x+54,3)


def split(m):
    # Two teeth reach forward on the short, front pivot. Two heel pieces
    # return down the long rear pivot. Keep the open Y and the heater exposed.
    for s,side in [(1,'L'),(-1,'R')]:
        front='Fork'+side+'Front'
        rear='Fork'+side+'Back'
        def rail(bone,finish,label,p,lo,hi,r=3):
            profile(m,bone,finish,label,s,p,lo,hi,r)
        rail(front,'Ivory','front heel',
             [(94,1313),(131,1272),(192,1301),(241,1373),(194,1387),(113,1356)],352,405)
        rail(front,'Graphite','front stay',
             [(141,1287),(169,1273),(318,1349),(391,1457),(340,1413),
              (216,1365)],362,398)
        # Aperture between the two arms stays open in side view.
        for j in range(2):
            x=344+j*56
            rail(front,'Ivory','split upper '+str(j+1),
                 [(180,1341),(244,1346),(367,1394),(414,1461),
                  (389,1471),(237,1413)],x,x+38)
            rail(front,'Graphite','ridge '+str(j+1),
                 [(227,1392),(281,1405),(427,1467),(410,1483),(287,1443),
                  (244,1425)],x+5,x+33)
        rail(rear,'Ivory','rear heel',
             [(-96,1346),(-143,1286),(-231,1259),(-274,1289),(-150,1388)],515,574)
        for j in range(2):
            x=512+j*50
            rail(rear,'Graphite','split heel '+str(j+1),
                 [(-133,1331),(-187,1266),(-350,1194),(-303,1260),
                  (-189,1328),(-144,1354)],x,x+35)
            rail(rear,'Ivory','heel rib '+str(j+1),
                 [(-184,1316),(-320,1239),(-278,1295),(-206,1333)],x+5,x+30)
        rail(rear,'Logic','return band',
             [(-184,1263),(-209,1254),(-234,1286),(-223,1301)],510,600,2)


def packet(n):
    return next((r3/'Paired'/tag(n)).glob('*.vrm'))


def blend(n,m,folder):
    source=next((r3/'Blender/Paired'/tag(n)).glob('*.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    rig, = [o for o in bpy.data.objects if o.type=='ARMATURE']
    coll=bpy.data.collections.new('Outline')
    bpy.context.scene.collection.children.link(coll)
    before=len(bpy.data.objects)
    for (bone,finish),rows in m.rows.items():
        assert bone in rig.data.bones
        for label,v,f in rows:
            mesh=bpy.data.meshes.new(label)
            mesh.from_pydata((v[:,[0,2,1]]*[.001,-.001,.001]).tolist(),[],f.tolist())
            assert not mesh.validate()
            mesh.update()
            mesh.materials.append(bpy.data.materials[finish])
            obj=bpy.data.objects.new(bone+' '+label,mesh)
            coll.objects.link(obj)
            obj.vertex_groups.new(name=bone).add(list(range(len(v))),1.,'REPLACE')
            obj.modifiers.new('Armature','ARMATURE').object=rig
    expected=len(bpy.data.objects)
    path=folder/source.name
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    coll=bpy.data.collections['Outline']
    assert len(bpy.data.objects)==expected and len(coll.objects)==expected-before
    assert all(o.modifiers[0].object and len(o.vertex_groups)==1 for o in coll.objects)
    return dict(source=digest(source),result=digest(path),added=expected-before)


def make(n):
    folder=dest/tag(n)
    folder.mkdir(parents=True,exist_ok=True)
    source=packet(n)
    model=File(source)
    m=Mill()
    (gate if n=='LE2' else split)(m)
    additions=m.export(model)
    path=folder/source.name
    model.write(path)
    old,new=File(source),File(path)
    assert new.bin[:len(old.bin)]==old.bin
    assert new.nodes[:len(old.nodes)]==old.nodes
    for k in ('animations','skins','materials','extensions','images','textures'):
        assert new.doc.get(k)==old.doc.get(k),k
    assert tris(new)<=250000
    assert np.allclose(extents(new),extents(old),rtol=0,atol=.002)
    motions={}
    for p in source.parent.glob('*-Armored-*.json'):
        shutil.copyfile(p,folder/p.name)
        assert digest(p)==digest(folder/p.name)
        motions[p.name]=digest(p)
    assert len(motions)==4
    details=dict(unit=tag(n),source=digest(source),result=digest(path),before=tris(old),
                 triangles=tris(new),materials=len(new.doc['materials']),
                 bounds_mm=extents(new).round(3).tolist(),motions=motions,
                 assemblies=additions,blender=blend(n,m,folder))
    (folder/'details.json').write_text(json.dumps(details,indent=2)+'\n',encoding='utf8',newline='\n')
    print(n,tris(new),details['blender']['added'],flush=True)
    seats.packet=packet
    seats.scratch=dest
    assert not seats.run(n)


if __name__=='__main__':
    for unit in ('LE2','LR1'):
        make(unit)

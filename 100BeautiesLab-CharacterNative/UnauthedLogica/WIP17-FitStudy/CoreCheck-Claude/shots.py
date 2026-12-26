"""core.py の npz を Blender (EEVEE, GPU) で描く。 blender -b --factory-startup -P shots.py -- <出力先> <機番...>"""
import bpy, sys, numpy as np
from pathlib import Path
from math import radians, sin, cos
from mathutils import Vector
out, *names = sys.argv[sys.argv.index('--') + 1:]
out = Path(out); out.mkdir(exist_ok=True)
work = Path(__file__).resolve().parents[4] / '.cache/corecheck'
VIEWS = dict(front=(28, 18), side=(90, 5), back=(208, 18), top=(20, 70))
S = bpy.context.scene
S.render.engine = [e.identifier for e in S.render.bl_rna.properties['engine'].enum_items if 'EEVEE' in e.identifier][0]
S.eevee.taa_render_samples = 24
S.render.resolution_x = S.render.resolution_y = 640
S.view_settings.view_transform = 'Standard'
S.world = bpy.data.worlds.new('w'); S.world.use_nodes = True
S.world.node_tree.nodes['Background'].inputs[0].default_value = (.80, .85, .89, 1)
S.world.node_tree.nodes['Background'].inputs[1].default_value = .55
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); S.collection.objects.link(cam); S.camera = cam
cam.data.type = 'ORTHO'; cam.data.clip_end = 100
sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sun.data.energy = 2.6; sun.data.angle = .2; S.collection.objects.link(sun)


def aim(o, d, target): o.location = target + d * 5; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()


for n in names:
    z = np.load(work / (n + '.npz'))
    ms = []
    for k, (c, e) in enumerate(zip(z['rgba'], z['emi'])):
        m = bpy.data.materials.new(f'{n}{k}'); m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*c[:3], 1); b.inputs['Roughness'].default_value = .5
        b.inputs['Emission Color'].default_value = (*e, 1); b.inputs['Emission Strength'].default_value = .8 if e.any() else 0
        ms.append(m)
    for pose, v, nn, span, mid in (('F1', 'f1', 'n1', .40, .1747), ('F88', 'f88', 'n88', .84, .31)):
        P = z[v][:, [0, 2, 1]] * [1, -1, 1] / 1000; N = z[nn][:, [0, 2, 1]] * [1, -1, 1]; T = z['tri']
        me = bpy.data.meshes.new(n); me.vertices.add(len(P)); me.vertices.foreach_set('co', P.ravel())
        me.loops.add(T.size); me.loops.foreach_set('vertex_index', T.ravel())
        me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, T.size, 3))
        for m in ms: me.materials.append(m)
        me.polygons.foreach_set('material_index', z['mat'].astype('i4')); me.update(calc_edges=True)
        me.normals_split_custom_set_from_vertices(N.astype('f4'))
        o = bpy.data.objects.new(n, me); S.collection.objects.link(o)
        for name, (az, el) in VIEWS.items():
            if pose == 'F88' and (name != 'front' or n[-1] in 'ab'): continue
            a, b = radians(az), radians(el); d = Vector((sin(a) * cos(b), -cos(a) * cos(b), sin(b)))
            cam.data.ortho_scale = span; aim(cam, d, Vector((0, 0, mid)))
            aim(sun, Vector((sin(a - .7) * .6, -cos(a - .7) * .6, .9)).normalized(), Vector())
            S.render.filepath = str(out / f'{n}-{pose}-{name}.png'); bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(o); bpy.data.meshes.remove(me)

"""Model, rig and export #23 from the #4 expression starter in Blender."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parents[1]
sys.path[:0] = [str(NATIVE / 'Corefolder-Training'), str(NATIVE / 'Corefolder-49/Modeling')]
from atlas_tail_sculpt import fit_outline
from corefolder_springs import add_collider_group, add_spring_chain, save_character
from crown_surface import make_crown
from face_articulation import PROFILES, finish_face
from model_49 import Sculpt, independent_iris_uv
from modeling_draft import bind
from native_tail_profiles import fork_tip, load_tail, make_plume
from refine_models import linear
from torso_profile import add_cranial_base


class Tsugumi(Sculpt):
    def __init__(self, arm, body, face, textures):
        self.arm, self.collection = arm, body.users_collection[0]
        self.items = [body, face]
        self.skin_template = body.data.materials[0]
        self.face_template = face.data.materials[0]
        self.textures = textures
        self.fur = self.material('Mint hair', '#C2F2DE')
        self.under = self.material('Hair underlayer', '#8EC0B0', edge=False)
        self.ear_lining = self.material('Cream inner ear', '#FFFCED', edge=False)
        self.ear_tuft = self.material('Pale inner-ear fur', '#EFF5ED', edge=False)
        self.belly = self.material('Bib and natural waist stripe', '#FFFFFF', texture=textures / '23-body.png')
        self.skin = self.material('Expression face', '#FFFFFF', texture=textures / '23-face.png', masked=True, edge=False)

    def material(self, name, hexcolor, *, texture=None, masked=False, edge=True):
        mat = (self.face_template if masked else self.skin_template).copy()
        mat.name = '23 ' + name
        prop = mat.vrm_addon_extension.mtoon1
        prop.double_sided = True
        prop.alpha_mode = 'MASK' if masked else 'OPAQUE'
        prop.alpha_cutoff = .43
        rgb = linear(hexcolor)
        prop.pbr_metallic_roughness.base_color_factor = (*rgb, 1)
        toon = prop.extensions.vrmc_materials_mtoon
        toon.shade_color_factor = tuple(value * (.96 if texture else .90) for value in rgb)
        toon.outline_width_mode = 'worldCoordinates' if edge else 'none'
        toon.outline_color_factor = linear('#416759')
        toon.outline_width_factor = .0010 if edge else 0.
        toon.outline_lighting_mix_factor = .10
        if texture:
            image = bpy.data.images.load(str(texture), check_existing=True)
            prop.pbr_metallic_roughness.base_color_texture.index.source = image
            toon.shade_multiply_texture.index.source = image
        return mat

    def chest_number(self, body):
        # The mark belongs on the left waist over the pale fur stripe.
        mesh = body.data
        source_uv = mesh.uv_layers.active.data
        mesh.calc_loop_triangles()
        positions, polygons, weights, coords, lookup = [], [], [], [], {}
        box = (.624, .705, .453, .581)
        for tri in mesh.loop_triangles:
            uv = [tuple(source_uv[i].uv) for i in tri.loops]
            u, v = zip(*uv)
            if max(u) < box[0] or min(u) > box[1] or max(v) < box[2] or min(v) > box[3]:
                continue
            polygon = []
            for index, coord in zip(tri.vertices, uv):
                if index not in lookup:
                    lookup[index] = len(positions)
                    vertex = mesh.vertices[index]
                    positions.append(vertex.co + vertex.normal * .0011)
                    weights.append(vertex.groups)
                    coords.append(coord)
                polygon.append(lookup[index])
            polygons.append(polygon)
        ink = self.material('Waist number', '#FFFFFF', texture=self.textures / '23-number.png', masked=True, edge=False)
        mark = self.mesh('Waist 23 | removable print', positions, polygons, ink)
        mark['corefolder_layer'] = 'Outfit'
        layer = mark.data.uv_layers.new(name='Waist wrap')
        for loop in mark.data.loops:
            layer.data[loop.index].uv = coords[loop.vertex_index]
        groups = {}
        for i, source in enumerate(weights):
            for weight in source:
                name = body.vertex_groups[weight.group].name
                if name not in groups:
                    groups[name] = mark.vertex_groups.new(name=name)
                groups[name].add([i], weight.weight, 'REPLACE')
        mark.parent = self.arm
        mark.modifiers.new('Armature', 'ARMATURE').object = self.arm

    def face(self, face):
        face.data.materials.clear()
        face.data.materials.append(self.skin)
        for polygon in face.data.polygons:
            polygon.material_index = 0
            polygon.use_smooth = True
        independent_iris_uv(face)
        PROFILES[23] = (16, 1.03, .78)
        finish_face(23, face, self.arm)

    def crown(self):
        line = [(-math.pi, .77), (-2.52, .77), (-1.94, .755), (-1.64, .732),
                (-1.39, .785), (-1.15, .862), (-.89, .902), (-.65, .917),
                (-.49, .930), (-.37, .916), (-.29, .858), (-.20, .812),
                (-.11, .850), (.01, .898), (.11, .855), (.21, .818), (.36, .870),
                (.50, .925), (.71, .938), (.96, .902), (1.18, .868),
                (1.43, .804), (1.64, .752), (1.90, .770), (2.45, .775), (math.pi, .77)]
        longitude, heights = zip(*line)
        angles = sorted({round(-math.pi + math.tau * i / 80, 7) for i in range(80)}
                        | {round(a, 7) for a in longitude[:-1]})
        def surface(a, t):
            q = np.clip((np.interp(a, longitude, heights) - .866) / .202, -1., 1.)
            theta = math.acos(math.copysign(abs(q) ** (1/.66), q)) * t
            st, ct = math.sin(theta), math.cos(theta)
            z = .866 + .202 * math.copysign(abs(ct) ** .66, ct)
            sweep = .095 * math.sin(math.pi * t) * math.exp(-(a / 1.1) ** 2)
            x = (.267 * st ** .86) * math.sin(a - sweep)
            y = -.062 - .290 * st * math.cos(a - sweep) - .02 * max(0, math.cos(a)) ** 2 * t ** 3
            return Vector((x, y, z))
        crown = self.material('Swept crown and paired fringe', '#FFFFFF', texture=self.textures / '23-crown.png')
        make_crown(self, 'Hair | close swept cap', angles, 17, surface, crown, self.under)

    def ears(self):
        # Both rise upright. Asymmetry stays subtle on the neutral model.
        for sign, label, dz in ((-1, 'R', .015), (1, 'L', -.012)):
            out = [(.106, -.201, .970), (.176, -.170, 1.045), (.219, -.145, 1.118),
                   (.250, -.112, 1.181), (.257, -.117, 1.183), (.278, -.133, 1.144),
                   (.311, -.163, 1.055), (.324, -.176, 1.015), (.310, -.180, .944),
                   (.262, -.197, .902), (.181, -.215, .912)]
            center = Vector((.250, -.200, 1.004))
            pts = [Vector(p) for p in out]
            cavity = []
            back = []
            for p in pts:
                inner = center.lerp(p, .76)
                inner.y = p.y - .009
                cavity.append(inner)
                rounded = p.lerp(center,.17)
                rounded.y += .080-.040*max(0,(p.z-1.024)/.16)
                back.append(rounded)
            center.y += .021
            n = len(pts)
            rear = Vector((.244,-.079,1.007))
            points = [(sign*p.x,p.y,p.z+dz) for p in pts + cavity + back + [center,rear]]
            faces = []
            for j in range(n):
                k = (j+1) % n
                faces.extend([(j,k,n+k,n+j), (n+j,n+k,3*n),
                              (j,2*n+j,2*n+k,k), (2*n+j,3*n+1,2*n+k)])
            ear = self.mesh(f'Hair | fox ear {label}', points, faces, self.fur)
            ear.data.materials.append(self.ear_lining)
            ear.data.materials.append(self.ear_tuft)
            for poly in ear.data.polygons:
                if poly.index % 4 == 1:
                    poly.material_index = 2 if poly.center.z < 1.016 + dz and abs(poly.center.x) > .24 else 1
                poly.use_smooth = poly.index % 4 != 1
            bind(ear, self.arm)

    def locks(self):
        head = add_collider_group(self.arm, '23 cheeks', 'head', [((0,-.065,.87),.181),
                                  ((-.098,-.237,.831),.137), ((.098,-.237,.831),.137)])
        for sign, side, endz in ((-1,'R',.809), (1,'L',.780)):
            path = [(sign*x, y, z) for x,y,z in [(.182,-.227,.965),(.220,-.233,.920),
                    (.244,-.243,.875),(.252,-.258,.825),(.248,-.264,endz+.010),(.270,-.243,endz)]]
            lock = self.tube('Hair | cheek flick ' + side, path, [.005,.028,.039,.031,.021,.001],
                             [.004,.015,.025,.020,.012,.001], (sign*.85,.45,0), self.fur)
            add_spring_chain(self.arm, lock, 'Hair23_cheek_' + side, path[2:],
                             parent='head', kind='hair', radius=.010, colliders=[head])

    def bib_fluff(self):
        cream = self.material('White cheek and bib tufts', '#FFFFFF')
        # A short chest ruff follows the skull where it meets the bib.
        center = [(0,-.303,.720), (0,-.359,.688), (.006,-.401,.647),
                  (.001,-.425,.603), (-.014,-.420,.575)]
        paths = [('middle',center,[.024,.055,.047,.025,.0007])]
        for sign, side in ((-1,'R'),(1,'L')):
            guides = [(sign*x,y,z) for x,y,z in [(.048,-.305,.704),(.102,-.343,.685),
                      (.136,-.366,.665),(.166,-.350,.676),(.190,-.318,.703)]]
            paths.append((side,guides,[.012,.034,.031,.021,.0008]))
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        skin = [BVHTree.FromObject(bpy.data.objects[name], graph) for name in ('Body','Face')]
        def surface(path):
            for x,y,z in path:
                hits = [tree.ray_cast(Vector((x,-1,z)),Vector((0,1,0)),2)[0] for tree in skin]
                depth = min((hit.y for hit in hits if hit is not None), default=y)
                yield (x, depth-.009, z)
        for label, path, width in paths:
            tuft = self.tube('Body | white throat tuft ' + label, list(surface(path)), width,
                             [w*.48 for w in width], (1,0,.2) if label=='middle' else (0,0,1), cream)
            tuft['corefolder_layer'] = 'Base'
            bind(tuft, self.arm, 'head')

    def eye_marks(self, face):
        bpy.context.view_layer.update()
        tree = BVHTree.FromObject(face, bpy.context.evaluated_depsgraph_get())
        yellow = self.material('Yellow eye corner markings', '#FFF007', edge=False)
        for sign, side in ((-1, 'R'), (1, 'L')):
            paths = [[(.158,.854),(.176,.858),(.187,.864),(.182,.850),(.174,.843)],
                     [(.159,.827),(.165,.823),(.177,.819),(.190,.822)],
                     [(.157,.812),(.164,.806),(.174,.803),(.183,.805)]]
            vertices, polys = [], []
            for path in paths:
                start = len(vertices)
                for step,(x,z) in enumerate(path):
                    spread = .0021 if len(path)==4 else .0036
                    for dz in (-spread,spread):
                        hit = tree.ray_cast(Vector((sign*x,-1,z+dz)),Vector((0,1,0)),2)[0]
                        if hit is None:
                            raise ValueError(f'Cheek mark misses #23 skin at {(sign*x,z+dz)}')
                        vertices.append((hit.x,hit.y-.0024,hit.z))
                    if step:
                        offset=start+step*2
                        polys.append((offset-2,offset,offset+1,offset-1))
            mark = self.mesh('Face | yellow eye markings ' + side, vertices, polys, yellow)
            bind(mark, self.arm, 'head')

    def tails(self, trace, rough_depth):
        data = json.loads(trace.read_text(encoding='utf8'))
        w,h = data['size']
        sx, sz = 1.15/(w-12), .867/(h-12)
        source = load_tail()
        mat = self.material('Three rear plume maps', '#FFFFFF', texture=trace.with_suffix('.png'))
        torso = add_collider_group(self.arm, '23 rump', 'hips', [((0,.015,.362),.274)])
        def project(point, y):
            return np.array([(point[0] - (w-1)/2)*sx, y, .019 + (h-6-point[1])*sz])
        for i, rec in enumerate(data['plumes']):
            name = ('Tail23_upper_R', 'Tail23_upper_L', 'Tail23_lower_center')[i]
            sign = (-1, 1, 0)[i]
            root = np.array([sign*.053,.253,.433 if sign else .341])
            tip_depth = (rough_depth-.122) if sign else (rough_depth+.068)
            bulb = project(rec['center'], rough_depth + (.015 if sign else .086))
            tips = [project(mark,tip_depth+j*.023) for j,mark in enumerate(rec['visibleDistalLandmarks'])]
            target = np.mean(tips,axis=0)
            xyz, faces, guide = make_plume(source, root, bulb, target,
                                          .237 if sign else .230, .154 if sign else .165, .087)
            if len(tips)>1:
                xyz, faces, lengths = fork_tip(source, xyz, faces, *tips)
            else:
                lengths = np.empty(len(xyz))
                for ids, s, *_ in source[0]:
                    lengths[ids] = s
            outline = np.array([project(point,0)[[0,2]] for point in rec['outline']])
            xyz[:,[0,2]] += fit_outline(xyz,faces,lengths,bulb[[0,2]],outline)
            ob = self.mesh('Tail | ' + rec['name'], xyz.tolist(), faces, mat)
            uv = ob.data.uv_layers.new(name='Official atlas projection')
            x0,y0,x1,y1 = rec['crop']
            tx,ty = rec['tile']
            for poly in ob.data.polygons:
                poly.use_smooth = True
                for li in poly.loop_indices:
                    p=xyz[ob.data.loops[li].vertex_index]
                    px,py=p[0]/sx+(w-1)/2,h-6-(p[2]-.019)/sz
                    u=(tx+.5+251*np.clip((px-x0)/(x1-x0),0,1))/1024
                    v=1-(ty+.5+251*np.clip((py-y0)/(y1-y0),0,1))/1024
                    uv.data[li].uv=(u,v)
            bpy.ops.object.select_all(action='DESELECT')
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
            smooth = ob.modifiers.new('Smooth native tail sections','SUBSURF')
            smooth.levels = 1
            bpy.ops.object.modifier_apply(modifier=smooth.name)
            add_spring_chain(self.arm,ob,name,guide,radius=.015,colliders=[torso])


def build(starter, textures, trace, depth, output, rough):
    textures, trace, output = textures.resolve(), trace.resolve(), output.resolve()
    rough_hash = hashlib.sha256(rough.resolve(strict=True).read_bytes()).hexdigest() if rough else None
    bpy.ops.wm.open_mainfile(filepath=str(starter.resolve()), load_ui=False, use_scripts=False)
    bpy.context.preferences.filepaths.save_version = 0
    arm, body, face = [bpy.data.objects[name] for name in ('Armature','Body','Face')]
    if len(face.data.vertices)!=926 or not face.data.shape_keys:
        raise ValueError('Expected the #4-derived expression starter')
    sculpt = Tsugumi(arm, body, face, textures)
    sculpt.body(body)
    sculpt.face(face)
    cranium = add_cranial_base(arm,face,49,sculpt.collection)
    skull = sculpt.material('Mint nape', '#C2F2DE', edge=False)
    skull.name = 'Corefolder Cranial Base #23'
    cranium.data.materials[0] = skull
    sculpt.items.append(cranium)
    sculpt.crown()
    sculpt.ears()
    sculpt.locks()
    sculpt.bib_fluff()
    sculpt.eye_marks(face)
    sculpt.tails(trace,depth)
    bpy.context.scene.name = 'Corefolder 23 - Tsugumi'
    bpy.context.scene['Tail source SHA-256'] = json.loads(trace.read_text(encoding='utf8'))['sourceSha256']
    bpy.context.scene['Tail guide depth (m)'] = depth
    if rough_hash:
        bpy.context.scene['Tripo rough SHA-256'] = rough_hash
    paths = save_character(arm,sculpt.items,output/'Corefolder-23.blend',output/'Corefolder-23.vrm',
                           title='Corefolder-23 Tsugumi',version='1.0-candidate',character_number=23)
    print(json.dumps(paths,ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--starter',required=True,type=Path)
    parser.add_argument('--textures',required=True,type=Path)
    parser.add_argument('--tail-trace',required=True,type=Path)
    parser.add_argument('--tail-depth',default=.505,type=float)
    parser.add_argument('--rough',type=Path,help='Studio GLB consulted when choosing tail depth')
    parser.add_argument('--out',default=HERE,type=Path)
    options = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    build(options.starter,options.textures,options.tail_trace,options.tail_depth,options.out,options.rough)

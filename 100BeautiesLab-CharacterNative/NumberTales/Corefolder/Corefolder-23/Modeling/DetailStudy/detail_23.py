"""Fit Tsugumi's outward-facing ears, locks and eye markings to both drawings."""
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


MODEL = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(MODEL.parents[1] / 'Corefolder-Training'))
from corefolder_springs import save_character


def ease(x):
    t = min(1., max(0., x))
    return t * t * (3. - 2. * t)


def fringe(cap):
    # Move the rolled hem and its outer surface together. At the low ends the
    # locks turn towards one another. Screen right (wearer's left) hangs lower.
    for vertex in cap.data.vertices:
        p = vertex.co
        x, y, z = p
        front = ease((-y - .315) / .035) * ease((.123 - abs(x)) / .047)
        if not front or z >= .925:
            continue
        side = 1 if x > 0 else -1
        reach = front * ease(abs(x) / .043) * ease((.925 - z) / .112)
        turn = ease((.878 - z) / .068)
        p.x -= side * reach * (.035 * turn - .003 * (1 - turn))
        p.z -= side * reach * (.018 if side > 0 else .011)
        p.y -= reach * (.005 + .006 * turn)
    cap.data.update()


def nape(cap, skull):
    """Round the posterior contour into the nape. Keep the fringe UVs and silhouette."""
    # Meridional curve from crown to rolled edge (rear Y and height, mm).
    # Distribute the sparse lower rings along the arc instead of a straight skirt.
    profile = [( -31,1066), ( 0,1060), (30,1052), (58,1041), (83,1028),
               (105,1012), (124,993), (139,972), (151,949), (159,925),
               (164,900), (166,874), (164,844), (158,811), (146,778),
               (126,744), (98,715), (82,710)]
    xyz = np.array([v.co[:] for v in cap.data.vertices])[1:].reshape(18,104,3)
    tree = BVHTree.FromObject(skull, bpy.context.evaluated_depsgraph_get())
    for col, (x, y, _) in enumerate(xyz[12]):
        phi = math.atan2(x/.267, (y+.062)/.238)
        back = ease((math.cos(phi)+.06)/.92)
        if not back:
            continue
        for row, (radius, height) in enumerate(profile):
            v = cap.data.vertices[1+104*row+col]
            p = v.co.copy()
            # The cup roots are independent. Ease the two temples into the
            # unchanged fringe, reducing width only at the nape.
            depth = -.062 + (.062 + .001*radius)*math.cos(phi)
            width = 1 - .105 * ease((row-13)/4)
            target = Vector((p.x*width, depth, height*.001))
            q = p.lerp(target, back)
            point, normal, _, _ = tree.find_nearest(q)
            gap = (q - point).dot(normal)
            clearance = .003 if row == 17 else .008
            if gap < clearance:
                q += normal * (clearance - gap)
            v.co = q
    # Match the nape roll to the outer fur, while keeping the shaded front
    # underside that separates the fringe from the face.
    mint = bpy.data.materials['23 Mint hair']
    cap.data.materials.append(mint)
    for poly in cap.data.polygons:
        if poly.material_index == 1 and poly.center.y > -.065:
            poly.material_index = len(cap.data.materials)-1
    cap.data.update()


def corners(mark, sign, surface):
    # Keep the two short curved strokes separate from the triangular patch.
    # Each column is (distance from centre, lower edge, upper edge) in mm.
    columns = [(156, 834, 853), (161, 836, 852), (167, 838, 850),
               (172, 840, 848), (177, 842, 843)]
    for i, (x, bottom, top) in enumerate(columns):
        for j, z in enumerate((bottom, top)):
            start = Vector((sign * x * .001, -1, z * .001))
            hit = surface.ray_cast(start, Vector((0, 1, 0)), 2)[0]
            if hit is None:
                raise ValueError(f'Missing face surface under {mark.name}')
            hit.y -= .0024
            mark.data.vertices[2 * i + j].co = hit
    mark.data.update()
    for poly in mark.data.polygons:
        if poly.normal.y > 0:
            poly.flip()
    mark.data.update()


def locks(lock, sign):
    # Re-loft the existing eight-sided sections around the moving cheek.
    # Root and spring weights stay on their original rings.
    verts = lock.data.vertices
    if len(verts) != 14 * 8:
        raise ValueError('Unexpected cheek topology')
    end = .752 if sign < 0 else .741
    for row in range(5, 14):
        t = (row - 5) / 8
        center = Vector((sign * (.244 + .014 * math.sin(t * math.pi) - .005 * t),
                         -.243 - .027 * t, .878 + (end - .878) * t))
        tangent = Vector((sign * (.014 * math.pi * math.cos(t * math.pi) - .005),
                          -.027, end - .878)).normalized()
        axis = Vector((sign * .85, .45, 0.))
        axis = (axis - tangent * axis.dot(tangent)).normalized()
        normal = tangent.cross(axis)
        width = .0009 + .038 * (1 - t ** 1.65)
        for j in range(8):
            phase = math.tau * j / 8
            pos = center + width * (axis * math.cos(phase) + normal * (.64 * math.sin(phase)))
            v = verts[row * 8 + j]
            v.co = v.co.lerp(pos, ease(t * 2.8))
    lock.data.update()


def ear_shell(ear, opposite, crease):
    """Mirror one cupped ear. A rolled front lip partly hides the lateral opening."""
    if len(ear.data.vertices) != 35 or [g.name for g in ear.vertex_groups] != ['head']:
        raise ValueError('Unexpected ear source')
    # Horizontal levels in mm: height, medial/lateral limits, front, depth.
    # The base sits inside the crown. The lateral wall follows its curvature.
    sections = [
        (885, 110, 222, -211, 144), (927, 74, 259, -233, 174),
        (970, 50, 267, -243, 196), (1001, 35, 269, -246, 210),
        (1034, 24, 267, -243, 206), (1059, 22, 264, -238, 191),
        (1083, 57, 258, -228, 171), (1115, 97, 246, -212, 140),
        (1150, 139, 228, -188, 97), (1177, 171, 211, -161, 52),
        (1192, 191, 200, -141, 16)]
    # Counter-clockwise in local XY. The lining slopes away from the face.
    # Give the concha a return lip, a small fur tuft and a continuous back.
    rim = [(0,.47),(.11,.30),(.37,.095),(.58,.006),(.646,0),
           (.671,.045),(.657,.103),(.692,.255),(.725,.39),(.805,.59),
           (.927,.712),(.98,.71),(1,.76),(.95,.89),(.78,1),(.49,.94),(.19,.73)]
    count = len(rim)
    points, faces, slots = [], [], []
    for i, (z, low, high, y, depth) in enumerate(sections):
        for j, (u, v) in enumerate(rim):
            # Fur projects slightly from the bowl below the upper crescent.
            puff = (0, 0, .3, .65, 1., .90, .24, 0, 0, 0, 0)[i]
            if 7 <= j <= 10:
                u += (.09, .174, .132, .055)[j-7] * puff
                v -= (.025, .064, .057, .033)[j-7] * puff
            # The tip sweeps toward the rear edge, away from the forehead.
            arc = {6:-15, 7:2, 8:15, 9:5, 10:-15, 11:-19}.get(j, 0) if i == 6 else 0
            if i == 5 and 9 <= j <= 11:
                v += (.042, .052, .012)[j-9]
                arc = (-3, -9, -6)[j-9]
            points.append(((low + u*(high-low)) * .001,
                           (y + v*depth) * .001, (z+arc) * .001))
        if i:
            for j in range(count):
                p, q = (i-1)*count + j, (i-1)*count + (j+1) % count
                faces.append((p,q,q+count,p+count))
                tuft = 6 <= j <= 10 and 2 <= i <= 6
                slots.append(2 if tuft else int(5 <= j <= 11))
    for offset, pole in [(0, (.168,-.126,.868)), (len(points)-count,(.196,-.133,1.197))]:
        points.append(pole)
        for j in range(count):
            faces.append((offset+j, offset+(j+1)%count, len(points)-1))
            slots.append(0)
    mesh = bpy.data.meshes.new(ear.name + " | lateral cup")
    mesh.from_pydata(points, [], faces)
    for mat in ear.data.materials:
        mesh.materials.append(mat)
    for poly, slot in zip(mesh.polygons, slots, strict=True):
        poly.material_index = slot
        poly.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if any(not edge.is_manifold for edge in bm.edges) or bm.calc_volume(signed=True) <= 0:
        raise ValueError('Ear shell must be closed and outward-facing')
    bm.to_mesh(mesh)
    bm.free()
    ear.data = mesh
    mod = ear.modifiers.new('Rounded helix', 'SUBSURF')
    mod.levels = 1
    with bpy.context.temp_override(object=ear, active_object=ear):
        bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
        bpy.ops.object.modifier_apply(modifier=mod.name)
    # A narrow band in the surface itself follows the tuft even at grazing angles.
    mesh = ear.data
    mesh.materials.append(crease)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    border = [e for e in bm.edges if {f.material_index for f in e.link_faces} == {1,2}]
    bmesh.ops.bevel(bm, geom=border, offset=.00068, segments=1, material=3,
                    affect='EDGES', clamp_overlap=True)
    if any(not e.is_manifold for e in bm.edges) or not any(f.material_index == 3 for f in bm.faces):
        raise ValueError('Invalid ear tuft contour')
    bm.to_mesh(mesh)
    bm.free()
    head = ear.vertex_groups.get('head') or ear.vertex_groups.new(name='head')
    head.add(list(range(len(ear.data.vertices))), 1., 'REPLACE')
    # Mirror after the bevel. Separate bevels can resolve the corner mitres
    # differently even with mirrored control points.
    other = ear.data.copy()
    other.name = opposite.name + " | lateral cup"
    other.transform(Matrix.Diagonal((-1., 1., 1., 1.)))
    other.flip_normals()
    other.update()
    opposite.data = other
    if [g.name for g in opposite.vertex_groups] != ['head']:
        raise ValueError('Mirrored head weights missing')


def main(output):
    source = MODEL / 'Corefolder-23.blend'
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if digest != '32aecf67b1db9c3e3d6197b93f68b32a4a959e89ad9f82aa7cffc04a4b40f6ed':
        raise ValueError('Expected the 2026-12-02 posterior fit revision')
    if not bpy.app.background or output.exists():
        raise ValueError('Use background Blender and a new output directory')
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    objs = scene.objects
    skin = BVHTree.FromObject(objs['Face'], bpy.context.evaluated_depsgraph_get())
    # Match #20's world outline on the white tufts only. Retain the base
    # colour and the #23 outline colour for the edges against the white belly.
    tuft = bpy.data.materials['23 White cheek and bib tufts'].vrm_addon_extension.mtoon1
    tuft.extensions.vrmc_materials_mtoon.outline_width_factor = .002
    # Match the value separation in #25 under the same PC light. Both light
    # materials clip to pure white with their unadjusted linear factors.
    lining = bpy.data.materials['23 Cream inner ear']
    inner = bpy.data.materials['23 Pale inner-ear fur']
    crease = inner.copy()
    crease.name = '23 Inner-ear tuft edge'
    for mat, gain in [(lining, .91), (inner, .81), (crease, .26)]:
        mtoon = mat.vrm_addon_extension.mtoon1
        pbr = mtoon.pbr_metallic_roughness
        pbr.base_color_factor = (*[c*gain for c in pbr.base_color_factor[:3]], 1.)
        shade = mtoon.extensions.vrmc_materials_mtoon
        shade.shade_color_factor = tuple(c*gain for c in shade.shade_color_factor)
    nape(objs['Hair | close swept cap'], objs['Corefolder Cranial Base'])
    fringe(objs['Hair | close swept cap'])
    ear_shell(objs['Hair | fox ear L'], objs['Hair | fox ear R'], crease)
    for sign, side in ((-1, 'R'), (1, 'L')):
        corners(objs['Face | yellow eye markings ' + side], sign, skin)
        locks(objs['Hair | cheek flick ' + side], sign)
    bpy.context.view_layer.update()
    meshes = [objs[n] for n in json.loads(scene['corefolder_export_meshes'])]
    stem = output / 'Corefolder-23-Detail'
    # The source already has its packed atlases and all expression binds.
    result = save_character(objs['Armature'], meshes, stem.with_suffix('.blend'),
                            stem.with_suffix('.vrm'), title='Corefolder-23 Tsugumi',
                            version='1.0-detail-study')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main(Path(sys.argv[sys.argv.index('--') + 1]).resolve())

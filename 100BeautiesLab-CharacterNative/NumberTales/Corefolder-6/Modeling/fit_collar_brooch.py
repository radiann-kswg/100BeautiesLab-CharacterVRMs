"""Fit the existing #6 mantle and pendant against the shared torso."""
from mathutils.bvhtree import BVHTree

import bpy
import numpy as np


COLLAR = 'Mui sky-blue collar'
BROOCH = 'Mui six-sided floral brooch'
FASTENING = 'Mui brooch fastening'
DECORATIONS = ('Mui collar centre seam', 'Mui collar cross stitch', 'Mui • 6 on left collar')


def fit_offset(point, torso):
    contact, normal, _, _ = torso.find_nearest(point)
    clearance = (point - contact).dot(normal)
    return normal * min(.006, .66 * max(0., clearance - .0038))


def samples(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    points = [obj.matrix_world @ v.co for v in mesh.vertices]
    centers = [sum((points[i] for i in tri.vertices), points[0] * 0) / 3 for tri in mesh.loop_triangles]
    return points, centers


def signed_clearance(obj, torso):
    distances = []
    for part in samples(obj):
        local = []
        for point in part:
            contact, normal, _, _ = torso.find_nearest(point)
            local.append((point - contact).dot(normal) * 1000)
        distances.append(local)
    return distances


def translated(obj, shift):
    local = obj.matrix_world.inverted()
    for v in obj.data.vertices:
        p = obj.matrix_world @ v.co
        v.co = local @ shift(p)
    obj.data.update()


def refine():
    scene = bpy.context.scene
    marker = 'Corefolder 6 collar and brooch fit 2026-12-02'
    if scene.get(marker):
        raise ValueError('Collar and brooch fit has already been applied')
    body = bpy.data.objects['Body']
    body_points, _ = samples(body)
    triangles = [tri.vertices[:] for tri in body.data.loop_triangles]
    torso = BVHTree.FromPolygons(body_points, triangles, all_triangles=True)
    collar = bpy.data.objects[COLLAR]
    gem = bpy.data.objects[BROOCH]
    collar_points, _ = samples(collar)
    triangles = [tri.vertices[:] for tri in collar.data.loop_triangles]
    original_collar = BVHTree.FromPolygons(collar_points, triangles, all_triangles=True)
    before = {obj.name: signed_clearance(obj, torso) for obj in (collar, gem)}
    translated(collar, lambda p: p - fit_offset(p, torso))
    def cloth_shift(point):
        near, _, _, _ = original_collar.find_nearest(point)
        return point - fit_offset(near, torso)
    for name in DECORATIONS:
        translated(bpy.data.objects[name], cloth_shift)
    def settle_gem(point):
        below_mount = max(0., min(1., (.612 - point.z) / .158))
        point.y += .0055 * below_mount ** 2
        return point
    translated(gem, settle_gem)
    def transfer_fastening(point):
        follow_cloth = max(0., min(1., (point.z - .6058) / .0085))
        near, _, _, _ = original_collar.find_nearest(point)
        return point - follow_cloth * fit_offset(near, torso)
    translated(bpy.data.objects[FASTENING], transfer_fastening)
    after = {obj.name: signed_clearance(obj, torso) for obj in (collar, gem)}
    minimum = {name: min(min(distances) for distances in sets) for name,sets in after.items()}
    if min(minimum.values()) <= .54:
        raise ValueError(f'Garment fit clearance: {minimum} mm')
    scene[marker] = True
    quantiles = [0., .5, .85, 1.]
    return {'changed': [COLLAR, *DECORATIONS, BROOCH, FASTENING],
            'triangleClearanceMmQuantiles': quantiles,
            'triangleClearanceMmBefore': {name: np.quantile(data[1], quantiles).tolist() for name,data in before.items()},
            'triangleClearanceMmAfter': {name: np.quantile(data[1], quantiles).tolist() for name,data in after.items()}}

"""Round the existing rear hair hem of the #23 editable Corefolder."""
from mathutils.bvhtree import BVHTree

import bpy
import numpy as np


def smoothstep(value):
    t = max(0., min(1., value))
    return t * t * (3. - 2. * t)


def refine():
    """Fit the posterior cap towards the nape, preserving the front silhouette."""
    scene = bpy.context.scene
    marker = 'Corefolder 23 posterior hair fit 2026-12-02'
    if scene.get(marker):
        raise ValueError('Posterior hair fit has already been applied')
    cap = bpy.data.objects['Hair | close swept cap']
    skull = bpy.data.objects['Corefolder Cranial Base']
    skull_tree = BVHTree.FromObject(skull, bpy.context.evaluated_depsgraph_get())
    to_skull = skull.matrix_world.inverted()
    to_local = cap.matrix_world.inverted()
    before, after = [], []
    scalp_before, scalp_after = [], []
    def clearance(point):
        q = to_skull @ point
        surface, normal, _, _ = skull_tree.find_nearest(q)
        return (q - surface).dot(normal)
    for v in cap.data.vertices:
        p = cap.matrix_world @ v.co
        old = p.copy()
        rear = smoothstep((p.y - .017) / .197)
        low = smoothstep((1.022 - p.z) / .250)
        initial = clearance(old)
        loose = smoothstep((initial - .022) / .050)
        p.y -= rear * loose * (.026 + .057 * low)
        p.z -= rear * loose * low * .024
        measured = clearance(p)
        if old.y > .13 and old.z < .85:
            before.append(initial * 1000)
            after.append(measured * 1000)
        if rear > 0:
            scalp_before.append(initial * 1000)
            scalp_after.append(measured * 1000)
        v.co = to_local @ p
    cap.data.update()
    if not before or min(after) <= 15 or min(scalp_after) <= 15:
        raise ValueError(f'Posterior cap fit clearance: {min(after):.2f} mm at the hem, '
                         f'{min(scalp_before):.2f} to {min(scalp_after):.2f} mm across the adjustment')
    scene[marker] = True
    quantiles = [0., .5, 1.]
    return {'changed': [cap.name], 'posteriorHemSamples': len(before),
            'posteriorHemSignedMmBefore': np.quantile(before, quantiles).tolist(),
            'posteriorHemSignedMmAfter': np.quantile(after, quantiles).tolist(),
            'scalpMinimumClearanceMm': [min(scalp_before), min(scalp_after)]}

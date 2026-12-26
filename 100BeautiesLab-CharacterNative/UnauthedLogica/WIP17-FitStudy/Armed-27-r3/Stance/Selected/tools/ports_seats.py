"""Blender BVH seating audit of the added castings and relocated badges."""
import sys
import json
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

root = Path(__file__).resolve().parents[1]
for n in ('89','189'):
    target = root/('7274IS'+n)
    bpy.ops.wm.open_mainfile(filepath=str(next(target.glob('*.blend'))),load_ui=False,use_scripts=False)
    pieces = []
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH':
            continue
        bone = obj.vertex_groups[0].name
        if bone in ('Core','Tray','Slide') or bone.startswith(('Gate','Row','Port')) or bone.endswith('Door'):
            continue
        m = obj.data
        v = np.empty(len(m.vertices)*3,'f')
        m.vertices.foreach_get('co',v)
        v = v.reshape(-1,3)*1000
        indices = np.empty(len(m.loops),'i')
        m.loops.foreach_get('vertex_index',indices)
        for label,i,count in json.loads(obj['parts']):
            ix,faces = np.unique(indices[i*3:(i+count)*3],return_inverse=True)
            points = v[ix]
            tree = BVHTree.FromPolygons(points.tolist(), faces.reshape(-1,3).tolist(),all_triangles=True)
            pieces.append((bone,label,points.min(0),points.max(0),tree,points))
    lo,hi = [np.stack([v[i] for v in pieces]) for i in [2,3]]
    added = {i for i,(_,label,*_) in enumerate(pieces) if label.startswith(('Stance ','Armor |','Armor Blank insignia'))}
    roots = set(range(len(pieces)))-added
    edges = {}
    for i in added:
        bone,label,a,b,tree,points = pieces[i]
        near = np.flatnonzero(((lo<=b+.002)&(hi>=a-.002)).all(1))
        # Flush inlaid lettering shares seams with the panel, not a volume.
        def touches(j):
            other = pieces[j][4]
            if tree.overlap(other):
                return True
            if label.startswith('Armor |') and pieces[j][1]==label:
                return any(other.find_nearest(p, .002)[0] is not None for p in points)
            return False
        edges[i] = {j for j in near if j!=i and touches(j)}
    report = {}
    for same in (True,False):
        reached = roots
        while True:
            new = reached | {i for i,adj in edges.items()
                        if any(j in reached and (not same or pieces[i][0]==pieces[j][0]) for j in adj)}
            if new==reached:
                break
            reached = new
        missing = [' / '.join(pieces[i][:2]) for i in sorted(added-reached)]
        report['sameBone' if same else 'fixedAssembly'] = dict(tested=len(added),missing=missing)
        print(n, 'same bone' if same else 'assembly', len(added),'missing',len(missing),missing[:18],flush=True)
    (target/'seats.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')

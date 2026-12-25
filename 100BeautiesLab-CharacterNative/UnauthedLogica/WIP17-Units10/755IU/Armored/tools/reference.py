import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import *
"""Measure contact with the original turret beds at full study resolution."""
from collections import Counter
start()
palette['Neon']=(.1,.02,.003,.15,.36)
env=dict(vars(factory),s=bpy.context.scene)
exec(section('emission[B]','def optics')+section('def glyph','        lamp=bpy.data.lights')+
     section('    # Rounded rectangular bottle','# Assemble with Blender'),env)
def tree(mesh,mat):
    return BVHTree.FromPolygons([mat@v.co for v in mesh.vertices],[t.vertices[:] for t in mesh.loop_triangles],all_triangles=True)
wells=[m for m in env['h'].parts if m.name.startswith('Hull well')]
raw=Counter()
for i,(gun,_,pivot) in enumerate(env['units']):
    bed=tree(wells[i],M.Identity(4))
    poses=Counter(elevation(state(f)[1][i]) for f in range(480))
    for angle,count in poses.items():
        transform=M.Translation(pivot)@M.Rotation(angle,4,'X')
        for m in gun.parts:
            if bed.overlap(tree(m,transform)):
                raw[wells[i].name+' | '+m.name]+=count
print('Original well contact frames',raw,flush=True)
j=json.loads((dest/'check.json').read_text(encoding='utf8'))
observed=j['motion']['TurretCycle']['well_hit_frames']
print('VRM well contact frames',observed,flush=True)
assert set(raw)==set(observed)
j['original_full_resolution_well_hit_frames']=raw
(dest/'check.json').write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

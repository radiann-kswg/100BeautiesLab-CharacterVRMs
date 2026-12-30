"""Check mesh rigidity and the movie's fixed orthographic crop on the saved file."""
from pathlib import Path
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
import bpy,hashlib,json,sys
import numpy as np
D=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(D))
from studio import view
sc=bpy.context.scene
id=D.name
sc.frame_set(1)
view(sc,32,12,315,826)
bpy.context.view_layer.update()
cam=sc.camera.matrix_world.inverted()
groups={}; coords={}
for o in sc.objects:
    if o.type!='MESH': continue
    assert not (o.modifiers or o.constraints or o.animation_data or o.data.animation_data or o.data.shape_keys or o.hide_render),o.name
    assert o.matrix_basis==Matrix.Identity(4) and o.matrix_parent_inverse==Matrix.Identity(4) and o.parent.type=='EMPTY',o.name
    g=o.parent
    assert not g.constraints and not g.parent and g.scale[:]==(1.,1.,1.)
    groups[g.name]=g
    coords.setdefault(g.name,[]).extend([v.co[:] for v in o.data.vertices])
# Eight corners of a local box enclose every vertex. Use the actual vertices if
# the conservative box approaches the edge of the orthographic projection.
coords={n:np.array(pts) for n,pts in coords.items()}
half=sc.camera.data.ortho_scale/2
worst=(0,0,'')
for f in range(1,185):
    sc.frame_set(f)
    for n,g in groups.items():
        assert g.scale[:]==(1.,1.,1.)
        m=np.array(cam@g.matrix_world)
        peak=float(np.abs(coords[n]@m[:2,:3].T+m[:2,3]).max())
        worst=max(worst,(peak,f,n))
result=dict(blend_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),rigid_mesh_count=sum(o.type=='MESH' for o in sc.objects),groups=len(groups),minimum_movie_margin_pixels=(half-worst[0])*400/half,frame=worst[1],part=worst[2])
assert result['minimum_movie_margin_pixels']>0
# Compare unchanged mechanisms across saved models without relying on object counts.
common_names=sorted(n for n in groups if n != 'Drum' and not n.startswith(('Lift','Helm','Tier','Desk')))
geom=hashlib.sha256(); keys=hashlib.sha256()
for o in sorted((o for o in sc.objects if o.type=='MESH' and (o.parent.name in common_names or o.parent.name=='Helm')),key=lambda o:o.name):
    if o.parent.name.startswith('Shelf') and o.data.name.split('.')[0]=='Pane': continue
    geom.update((o.name+o.data.materials[0].name).encode())
    geom.update(np.asarray([v.co[:] for v in o.data.vertices],dtype='<f4').tobytes())
    geom.update(np.asarray([t.vertices[:] for t in o.data.loop_triangles],dtype='<i4').tobytes())
for f in range(1,272):
    sc.frame_set(f)
    keys.update(np.asarray([groups[n].matrix_world for n in common_names],dtype='<f4').tobytes())
result.update(shared_groups=common_names,shared_meshes_including_helmet=geom.hexdigest(),shared_transforms=keys.hexdigest())
report=json.loads((D/'inspection.json').read_text(encoding='utf8'))
counts=[sum(o.parent==groups['Shelf%d'%i] and o.data.name.split('.')[0]=='Pane' for o in sc.objects if o.type=='MESH') for i in range(8)]
assert counts==[2 if id.endswith('62256') else 1]*8
result['panes_per_shelf']=counts
assert report['blend_sha256']==result['blend_sha256'] and report['triangles']<=300000
assert not report['edge_or_volume_issues'] and not report['possible_containment']
assert len(report['moving_pair_counts'])==271 and not any(report['moving_pair_counts'])
assert report['rolling']['clearance_lower_mm']>0 and report['core']['1']['max_mm']<=175
assert abs(report['opening'][-1]['height']-590)<.001
assert len(report['opening'][-1]['floor'])==4 and all('Tyre' in x for x in report['opening'][-1]['floor'])
(D/'audit.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print('AUDIT',worst,result['minimum_movie_margin_pixels'],flush=True)

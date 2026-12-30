"""Check mesh rigidity and the movie's fixed orthographic crop on the saved file."""
from pathlib import Path
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
import bpy,hashlib,json,sys
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from studio import view
sc=bpy.context.scene
id=D.name
sc.frame_set(1)
view(sc,32,12,*( (336,798) if id.endswith('14') else (280,742) ))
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
for f in range(1,89):
    sc.frame_set(f)
    for n,g in groups.items():
        assert g.scale[:]==(1.,1.,1.)
        m=np.array(cam@g.matrix_world)
        peak=float(np.abs(coords[n]@m[:2,:3].T+m[:2,3]).max())
        worst=max(worst,(peak,f,n))
result=dict(blend_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),rigid_mesh_count=sum(o.type=='MESH' for o in sc.objects),groups=len(groups),minimum_movie_margin_pixels=(half-worst[0])*400/half,frame=worst[1],part=worst[2])
assert result['minimum_movie_margin_pixels']>0
if id.endswith('16'):
    crossings={}
    def gate(n):
        o=sc.objects[n+' • Vault']
        return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[t.vertices[:] for t in o.data.loop_triangles],all_triangles=True)
    for tick in range(44*4,59*4+1):
        sc.frame_set(tick//4,subframe=(tick%4)/4)
        crossings[str(tick/4)]={s:len(gate(s+'1').overlap(gate(s+'2'))) for s in ('DB','IO')}
    result['centre_gates_quarter_frames']=crossings
    assert not any(any(row.values()) for row in crossings.values())
(D/'audit.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print('AUDIT',worst,result['minimum_movie_margin_pixels'],flush=True)

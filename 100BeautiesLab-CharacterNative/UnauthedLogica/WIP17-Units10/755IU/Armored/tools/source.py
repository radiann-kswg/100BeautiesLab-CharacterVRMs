"""Read the approved study without executing its output or rendering code."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
tools=Path(__file__).resolve().parent
units10=tools.parents[2]
sys.path.insert(0,str(units10/'755IU/tools'))
import factory
from factory import *
from readback import load
from mathutils.bvhtree import BVHTree
dest=tools.parent/'ID1'
scratch=units10.parents[2]/'.cache/units10/id1armed'
scratch.mkdir(exist_ok=True,parents=True)
dest.mkdir(exist_ok=True,parents=True)
model='755IU-ID1-Armored'
study=units10/'roughArmed755/id1.py'
corefile=out/'755IU-ID1-WIP.vrm'
center=np.array([0.,931.,868.])
def path(suffix):
    return dest/(model+'-'+suffix)

src=study.read_text(encoding='utf8')
def section(a,b):
    start=src.index(a)
    return src[start:src.index(b,start)]
exec(section('sequence=order','def variant').split('\n',1)[1]+section('def elevation','def pose'),globals())
order=(3,8,9,4,0,5,7,2,6,1)
sequence=order+tuple(range(10))
leaks={i:None for i in (8,4,2,1)}

def study_parts():
    # Carrier geometry only. Keep all original centres, profiles and extents.
    body=section('emission[B]','def optics')+section('def glyph','        lamp=bpy.data.lights')+section('    # Rounded rectangular bottle','# Assemble with Blender')
    # Lower the sampling rate of rounded edges at avatar scale.
    old=Carrier.lathe
    def lathe(self,label,p,rows,mat,axis=Z,N=32,loop=False):
        if label in ('hex seat','rivet') and len(rows)==4:
            # Fasteners are seated at the back. Retain the outer rim, omit the buried bevel.
            rows=[(rows[0][0],rows[1][1]),*rows[2:]]
            if label=='hex seat':rows=[rows[0],(rows[-1][0],rows[1][1])]
        if N>=20:
            N=8 if max(r[1] for r in rows)<14 else (12 if max(r[1] for r in rows)<65 else 20)
        old(self,label,p,rows,mat,axis,N,loop)
    Carrier.lathe=lathe
    import inspect,textwrap
    ns=dict(vars(factory))
    original_line=Carrier.line
    for method in (Carrier.mesh,Carrier.line):
        code=textwrap.dedent(inspect.getsource(method))
        exec(code.replace('segments=3','segments=2 if bevel>=12 else 1').replace('N=12','N=8').replace('np.linspace(0,1,6)','np.linspace(0,1,3)'),ns)
        setattr(Carrier,method.__name__,ns[method.__name__])
    coarse_line=Carrier.line
    def line(self,label,*args):
        return (original_line if label=='graver' else coarse_line)(self,label,*args)
    Carrier.line=line
    palette['Neon']=(.10,.02,.003,.15,.36)
    body=body.replace('N=16','N=8').replace('np.linspace(0,1,9)','np.linspace(0,1,6)')
    env=dict(vars(factory),s=bpy.context.scene)
    exec(body,env)
    assert env['order']==order
    return factory.bones,[pivot for _,_,pivot in env['units']]

def core():
    captured=load()
    materials={}
    doc,_=decode(corefile)
    for n in doc['nodes']:
        if 'mesh' in n:
            idx=doc['meshes'][n['mesh']]['primitives'][0]['material']
            materials[n['name']]=doc['materials'][idx]['name']
    for name,(p,f,_,_) in captured.at(1).items():
        xyz=np.array(p)*1000-[0,0,174.7]
        yield name,xyz,f,materials[name]

def keep_core(data):
    # Cull as complete parts only. Sample 6 orthographic views at 1 mm through
    # the glass and protect the outer shell, crown, markings and glass as well.
    verts=[];indices=[];labels=[]
    keep=set()
    for k,v,f,mat in data:
        if mat==G or np.linalg.norm(v,axis=1).max()>=165 or k.startswith('head ') or 'mark' in k:
            keep.add(k)
        if mat==G:continue
        indices.extend((np.array(f)+len(verts)).tolist())
        verts.extend(v.tolist());labels.extend([k]*len(f))
    tree=BVHTree.FromPolygons(verts,indices,all_triangles=True)
    for axis in range(3):
        for sign in [-1,1]:
            direction=(X,Y,Z)[axis]*sign
            for u in range(-175,176):
                for w in range(-175,176):
                    origin=[u+.24,w+.45]
                    origin.insert(axis,-200*sign)
                    hit=tree.ray_cast(V(origin),direction)
                    if hit[0] is not None:keep.add(labels[hit[2]])
    return keep
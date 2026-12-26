"""LD1. Millimetres in the study frame, metres at the skin boundary."""
import sys, math, struct, json, hashlib
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector as V, Matrix as M, Quaternion as Q
from mathutils.bvhtree import BVHTree
from math import sin,cos,radians as rad,pi
tools=Path(__file__).resolve().parent
units10=tools.parents[1]
sys.path.insert(0,str(units10/'755IU/tools'))
assert sys.argv[-1]=='LD1'
import factory as fac
from factory import X,Y,Z,O,rot,tr,smooth,Carrier,A,B,D,T,P,G,palette,decode
from readback import Source
from capture import Capture
unit='LD1'
model='755IU-LD1-Armored'
scratch=units10.parents[2]/'.cache/units10/armed-d1'
scratch.mkdir(exist_ok=True,parents=True)
dest=scratch/'trial' if 'trial' in sys.argv else units10/'755IU/Armored/LD1'
study=units10/'roughArmed755/armed4.blend'
proof=units10/'fromCodex/Industry-mark/LR-stamp-tool.blend'
corefile=units10/'755IU/LD1/755IU-LD1-WIP.vrm'
center=np.array([0.,0.,790.])
palette['Black ceramic']=(.004,.006,.011,.22,.58)
def path(suffix):return dest/(model+'-'+suffix)
def start():
    fac.start()
    bpy.context.preferences.filepaths.save_version=0
def core():
    cap=Capture(Source())
    doc,_=decode(corefile)
    mats=cap.mats(0)
    for node in doc['nodes']:
        if 'mesh' not in node:continue
        name=node['name']
        prim,=doc['meshes'][node['mesh']]['primitives']
        material=doc['materials'][prim['material']]['name']
        a=mats[cap.bind[name]]
        v=(cap.V[name]@a[:3,:3].T+a[:3,3])[:,[0,2,1]]*[1000,-1000,1000]-[0,0,174.7]
        yield name,v,np.array(cap.F[name]),'Core '+material

def glow(mat):return mat in (T,B,'Core '+T,'Core '+B)
def inventory():
    labels=['LD1-armed','LD1-gatling','LD1-twin','LE2-armed-LD1','LR1-armed-LD1','LR3-armed-LD1']
    with bpy.data.libraries.load(str(study)) as (_,target):target.scenes=labels[:]
    items=[{o['armor_id']:o for o in sc.objects if 'armor_id' in o} for sc in target.scenes]
    assert len(items[0])==418
    for k,o in items[0].items():
        assert all(len(d)==418 and d[k].data==o.data for d in items)
    def pose(o):
        assert o.parent is None
        p,q,s=o.matrix_basis.decompose()
        assert max(abs(u-1) for u in s)<1e-5
        return tr(p*1000,q)
    matrices=[{k:pose(o) for k,o in d.items()} for d in items]
    return items[0],matrices,target.scenes

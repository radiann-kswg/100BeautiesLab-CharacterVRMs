"""7274IS Armed-7. Source geometry in mm, Blender front -Y."""
import sys, math, struct, json, hashlib
from pathlib import Path
import bpy, bmesh, numpy as np
from mathutils import Vector as V, Matrix as M, Quaternion as Q
from mathutils.bvhtree import BVHTree
from math import sin,cos,radians as rad,pi
sys.dont_write_bytecode=True
tools=Path(__file__).resolve().parent

fit=tools.parents[1]
sys.path.insert(0,str(fit.parent/'WIP13'))
from capture import decode,Capture
study,scratch,destination,unit=sys.argv[-4:]
study=Path(study).resolve()
scratch=Path(scratch).resolve()
heights={'82':985,'89':1000,'93':820,'124':720,'189':1000,'225':959,'280':816}
zc=heights[unit]
tag='7274IS'+unit
model=tag+'-Armored'
dest=Path(destination).resolve()/tag
corefile=fit/'Normal-7B/Models'/tag/(tag+'-WIP.vrm')
center=np.array([0.,0.,zc])
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
O=V((0,0,0))
def path(suffix):return dest/(model+'-'+suffix)
def tr(p,q):return M.LocRotScale(V(p),q,None)
def rot(axis,a):return Q(axis,rad(a))
def smooth(f,a,b):
    t=min(1,max(0,(f-a)/(b-a)))
    return t*t*(3-2*t)
def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0

def core():
    cap=Capture(corefile.parent)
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




def glow(mat):return mat in ('Output','Heat','even','odd')
def lamp_keys():return ['even','odd'] if unit=='280' else []
def weights(f):
    if unit!='280':return []
    odd=(min(9,(f+4)//9)%2) if f<88 else 0
    return [1-odd,odd]

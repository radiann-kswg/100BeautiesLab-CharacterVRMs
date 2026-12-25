"""7274IS182/382. Source geometry in mm, Blender front -Y."""
import sys, math, struct, json, hashlib
from pathlib import Path
import bpy, bmesh, numpy as np
from mathutils import Vector as V, Matrix as M, Quaternion as Q
from mathutils.bvhtree import BVHTree
from math import sin,cos,radians as rad,pi
sys.dont_write_bytecode=True
tools=Path(__file__).resolve().parent
units10=tools.parents[1]
sys.path.insert(0,str(units10.parent/'WIP13'))
from capture import decode,Capture
unit=sys.argv[-1]
assert unit in ('182','382')
tag='7274IS'+unit
model=tag+'-Armored'
scratch=units10.parents[2]/'.cache/units10/armed182'/unit
scratch.mkdir(exist_ok=True,parents=True)
dest=(scratch/'test' if 'trial' in sys.argv else tools.parent)/tag
study=units10/'roughArmed/armed.blend'
proof=units10/'fromCodex/Industry-mark/WIP17-mark-proof.blend'
fixed=units10/'fromCodex/Armed-clearance/fixed36.json'
base=Path('D:/Unity UserFile/Codex Cowork Projects/100BeautiesLab-CharacterVRMs/100BeautiesLab-CharacterNative/UnauthedLogica')
corefile=base/'WIP17-FitStudy/Lukka-A/Models'/tag/(tag+'-WIP.vrm')
center=np.array([0.,0.,938.])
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



def glow(mat):
    return mat in ('Output','Heat','Core v2_cyan','Core v2_amber','cn4','ovr') or mat.startswith('carry')

legs=[(-1,-1),(-1,1),(1,1),(1,-1)]
def limb(i,t):
    side='left' if i>0 else 'right'
    return (side+'UpperArm',side+'LowerArm',side+'Hand') if t<0 else (side+'UpperLeg',side+'LowerLeg',side+'Foot')
def points(i,t):
    if t<0:return V((i*354,-93,854)),V((i*220,-409,564))
    return V((i*260,141,803)),V((i*468,317,564))
def lamp_keys():
    return ['carry'+str(j) for j in range(4)]+['cn4','ovr'] if unit=='382' else []
def weights(f):
    # 4 x 21 frames then 6 + 6 output frames. Zero-based.
    return [int(j==f//21) for j in range(4)]+[int(84<=f<90),int(f>=90)] if unit=='382' else []

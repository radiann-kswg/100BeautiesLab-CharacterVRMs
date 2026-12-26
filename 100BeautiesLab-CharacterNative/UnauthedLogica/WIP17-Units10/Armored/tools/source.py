"""7274IS181/381. Source geometry in mm, Blender front -Y."""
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
assert unit in ('181','381')
tag='7274IS'+unit
model=tag+'-Armored'
scratch=units10.parents[2]/'.cache/units10/armed181'/unit
scratch.mkdir(exist_ok=True,parents=True)
dest=(scratch/'test' if 'trial' in sys.argv else tools.parent)/tag
study=units10/'roughArmed/armed.blend'
proof=units10/'fromCodex/Industry-mark/WIP17-mark-proof.blend'
fixed=units10/'fromCodex/Armed-clearance/fixed36.json'
base=Path('D:/Unity UserFile/Codex Cowork Projects/100BeautiesLab-CharacterVRMs/100BeautiesLab-CharacterNative/UnauthedLogica')
corefile=base/('WIP16/series16' if unit=='181' else 'WIP17-FitStudy/Pilot-381')/tag/(tag+'-WIP.vrm')
center=np.array([0.,0.,939.])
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


def reduce_frame(v,f):
    pts,idx=np.unique(v,axis=0,return_inverse=True)
    me=bpy.data.meshes.new('Reduction')
    me.from_pydata(pts.tolist(),[],idx.ravel()[f].tolist());me.update()
    obj=bpy.data.objects.new('Internal',me)
    bpy.context.scene.collection.objects.link(obj)
    mod=obj.modifiers.new('Internal tessellation','DECIMATE')
    mod.ratio=.35
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ev.data
    m.calc_loop_triangles()
    result=np.array([p.co for p in m.vertices]),np.array([t.vertices[:] for t in m.loop_triangles])
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(me)
    return result

def reduced(name):
    return 'hip drive' in name or 'core frame' in name

def glow(mat):
    return mat in ('Lamp','Output','Heat','Core v2_cyan','Core v2_amber') or mat.startswith('Select')

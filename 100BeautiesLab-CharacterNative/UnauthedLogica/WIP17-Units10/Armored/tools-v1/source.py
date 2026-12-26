"""7274IS82/89/189. Source geometry in mm, Blender front -Y."""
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
assert unit in ('82','89','189')
tag='7274IS'+unit
model=tag+'-Armored'
scratch=units10.parents[2]/'.cache/units10/armed-v1'/unit
scratch.mkdir(exist_ok=True,parents=True)
dest=(scratch/'candidate' if 'trial' in sys.argv else tools.parent)/tag
study=units10/'roughArmed2/r1/r1.blend'
base=Path('D:/Unity UserFile/Codex Cowork Projects/100BeautiesLab-CharacterVRMs/100BeautiesLab-CharacterNative/UnauthedLogica')
corefile=base/'WIP17-FitStudy/Normal-7B/Models'/tag/(tag+'-WIP.vrm')
cz=985 if unit=='82' else 1000
height=1540.3 if unit!='89' else 1540
center=np.array([0.,0.,float(cz)])
travel=490
sides=[('left',1),('right',-1)]
feet=['rightFoot','leftFoot']+([] if unit=='82' else ['rightHand','leftHand'])
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
O=V((0,0,0))
direction=Y
def hinge(i):return V((210*i,240,cz))
def field(i):
    if unit=='82':return ('Blank insignia field', -Y, X, V((i*456,-184,1160)))
    return ('Shoulder',X*i,Y*i,V((i*465,-103,1195)))
def path(suffix):return dest/(model+'-'+suffix)
def tr(p,q):return M.LocRotScale(V(p),q,None)
def rot(axis,a):return Q(axis,rad(a))
def smooth(f,a,b):
    t=min(1,max(0,(f-a)/(b-a)))
    return t*t*(3-2*t)
def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'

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


def reduce_frame(v,f,name):
    pts,idx=np.unique(v.round(3),axis=0,return_inverse=True)
    faces=idx.ravel()[f]
    a,b,c=pts[faces].transpose(1,0,2)
    faces=faces[np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-6]
    if not len(faces):return v,f
    me=bpy.data.meshes.new('Reduction')
    me.from_pydata(pts.tolist(),[],faces.tolist());me.update()
    obj=bpy.data.objects.new('Internal',me)
    bpy.context.scene.collection.objects.link(obj)
    mod=obj.modifiers.new('Internal tessellation','DECIMATE')
    mod.ratio={'82':.86,'89':.76,'189':.46}[unit]
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ev.data
    m.calc_loop_triangles()
    result=np.array([p.co for p in m.vertices]),np.array([t.vertices[:] for t in m.loop_triangles])
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(me)
    return result

def reduced(name,n):
    return n>(980 if unit=='189' else 650) and 'LTI' not in name and 'Brand' not in name
def glow(mat):
    return mat in ('Output','Heat','Signal','Core v2_cyan','Core v2_amber')
def lamp_keys():return []
def weights(f):return []

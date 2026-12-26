"""7274IS00/07/11. Source geometry in mm, Blender front -Y."""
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
assert unit in ('00','07','11')
tag='7274IS'+unit
model=tag+'-Armored'
scratch=units10.parents[2]/'.cache/units10/armed-v3'/unit
scratch.mkdir(exist_ok=True,parents=True)
dest=(scratch/'candidate' if 'trial' in sys.argv else tools.parent)/tag
study=units10/'roughArmed2/r2/r2.blend'
base=Path('D:/Unity UserFile/Codex Cowork Projects/100BeautiesLab-CharacterVRMs/100BeautiesLab-CharacterNative/UnauthedLogica')
corefile=base/'WIP16/series16'/tag/(tag+'-WIP.vrm')
cz,height={'00':(974,1450),'07':(862,1470),'11':(976,1430)}[unit]
center=np.array([0.,0.,float(cz)])
travel=530
sides=[('left',1),('right',-1)]
feet={'00':['rightHand','rightFoot','leftHand','leftFoot'],'07':['rightFoot','leftFoot'],'11':['leftFoot','RearFoot','rightFoot']}[unit]
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
O=V((0,0,0))
direction=Y
def hinge(i):return V((200*i,225,cz))
def station(j):
    i,h=(-1,1)[j//2],(-1,1)[j%2]
    return V((594*i,330*h,978)),rot(Z,i*(12 if h<0 else 168))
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
    mod.ratio={'00':.525,'07':.755,'11':.705}[unit]
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ev.data
    m.calc_loop_triangles()
    result=np.array([p.co for p in m.vertices]),np.array([t.vertices[:] for t in m.loop_triangles])
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(me)
    return result

def reduced(name,n):
    return n>1200 and 'LTI' not in name
def glow(mat):
    return mat in ('Output','Heat','Core v2_cyan','Core v2_amber')
def lamp_keys():return []
def weights(f):return []

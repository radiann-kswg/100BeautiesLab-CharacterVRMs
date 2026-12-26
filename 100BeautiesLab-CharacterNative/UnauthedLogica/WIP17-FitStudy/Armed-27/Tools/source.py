"""Armed-27. Source geometry in mm, Blender front -Y."""
import sys, math, struct, json, hashlib
from pathlib import Path
import bpy, bmesh, numpy as np
from mathutils import Vector as V, Matrix as M, Quaternion as Q
from mathutils.bvhtree import BVHTree
from math import sin,cos,radians as rad,pi
sys.dont_write_bytecode=True
tools=Path(__file__).resolve().parent
base=tools.parents[2]
units10=base/'WIP17-Units10'
sys.path.insert(0,str(base/'WIP13'))
from capture import decode,Capture
unit=sys.argv[-1]
tag='7274IS'+unit
model=tag+'-Armored'
scratch=tools.parents[4]/'.cache/wip17/detail27'
dest=(scratch/'trial' if 'trial' in sys.argv else tools.parent/'Models')/tag
series,offset,cz,height={
'05':(4,-2550,955,1500),'06':(4,0,815,1460),'14':(4,2550,952,1450),
'93':(2,2670,820,1460),'124':(2,5340,720,1460),
'225':(1,2200,959,1550),'280':(1,4400,816,1470),
'20':(3,-4400,940,1500),'27':(3,-2200,848,1480),'30':(3,0,450,1500),
'112':(3,2200,650,1420),'273':(3,4400,845,1530)}[unit]
study=units10/f'roughArmed2/r{series}/r{series}.blend'
corefile=base/('WIP16/series16' if series>=3 else 'WIP17-FitStudy/Normal-7B/Models')/tag/(tag+'-WIP.vrm')
center=np.array([0.,0.,float(cz)])
travel=490
sides=[('left',1),('right',-1)]
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
O=V((0,0,0))
direction=Y
def hinge(i):return V((210*i,240,cz))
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
    mod.ratio=min(1.,ratio)
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ev.data
    m.calc_loop_triangles()
    result=np.array([p.co for p in m.vertices]),np.array([t.vertices[:] for t in m.loop_triangles])
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(me)
    return result

ratio=1.
def reduced(name,n):
    return ratio<.999 and n>450 and not any(k in name for k in ('LTI','Brand','Stamp','Mark','Logo'))
def glow(mat):return mat in ('Output','Heat','Logic','Core v2_cyan','Core v2_amber') or mat in lamp_keys()
def lamp_keys():return {'27':['leaf0','leaf1','leaf2'],'280':['even','odd']}.get(unit,[])
def weights(f):
    if unit=='27':return [int(not (32*i+2<=f<=32*i+28)) for i in range(3)]
    if unit=='280':
        a=sum(f>=4+j*9 for j in range(9)) if f<89 else 0
        return [int(a%2==0),a%2]
    return []

# A continuous pitch line over the crown, with a recessed return path.
PALLETS=31
def link(j):
    points=np.array([(381,1242),(381,1351),(201,1535),(-227,1535),(-452,1353),(-410,1304),(-200,1471),(165,1471),(323,1326),(323,1242)],float)
    path=[]
    for k,b in enumerate(points):
        a,c=points[k-1],points[(k+1)%len(points)]
        a=b+(a-b)*min(.48,54/np.linalg.norm(a-b))
        c=b+(c-b)*min(.48,54/np.linalg.norm(c-b))
        for t in np.linspace(0,1,17):path.append(a*(1-t)**2+2*t*(1-t)*b+c*t*t)
    path=np.array(path+[path[0]])
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    def point(f):return V((0,*(np.interp((f/PALLETS%1)*d[-1],d,path[:,i]) for i in range(2))))
    v=point(j+.28)-point(j-.28)
    return point(j),-math.atan2(v.y,v.z)

if series==4:
    pivot=V((0,812,988)) if unit=='06' else V((0,-217,cz+224))
    direction=Z if unit=='06' else -Y
    if unit=='06':travel=560
def spin(f):return Q(X,-4*pi*f/95)

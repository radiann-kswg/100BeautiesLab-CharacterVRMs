"""LE2, LR1 and LR3. Millimetres in the study frame, metres at the skin boundary."""
import sys, math, struct, json, hashlib
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector as V, Matrix as M, Quaternion as Q
from mathutils.bvhtree import BVHTree
from math import sin,cos,radians as rad,pi
tools=Path(__file__).resolve().parent
units10=tools.parents[1]
sys.path.insert(0,str(units10/'755IU/tools'))
unit=sys.argv[-1]
assert unit in ('LE2','LR1','LR3')
import factory as fac
from factory import X,Y,Z,O,rot,tr,smooth,Carrier,A,B,D,T,P,G,palette,decode
from readback import Source
from capture import Capture
model=f'755IU-{unit}-Armored'
scratch=units10.parents[2]/'.cache/units10/armed-d2'/unit
scratch.mkdir(exist_ok=True,parents=True)
dest=scratch/'trial' if 'trial' in sys.argv else units10/'755IU/Armored'/unit
study=units10/'roughArmed755/armed4.blend'
proof=units10/'fromCodex/Industry-mark/LR-stamp-tool.blend'
corefile=units10/f'755IU/{unit}/755IU-{unit}-WIP.vrm'
center=np.array([0.,0.,915.])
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


ld=units10/'755IU/Armored/LD1'
guest=np.array([0.,430.,915.])
wrist={'LE2':-703,'LR1':-558,'LR3':-648}[unit]
legs={'LE2':[220,367],'LR1':[208,331],'LR3':[204,255,373,424]}[unit]
feet=['rightFoot','leftFoot'] if unit!='LR3' else ['rightFoot','RearR','leftFoot','RearL']
forks={307:('R',-1),316:('R',1),422:('L',-1),431:('L',1)}
def fork(h,j):return 'Fork'+h+('Front' if j<0 else 'Back')
def glow(mat):return mat in (T,B,'Core '+T,'Core '+B,'Heater') or mat in lamps
lamps={'in'+str(i):B for i in range(4 if unit=='LR3' else 8)}
if unit=='LR3':lamps.update({'sum'+str(i):B for i in range(4)})
lamps.update({'out'+str(i):T for i in range(1 if unit=='LR3' else 2)})
for k,b in lamps.items():palette[k]=(*(v*.08 for v in palette[b][:3]),0,1)
palette['Heater']=(.54,.29,.075,.55,.38)
def signals(f):
    if unit=='LE2':
        return [int(4+5*j<=f<56) for j in range(8)]+[int(f<4 or f>=95),int(f<24 or f>=95)]
    if unit=='LR1':
        a=[int(6+7*(j%4)<=f<66) for j in range(8)]
        return a+[int(not (a[j]*a[j+1] or a[j+2]*a[j+3])) for j in (0,4)]
    return [int(4+13*j<=f<82) for j in range(4)]+[int(55+4*j<=f<82) for j in range(4)]+[int(70<=f<82)]

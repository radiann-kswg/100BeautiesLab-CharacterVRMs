"""Repeat ServiceStrong's four B load cases per upper side, using the actual shape."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'ServiceStrong'))
from bending import *
D=Path(__file__).resolve().parent
def run():
 a=Unit('30','ServiceFit');result=[]
 out=D/'stress.json'
 a.r=Rig(path('30',D/'Models'))
 a.p={p['name']:p for p in a.r.parts};a.sk=a.r.skin(a.r.interpolate(T))
 a.label['edition']='SeatBrake'
 import analysis,bending
 # Repeat original grid choices and also refine both tetrahedron volume limits.
 def refine(ms,vol,*args,**kw):
  return mesh(ms,vol*.70,*args,**kw)
 for label in ['coarse','fine','refined']:
  for s in 'LR':
   analysis.mesh=bending.mesh=refine if label=='refined' else mesh
   rows=bending.bending(a,s,'490',label!='coarse')
   for row in rows:row['mesh']=label
   result+=rows
   print(s,label,{k:round(max(q['peak_MPa'] for q in rows if q['part']==k),3) for k in set(q['part'] for q in rows)},flush=True)
   save(out,dict(input=a.r.sha,results=result))
if __name__=='__main__':run()

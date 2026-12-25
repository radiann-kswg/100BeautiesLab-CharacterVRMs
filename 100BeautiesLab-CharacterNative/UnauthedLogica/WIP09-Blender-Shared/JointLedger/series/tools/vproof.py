"""python vproof.py <WIP13 folder> <folder> <unit>...: read the written VRM back: radius at frame 1/205 from (0,0,174.7), floor, height, round trip, scale; writes proof-<unit>.json"""
import sys,json,numpy as np
try: import bpy   # gives mathutils outside Blender
except ImportError: pass
from pathlib import Path
sys.path.insert(0,sys.argv[1]);from capture import read_rig;import hashlib
for n in sys.argv[3:]:
    r=Path(sys.argv[2])/('7274IS'+n);nodes,bind,V,F,mats=read_rig(r);M={f:mats(f-1) for f in(1,40,88,118,166,205)};P={}
    for f in M: P[f]=np.vstack([(v@M[f][bind[k]][:3,:3].T+M[f][bind[k]][:3,3])[:,[0,2,1]]*[1000,-1000,1000] for k,v in V.items()])
    o=dict(unit=n,sha256=hashlib.sha256((r/(r.name+'-WIP.vrm')).read_bytes()).hexdigest(),meshes=len(V),triangles=sum(len(f) for f in F.values()),radius=[round(float(np.linalg.norm(P[f]-[0,0,174.7],axis=1).max()),3) for f in(1,205)],floor=round(float(P[88][:,2].min()),2),height=round(float(np.ptp(P[88][:,2])),2),round_trip=round(float(max(np.abs(P[1]-P[205]).max(),np.abs(P[40]-P[166]).max(),np.abs(P[88]-P[118]).max())),4),scale=round(float(max(np.abs(np.linalg.norm(m[:3,:3],axis=0)-1).max() for m in M[40].values())),7))
    (Path(sys.argv[2])/('proof-%s.json'%n)).write_text(json.dumps(o));print(o)

"""Test the actual centre line at full extension, not the oblique silhouette."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from readback import *
from mathutils.bvhtree import BVHTree
assert n=='LD1'
cap=load()
parts=cap.at(88)
trees={k:BVHTree.FromPolygons(v,f,all_triangles=True) for k,(v,f,_,_) in parts.items()}
for radius in (0,10,20,25,30,35):
    blocked=set()
    for i in range(24):
        p=V((radius*cos(i*pi/12)*.001,-1,.35+radius*sin(i*pi/12)*.001))
        for k,t in trees.items():
            if t.ray_cast(p,Y)[0] is not None:blocked.add(k)
    print(radius,sorted(blocked))
    if radius<=25:assert not blocked


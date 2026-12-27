"""Split visor into two moving lips on one rigid carrier. Units mm at F1."""
import numpy as np
from pads import triangulate

def plane(mesh,y,side):
    result=[];segments=[]
    for face in mesh:
        q=[];cut=[]
        for a,b in zip(np.roll(face,1,axis=0),face):
            da=(a[1]-y)*side;db=(b[1]-y)*side
            if da*db<0:
                v=a+(b-a)*da/(da-db)
                v[1]=y
                q.append(v);cut.append(v[[0,2]])
            if db>=0:q.append(b)
        if q:result.extend(triangulate(q))
        if cut:segments.append(cut)
    # The visor is open behind the eyes. Return each exposed edge locally instead
    # of spanning the aperture with triangles across the hollow back.
    for a,b in segments:
        lip=np.array([0.,-.22])
        for points in ([a,b,b+lip],[a,b+lip,a+lip]):
            verts=np.array([[x,y,z] for x,z in points])
            normal=np.cross(verts[1]-verts[0],verts[2]-verts[0])[1]
            if abs(normal)<1e-9:continue
            if normal*side>0:verts=verts[::-1]
            result.append(np.c_[verts,np.tile([0,-side,0],(3,1))])
    return np.array(result)

def divide(t):
    a=4.65;b=23.08
    mid=plane(plane(t,a+.015,1),b-.015,-1)
    bands=np.concatenate([plane(t,a-.015,-1),plane(t,b+.015,1)])
    return mid,bands

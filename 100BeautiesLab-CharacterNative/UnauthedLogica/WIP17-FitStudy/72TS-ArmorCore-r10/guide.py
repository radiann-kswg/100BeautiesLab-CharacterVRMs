"""Illustrate candidate telescopes in the exploded view only. Millimetres."""
from collections import defaultdict
import numpy as np
from mathutils.bvhtree import BVHTree


def assemblies(world,frame):
    surfaces = defaultdict(list)
    for name,v,f,m,uv in world(frame):
        surfaces[name].append(v[f])
    surfaces = {n:np.vstack(t) for n,t in surfaces.items()}
    body = [n for n in surfaces if not n.startswith("Armor__")]
    def build(names):
        t = np.vstack([surfaces[n] for n in names])
        tags = np.repeat(names,[len(surfaces[n]) for n in names])
        tree = BVHTree.FromPolygons(t.reshape(-1,3).tolist(),np.arange(t.size//3).reshape(-1,3).tolist(),
                                    all_triangles=True)
        return tree,tags
    tree,tags = build(body)
    skins,labels = build([n for n in surfaces if n not in body])
    for name,faces in surfaces.items():
        if not name.startswith("Armor__"):
            continue
        # Use the inside rim at the central latitude, on an actual triangle.
        pts = faces.reshape(-1,3)
        unique = np.unique(pts,axis=0)
        rhs = np.linalg.lstsq(2*(unique[1:]-unique[0]),(unique[1:]**2-unique[0]**2).sum(1),rcond=None)[0]
        # Fit above mixes the two radii slightly. Use face normals to
        # distinguish the inside of the panel from the turned-over rim.
        a,b,c = faces.transpose(1,0,2)
        normal = np.cross(b-a,c-a)
        center = faces.mean(1)
        inner = center[np.sum(normal*(center-rhs),axis=1)<-1.e-3]
        targets = inner[np.linalg.norm(inner-inner.mean(0),axis=1).argsort()]
        for seat in targets[::max(1,len(targets)//20)]:
            dest,_,ix,dist = tree.find_nearest(seat.tolist())
            if dist<8:
                continue
            start = np.array(dest)
            axis = (seat-start)/dist
            hit,_,index,length = skins.ray_cast(start.tolist(),axis.tolist(),dist+.05)
            if hit is None or labels[index]!=name or abs(dist-length)>.05:
                continue
            yield name,str(tags[ix]),start,seat
            break


def cylinders(start,end):
    length = np.linalg.norm(end-start)
    axis = (end-start)/length
    u = np.cross(axis,np.eye(3)[np.argmin(abs(axis))])
    u /= np.linalg.norm(u)
    v = np.cross(axis,u)
    angles = np.arange(16)*np.pi/8
    ring = np.cos(angles[:,None])*u+np.sin(angles[:,None])*v
    # Paired shoulders at the two ends, bright sleeve at the change in section.
    knots = [(0.,.045,5.4,3),(.045,.075,5.4,6),(.075,.43,3.4,2),(.43,.47,4.2,3),
             (.47,.5,4.2,5),(.5,.76,2.6,3),(.76,.79,3.3,2),(.79,.96,2.0,5),(.96,1.,4.3,6)]
    for a,b,r,m in knots:
        pts = np.vstack([start+(end-start)*s+ring*r*min(1.,length/27) for s in (a,b)])
        fs = [(i,(i+1)%16,(i+1)%16+16,i+16) for i in range(16)]
        fs += [tuple(range(15,-1,-1)),tuple(range(16,32))]
        yield pts,fs,m

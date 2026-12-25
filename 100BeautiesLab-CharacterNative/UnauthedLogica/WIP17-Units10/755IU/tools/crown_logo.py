"""Emboss the author's seven filled SVG paths on the spherical crown, in mm."""
import re
import xml.etree.ElementTree as ET
from mathutils.geometry import delaunay_2d_cdt
from factory import D, V, here, sqrt

WIDTH = 60
CENTER = 36
SOURCE = here.parents[1]/'logo/LogicheskiyRomantica_Industry.svg'


def outline(path):
    tokens = iter(re.findall(r'[A-Za-z]|-?[0-9.]+', path.attrib['d']))

    def point():
        return V((float(next(tokens))-258.95, 244.25-float(next(tokens))))*(WIDTH/461.1)

    assert next(tokens) == 'M'
    points = [point()]
    for op in tokens:
        if op == 'Z':
            break
        if op == 'L':
            a,b = points[-1],point()
            steps = 1+int((a-b).length/2)
            points.extend(a.lerp(b,i/steps) for i in range(1,steps+1))
        else:
            assert op == 'C'
            a, b, c, d = points[-1], point(), point(), point()
            for j in range(1, 17):
                t = j/16
                u = 1-t
                points.append(a*u**3 + b*(3*t*u*u) + c*(3*t*t*u) + d*t**3)
    if (points[-1]-points[0]).length < .0001:
        points.pop()
    return points


def emboss(cap):
    paths = ET.parse(SOURCE).findall('{http://www.w3.org/2000/svg}path')
    assert len(paths) == 7
    for path in paths:
        pts = outline(path)
        # Fill with a fine interior grid so long triangles cannot bridge the dome.
        if sum(a.x*b.y-a.y*b.x for a,b in zip(pts,pts[1:]+pts[:1])) < 0:
            pts.reverse()
        border = list(range(len(pts)))
        grid = [V((x,y)) for y in range(-25,26,2) for x in range(-30,31,2)]
        verts, _, tris, _, _, origins = delaunay_2d_cdt(pts+grid, [], [border], 0, .00001, True)
        tris = [t for t, ids in zip(tris, origins) if ids]
        edges = set()
        for tri in tris:
            for a, b in zip(tri, tri[1:]+tri[:1]):
                if (b,a) in edges:
                    edges.remove((b,a))
                else:
                    edges.add((a,b))
        used = sorted(set(i for tri in tris for i in tri))
        idx = {v:i for i,v in enumerate(used)}
        count = len(used)
        vs = []
        for offset in (-.19,.26):
            for i in used:
                x,y = verts[i]
                y += CENTER
                vs.append((x,y,sqrt(166**2-x*x-y*y)-166+offset))
        assert max(v[2] for v in vs) < 0
        faces = [tuple(idx[i]+k for i in tri) for tri in tris for k in (0,count)]
        faces.extend((idx[a],idx[b],idx[b]+count,idx[a]+count) for a,b in edges)
        cap.mesh('logo '+path.attrib['id'], vs, faces, D)


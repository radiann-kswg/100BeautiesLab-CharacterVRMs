"""4052 single-vertex interference examples in the wheel's local frame (mm)."""
from math import atan2, cos, degrees, hypot, radians, sin
import hashlib
import json
import struct
from pad_review import ARM, BASE, plates


def section(a,b,c):
    # Vertical line through the local origin. Solve barycentric coordinates in XY.
    (u,v,w),(p,q,h),(x,y,z) = a,b,c
    s,t,r = p*y-q*x, x*v-y*u, u*q-v*p
    total = s+t+r
    if abs(total)>1e-9 and min(s/total,t/total,r/total)>=-1e-8:
        return (s*w+t*h+r*z)/total


class Clip:
    def __init__(self,path):
        self.raw = path.read_bytes()
        size, = struct.unpack_from('<I',self.raw,12)
        self.start = 28+size
        self.g = json.loads(self.raw[20:20+size])
        self.nodes = {n['name']:n for n in self.g['nodes']}
        clip = next(a for a in self.g['animations'] if a['name']=='CoreDeploy')
        self.keys = {(self.g['nodes'][c['target']['node']]['name'],c['target']['path']):
                     clip['samplers'][c['sampler']] for c in clip['channels']}

    def data(self,index):
        a = self.g['accessors'][index]
        v = self.g['bufferViews'][a['bufferView']]
        assert 'byteStride' not in v
        code = '<'+str(dict(SCALAR=1,VEC3=3,VEC4=4)[a['type']])+{5126:'f',5123:'H',5125:'I'}[a['componentType']]
        offset = self.start + v.get('byteOffset',0) + a.get('byteOffset',0)
        return list(struct.iter_unpack(code,memoryview(self.raw)[offset:offset+a['count']*struct.calcsize(code)]))

    def pose(self,n,k,default):
        if (n,k) not in self.keys:
            return self.nodes[n].get(k,default)
        s = self.keys[n,k]
        assert s['interpolation']=='STEP'
        i = max(i for i,(time,) in enumerate(self.data(s['input'])) if time<=4.25)
        return self.data(s['output'])[i]

    def shape(self,n,j):
        x,y,z,w = self.pose(n,'rotation',[0,0,0,1])
        tx,ty,tz = self.pose(n,'translation',[0,0,0])
        def local(u,v,k):
            a,b,c = 2*(y*k-z*v),2*(z*u-x*k),2*(x*v-y*u)
            i = (u+w*a+y*c-z*b+tx)*1000
            l = (v+w*b+z*a-x*c+ty)*1000
            return (*[(i,l),(l,-i),(-i,-l),(-l,i)][j],(k+w*c+x*b-y*a+tz)*1000)
        prim = self.g['meshes'][self.nodes[n]['mesh']]['primitives']
        vertices = []
        faces = []
        for p in prim:
            start = len(vertices)
            vertices.extend(local(*v) for v in self.data(p['attributes']['POSITION']))
            indices = (start+i for i, in self.data(p['indices']))
            faces.extend(zip(indices,indices,indices))
        return vertices,faces


def check():
    source = ARM/'4052'/'CoreDeploy.glb'
    actual = source.exists()
    if not actual:
        source = BASE/'72TS-Normal-Detail-r08/4052/72TS4052-CoreDeploy205-r08.glb'
    m = Clip(source)
    panels,meta = plates('4052')
    sha = hashlib.sha256(m.raw).hexdigest()
    if not actual:
        assert sha == meta['source']
    seats = json.loads((ARM/'4052/seats.json').read_bytes())
    out = dict(source=source.relative_to(BASE).as_posix(),sha=sha,direct_glb=actual,wheels=[])
    for j in range(4):
        n = f'Fender{j}_1'
        u = f'Wheel{j}__sole0__3'
        sole,_ = m.shape(u,j)
        x,y,z = max(sole,key=lambda p:(round(hypot(p[0]-212,p[2]-69),5),p[1]))
        top = 69+hypot(x-212,z-69)
        dz = seats[n]['offset'][2]
        if actual:
            raw,faces = m.shape('Armor__'+n,j)
            v = [(a-212,b-y,c) for a,b,c in raw]
        else:
            raw,faces = next((p,f) for tag,p,f in panels if tag=='Armor__'+n)
            angle = radians((113+176.6)/2)
            c,s = cos(angle),sin(angle)
            xy = [(a,b,h) for a,b,h in raw]
            for _ in range(j):
                xy = [(b,-a,h) for a,b,h in xy]
            v = [(c*a-s*h,b-5-y,s*a+c*h-173.7+149+dz) for a,b,h in xy]
        heights = sorted({round(h,6) for face in faces if
                         (h:=section(*(v[i] for i in face))) is not None})
        assert len(heights)==2
        out['wheels'].append(dict(panel=n,sole=u,offset_z=dz,local_start=[x,y,z],
                                  angle_deg=-degrees(atan2(x-212,z-69)),local_end=[212,y,top],
                                  surface_z=heights,inside=heights[0]<top<heights[1],
                                  z_overlap=top-heights[0]))
    return out


if __name__=='__main__':
    print(json.dumps(check(),indent=2))

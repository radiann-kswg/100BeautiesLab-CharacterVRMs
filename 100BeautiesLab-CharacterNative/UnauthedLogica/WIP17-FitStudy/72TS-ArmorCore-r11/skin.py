"""Relief on the original plate grids, mm. Buried interfaces are welded, not doubled."""
from collections import Counter,defaultdict
import numpy as np

IRON,DARK,GOLD = 3,4,5


def check_mesh(mm,faces):
    f = np.vstack(list(faces.values())).astype(int)
    edges = f.ravel()*len(mm)+np.roll(f,-1,1).ravel()
    reverse = (edges%len(mm))*len(mm)+edges//len(mm)
    assert np.array_equal(np.sort(edges),np.sort(reverse)) and len(np.unique(edges))==len(edges)
    a,b,c = mm[f].transpose(1,0,2)
    n = np.cross(b-a,c-a)
    assert np.linalg.norm(n,axis=1).min()>1.e-7 and np.sum(a*n)>0
    return len(f)


def detail(spec,points,faces,anchor,stats):
    name,az,span,top,base,mat = spec
    cap = name=="Crown"
    w,h = (144,19) if cap else (int(span/2.5)+2,int((base-top)/2.4)+2)
    size = w*h
    assert len(points)==2*size+2*cap
    # Keep the complete lining, outer grid, return edges and marked dial.
    # The bottom of the cuts is 0.40 mm above the lining (0.80 mm deep).
    outer = points[:size].reshape(h,w,3)
    inner = points[size:size*2].reshape(h,w,3)
    vertices = list(points)
    colors = defaultdict(list)
    todo = {}
    def put(m,a,b,c,d=None):
        colors[m].append((a,b,c))
        if d is not None:
            colors[m].append((a,c,d))
    for m,f in faces.items():
        for tri in f:
            if max(tri)<size:
                todo.setdefault((tri[0]%w,tri[0]//w),[]).append((m,tri))
            else:
                put(m,*tri)
    assert all(len(v)==2 for v in todo.values())
    def layer(x,y,z):
        i,j = min(int(x),w-2),min(int(y),h-2)
        u,v = x-i,y-j
        def point(buf):
            return ((1-max(u,v))*buf[j,i]+min(u,v)*buf[j+1,i+1]+
                    abs(u-v)*buf[j+(v>u),i+(u>v)])
        index = len(vertices)
        vertices.append(point(outer)*(1-z/1.2)+point(inner)*(z/1.2))
        return index
    def bridge(old,new,m):
        assert len(old)==len(new)
        for i in range(len(old)):
            put(m,old[i-1],old[i],new[i],new[i-1])
    def area(i,j,dx,dy):
        for u in range(i,i+dx):
            for v in range(j,j+dy):
                todo.pop((u,v))
        return [j*w+i,(j+1)*w+i]+[(j+1)*w+k for k in range(i+1,i+dx+1)]+[j*w+k for k in range(i+dx,i,-1)]
    def fastener(i,j):
        mat0 = todo[i,j][0][0]
        edge = area(i,j,1,1)
        # An actual counterbore, washer, chamfered head and hex recess.
        width = np.linalg.norm(outer[j,i+1]-outer[j,i])
        height = np.linalg.norm(outer[j+1,i]-outer[j,i])
        radius = min(2.51,width*.44,height*.44)
        def ring(scale,depth,hexagon=False):
            r = radius*scale
            return [layer(i+.5-np.cos(t)*r*k/width,j+.5+np.sin(t)*r*k/height,depth)
                    for a,t in enumerate(np.arange(12)*np.pi/6-np.pi/4)
                    for k in [np.cos(np.pi/6) if hexagon and a%2 else 1.]]
        prev = ring(1.,.07)
        for k in range(4):
            a,b,c,d = (prev[(3*k+n)%12] for n in range(4))
            ll,rr = edge[k],edge[(k+1)%4]
            put(mat0,ll,rr,c,b)
            put(mat0,ll,b,a)
            put(mat0,rr,d,c)
        for scale,z,m,hexagon in [(.91,.68,IRON,0),(.78,.68,DARK,0),(.78,.24,IRON,0),
                                    (.67,.05,GOLD,0),(.34,.05,GOLD,1),(.31,.40,IRON,1)]:
            new = ring(scale,z,hexagon)
            bridge(prev,new,m)
            prev = new
        center = layer(i+.5,j+.5,.40)
        for index in range(12):
            put(DARK,prev[index-1],prev[index],center)
        stats["bolts"] += 1
    def recess(i,j,width,kind):
        color = todo[i,j][0][0]
        edge = area(i,j,width,1)
        def rectangle(x,y,z):
            lower = [layer(q,j+y,z) for q in np.linspace(i+x,i+width-x,width+1)]
            upper = [layer(q,j+1-y,z) for q in np.linspace(i+x,i+width-x,width+1)]
            return [lower[0]]+upper+lower[:0:-1]
        if kind=="groove":
            steps = [(.07,.355,.025,color),(.16,.425,.80,IRON)]
        elif kind=="port":
            steps = [(.17,.16,.03,color),(.26,.27,.66,IRON),(.32,.38,.78,DARK)]
        else:
            steps = [(.09,.045,.04,color),(.24,.165,.09,IRON),
                     (.29,.22,.64,GOLD),(.38,.30,.64,DARK)]
        for x,y,z,m in steps:
            new = rectangle(x,y,z)
            bridge(edge,new,m)
            edge = new
        a = [edge[0]]+edge[-1:width+1:-1]
        b = edge[1:width+2]
        assert len(a)==len(b)==width+1
        for k in range(width):
            fill = 8 if kind=="window" else DARK
            put(fill,a[k],b[k],b[k+1],a[k+1])
        stats[kind] += 1
    if cap:
        # Work on the metallic band alone. All serial facets and UVs survive.
        for i in range(4,w,12):
            fastener(i,h-3)
    else:
        for i in (2,w-4):
            fastener(i,3)
            fastener(i,4)
        if name.startswith("Scissor"):
            for row in (7,h//2-2,h//2+1,h-5):
                recess(1,row,w-3,"groove")
            recess(3,10,w-7,"window")
            for row in (19,20,21):
                recess(3,row,w-7,"port")
            for i in (2,w-4):
                fastener(i,23)
        elif name.startswith("Shoulder"):
            for row in (2,8):
                recess(1,row,w-3,"groove")
            for col in (6,w-12):
                for row in (4,5,6):
                    recess(col,row,5,"port")
            recess(w//2-3,5,5,"window")
            for i in (13,w-15):
                fastener(i,5)
        elif name.startswith("Contact"):
            for row in (6,h-4):
                recess(1,row,w-3,"groove")
            if name.endswith("_1"):
                recess(4,9,5,"window")
                for i in (2,w-4):
                    fastener(i,9)
            else:
                for row in (8,9,10):
                    recess(4,row,5,"port")
        else:
            # Leave the contact zones of the docking shoes clear.
            for row in (7,h-6):
                recess(1,row,w-3,"groove")
            if name.endswith("_1"):
                recess(4,9,5,"window")
            else:
                for row in (8,9,10):
                    recess(4,row,5,"port")
    for items in todo.values():
        for m,f in items:
            put(m,*f)
    v = np.asarray(vertices)
    # Retain the interior, while allowing for float32 rounding on the nominal R174.9.
    norm = np.linalg.norm(v+anchor,axis=1)
    assert norm.max()<174.9001
    v = (v+anchor)*np.minimum(1.,174.899975/norm)[:,None]-anchor
    stats["armor_triangles"] += check_mesh(v,colors)
    return v,colors

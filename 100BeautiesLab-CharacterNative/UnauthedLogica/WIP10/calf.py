"""Curved shin leaves, guard guides, and panel trim for the 12 vertical-shaft bodies."""
from math import radians,cos,sin,hypot

from mathutils.bvhtree import BVHTree
def seat_distance(j,beta,pivot,direction,key):
    # Sweep along the final seat normal, including the spring, radiator and heel fittings.
    bounds=[]
    for n,(verts,f,_) in original.items():
        if not n.startswith(key+' '):continue
        if min(verts[:,2])>pivot.z+54 or max(verts[:,2])<pivot.z-55:continue
        bounds.append(BVHTree.FromPolygons(verts.tolist(),f.tolist(),all_triangles=True))
    grid=[math.asin(143/174)+i*(math.asin(173.98/174)-math.asin(143/174))/13 for i in range(14)]
    faces=[(k,k+1,k+18,k+17) for i in range(13) for h in range(16) for k in [17*i+h]]
    r=174.45-1.30*j
    turn=(rot('Z',beta)@rot('Y',-72.4)).to_3x3()
    ctr=V((r*sin(radians(17.6)),0,-r*cos(radians(17.6))))
    verts=np.array([pivot+turn@(V(((r-.55)*cos(u)*cos(a),(r-.55)*cos(u)*sin(a),-(r-.55)*sin(u)))-ctr)
             for u in grid for h in range(17) for a in [radians(29.86*(h/8-1))]])
    def overlap(d):
        skin=BVHTree.FromPolygons((verts+d*np.array(direction)).tolist(),faces)
        return any(skin.overlap(part) for part in bounds)
    t=124.
    while t>10 and not overlap(t):t-=2.
    assert t>10,(number,key,j)
    h=t+2.
    for i in range(8):
        m=(t+h)/2
        if overlap(m):t=m
        else:h=m
    return h+1.3
def assign():
    # Order the six sheets around the vertical shaft. No guide crosses the centre line.

    def nearest(bearing):
        a=radians(bearing)
        return max(legs, key=lambda n: sum(i*j for i,j in zip(legs[n]['ankle'],(cos(a),sin(a))))/hypot(*legs[n]['ankle'][:2]))
    if quad:
        bearings=[45,-45,-135,-225,-225,-315]
        headings=[-5,-27,-153,-175,-271,-269]
    elif tripod:
        bearings=[30,-90,-90,-210,-210,-330]
        headings=[-23,-37,-143,-157,-263,-277]
    else:
        bearings=[0,0,-180,-180,-180,-360]
        headings=[0,-73,-107,-180,-265,-275] if number=='14' else [0,-73,-107,-180,-253,-287]
    assignments=[]
    for j in range(6):
        key=nearest(bearings[j])
        a=V(legs[key]['ankle']);b=V(legs[key]['knee'])
        angle=headings[j]
        u=V((cos(radians(angle)),sin(radians(angle)),0))

        t=.53 if not hover else .57
        centre=a.lerp(b,t)
        anchor=centre.copy()
        anchor.z-=Z
        assignments.append((key,angle,anchor))
        if not quad and not tripod and j in (0,3):anchor.z-=19
        # Slide until the inner skin of the leaf clears the corresponding calf.
        limit=seat_distance(j,angle,centre+V((0,0,anchor.z+Z-centre.z)),u,key)
        anchor.x=centre.x+u.x*limit
        anchor.y=centre.y+u.y*limit
    assert {a[0] for a in assignments}==set(legs)
    return assignments
tracks=assign() if not alice else []
def mount(j,f):
    leg,beta,goal=tracks[j]
    r=174.45-1.30*j
    az=-60*j
    rv=V((cos(radians(az)),sin(radians(az)),0))
    at=rv*(r*sin(radians(17.6)))+V((0,0,-r*cos(radians(17.6))))
    # Drop below the shutter sweep, spread on six independent rails and turn into the calf seat.
    drop=min(59,.267*(Z-174.7))
    sink=smooth(f,19,34)
    spread=smooth(f,29,54)
    turn=smooth(f,39,62)
    return_to_shin=smooth(f,56,86)
    out=V((goal.x,goal.y,0))
    p=at+V((0,0,-drop*sink))
    p+=V((out.x-at.x,out.y-at.y,0))*spread
    p+=rv*(74*spread*(1-return_to_shin))
    p.z+=(goal.z-at.z+drop)*smooth(f,46,82)
    rmat=rot('Z',az+(beta-az)*turn)@rot('Y',-72.4*turn)@rot('Z',-az)
    return around(at,rmat,p)


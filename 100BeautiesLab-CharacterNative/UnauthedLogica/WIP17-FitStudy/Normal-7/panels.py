"""Cut the lettering into the source panels before rigging. Dimensions in donor mm."""
import json,sys,re
from pathlib import Path
import numpy as np
U=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(U/'WIP10'),str(U.parents[1]/'.cache/7274-design10/_lib')]
import crowns as cr, shapely as sh
from shapely import affinity as af
base=Path(sys.argv[1])
fonts=json.loads((base/'glyphs.json').read_text())
I=np.eye(3)
front=I[:,[0,2,1]]*[1,1,-1]
def place(g,x,y,w,h):
    l,b,r,t=g.bounds
    a=min(w/(r-l),h/(t-b))
    return af.affine_transform(g,[a,0,0,a,x-(l+r)*a/2,y-(b+t)*a/2])
def glyph(text):
    return sh.union_all(sh.polygons(np.array(fonts[text])))
def tri(k):
    v,f=cr.data(src,k)
    return cr.vworld(v,poses[k][1])[f]
def cut(k,g,proj=I,old=None,threshold=None,tag=None,mat=None):
    t=out.get(k,tri(k))
    if old:t=np.concatenate((t,tri(old)))
    q=t@proj
    lo=q[:,:,2].max()-threshold if threshold is not None else -1e9
    result=cr.split(q,g,q[:,:,2].mean(1)>lo)
    if result is None:raise ValueError((n,k,tag,g.bounds))
    kept,ink=result
    area=np.cross(ink[:,1]-ink[:,0],ink[:,2]-ink[:,0])[:,2].sum()*.5
    print(n,k,tag,round(area/g.area,3),len(ink),flush=True)
    assert len(ink)>0
    out[k]=kept@proj.T
    out[tag or old]=ink@proj.T
    if tag:extra[tag]=(k,mat)
def circle(x,y,r):return sh.Point(x,y).buffer(r,quad_segs=16)
units={'82':'07','89':'112','93':'11','124':'14','189':'273','225':'30','280':'27'}
for n in sys.argv[2:]:
    donor=units[n]
    folder=U/'WIP16/series16'/('7274IS'+donor)
    src=cr.open_model(folder/(folder.name+'-WIP.vrm'))
    poses=cr.posed(src,88)
    out={};extra={}
    num=glyph(n);model=glyph('AM-LG 7274IS'+n)
    key=next(k for k in src.nodes if k.startswith('LTI_V2_L '))
    host=next(k for k in src.nodes if k.startswith('Armour '+key[7:]+' G'))
    p=tri(key);x,y,z=(p.min((0,1))+p.max((0,1)))/2
    w=np.ptp(p[:,:,1])
    p=tri(host)
    v=p.reshape(-1,3)
    x=(v[:,0].min()+v[:,0].max())/2
    if donor=='14':x=181
    # WIP16 cast caps already have full faces beneath the legacy type transfers.
    cut(host,af.rotate(place(model,x,0,64,9),90,origin=(x,0)),threshold=32,tag=key,mat='Burnt umber')
    if n=='124':
        host='V2_helmet'
        logo=cr.face(cr.maker,0)
        top=sh.union_all([place(logo,-19,5,25,28),place(num,15,5,36,22)])
        cut(host,top,old='LTI_'+host,threshold=15)
    else:
        host='V2_'+('octagon ' if donor=='30' else '')+'helmet B'
        p=tri('LTI_'+host)
        x,y,z=(p.min((0,1))+p.max((0,1)))/2
        cut(host,place(num,x,y,42,28),old='LTI_'+host,threshold=12)
    k='Seat no '+donor
    p=tri(k)
    x,y,z=(p.min((0,1))+p.max((0,1)))/2
    cut(k,place(num,x,z,np.ptp(p[:,:,0])*.85,np.ptp(p[:,:,2])*.79),front,tag=n+' face ID',mat='v2_black')
    if n=='225':
        # Split the five input traces 2+3 across the two moving shoulder rails.
        for side,sg,ends in [('A',-1,[32,64]),('B',1,[17,32,64])]:
            wires=[]
            for j,end in enumerate(ends):
                u=sg*(116.4+4.4*j);bend=-87-6*j
                wires.append(sh.LineString([(u,84),(u,bend+7),(u-sg*7,bend),(sg*end,bend),(sg*end,-108)]).buffer(1.35))
            cut('V2_rail top '+side,sh.union_all(wires),threshold=13,tag='FIFO feed '+side,mat='v2_brass')
        ports=[sh.box(32*j-7,350,32*j+7,361) for j in (-2,-1,0,1,2)]
        cut('V2_rail bottom',sh.union_all(ports),front,threshold=10,tag='FIFO receiver',mat='v2_cyan')
    if n=='280':
        for side,sg in [('L',1),('R',-1)]:
            k='Armour '+side+' cap G'+('037' if side=='L' else '022')
            if k not in src.nodes:k=next(j for j in src.nodes if j.startswith('Armour '+side+' cap G'))
            x=sg*194
            cut(k,circle(x,561,17)-circle(x,561,12),front,threshold=34,tag='Parity socket '+side,mat='v2_dark')
            cut(k,circle(x,561,11),front,threshold=34,tag='Parity '+side,mat='v2_cyan' if sg==1 else 'v2_amber')
    if n in ('89','189'):
        for leg in ('LF','RF','LH','RH'):
            k='V2_'+leg+' window'
            sig=1 if leg[1]=='F' else -1
            proj=front*[sig,1,sig]
            p=tri(k)@proj
            x,z,_=(p.min((0,1))+p.max((0,1)))/2
            if n=='89':
                x+=5*np.sign(x)
                z-=44
            else:
                z+=32
                x+=.5*np.sign(x)
            if n=='89':
                g=(circle(x,z,11.5)-circle(x,z,7.5))-sh.box(x-4,z-20,x+4,z-4)
                cut(k,g,proj,tag='Open ring '+leg,mat='v2_brass')
            else:
                g=sh.union_all([sh.box(x-1.4,z+8*t-2.5,x+1.4,z+8*t+2.5) for t in (-1,0,1)])
                cut(k,g,proj,tag='Three states '+leg,mat='v2_brass')
    if n=='93':
        # Keep the upper maker mark clear. The first stage sits on the left wall.
        proj=I[:,[1,2,0]]*[-1,1,-1]
        k='V2_helmet A'
        cut(k,circle(21,662,33)-circle(21,662,22),proj,threshold=20,tag='Divider 2 rim',mat='v2_dark')
        cut(k,circle(21,662,21)-circle(21,662,14),proj,threshold=20,tag='Divider 2 lamp',mat='v2_cyan')
    # The sloping number seat is retained, its former raised glyphs are discarded.
    def triangulate(g):
        return sh.get_coordinates(sh.orient_polygons(sh.constrained_delaunay_triangles(g))).reshape(-1,4,2)[:,:3]
    out['_label']=triangulate(place(num,24,0,43,20))
    np.savez(base/(n+'.npz'),**out)
    (base/(n+'.json')).write_text(json.dumps(extra))

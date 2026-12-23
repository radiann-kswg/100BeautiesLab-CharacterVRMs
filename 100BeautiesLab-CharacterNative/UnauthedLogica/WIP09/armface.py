"""Generate through-cut front shutter leaves in millimetres. Only used before rig binding."""
from pathlib import Path
import json,sys,math,re
import numpy as np
sys.path.insert(0,str(Path(__file__).parent/'_lib'))
import shapely as sh
from shapely import Polygon,box,Point
def cham(x,z,w,h,c):
    a,b=w/2,h/2
    return Polygon([(x+i,z+j) for i,j in ((-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),(a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c))])
def line(points,w):
    return sh.LineString(points).buffer(w/2,cap_style=2,join_style=2)
def prep(num):
    tag='7274IS'+num
    obj=np.load('Skins/'+tag+'.npz')
    alice=num=='181'
    plan={};design=[];holes=[]
    def register(n,x,z,base=None):
        xyz=obj[n].reshape(-1,3)
        c=(xyz.max(0)+xyz.min(0))/2
        w,d,h=np.ptp(xyz,axis=0)
        # All travel stays below the deepest of the six shutter layers.
        maxx,maxz=abs(x)+w/2+.8,abs(z)+h/2+.8
        y=-math.sqrt(165.85**2-maxx**2-maxz**2)+d/2
        plan[n]=[list(np.array([x,y,z])-c),[x,y,z,w,d,h],base]
        return w,h
    def add(mat,geom): design.append((mat,geom))
    eye_height={'181':13,'14':14,'11':10,'182':13}.get(num,13)
    if 'visor' in obj:register('visor',0,eye_height,None)
    for key in obj:
        if re.fullmatch('eye[0-9]*',key):
            x=np.mean([obj[key][:,:,0].max(),obj[key][:,:,0].min()])
            w,h=register(key,x,eye_height,'K')
            if num=='182':hole=cham(x,eye_height,w+2,h+2,3)
            else:hole=Point(x,eye_height).buffer(w/2+1.25,quad_segs=12)
            holes.append(hole)
            add('M',hole.buffer(2.05))
    if num=='14':
        for radius,material in ((17,'K'),(19,'G'),(23,'N'),(26,'M')):
            add(material,Point(0,14).buffer(radius,quad_segs=20))
    elif num=='11':
        for color,width in [('K',23),('M',28)]:
            add(color,line([(-69,31),(0,9),(69,31)],width))
    elif num=='182':
        add('K',cham(0,13,47,30,6))
        add('M',cham(0,13,54,34,7))
        for s in (-1,1):
            for i in range(3):
                add('K',cham(s*(39+10*i),15,4,22,1))
            add('A',cham(s*50,15,42,31,5))
    else:
        width={'181':135,'30':121,'273':139,'112':112,'27':121}.get(num,145)
        h=21 if alice else 25
        if num in ['00','05','07','20','30']:
            count={'00':4,'05':6,'07':6,'20':2,'30':1}[num]
            for j in range(count):
                x=(j-(count-1)/2)*102/count
                if abs(x)>10:add('E' if num not in ['07','05'] else 'G',cham(x,13,4,9,1))
        add('K',cham(0,13,width,h,4 if alice else 8))
        add('M',cham(0,13,width+5,h+4,6 if alice else 9))
    # The original engraved number is transported as one piece.
    z=65 if alice else 59 if num in ['11','14'] else 56
    w,h=register('no '+num,0,z,'W' if num in ['11','14','181'] else 'N')
    numslot=cham(0,z,w+4,h+3,1.4)
    holes.append(numslot)
    add(plan['no '+num][2],numslot.buffer(2,join_style='mitre'))
    add('M' if not alice else 'A',numslot.buffer(3.4,join_style='mitre'))
    # Arc-shaped bezel and holders. Pins are the actual independently guided terminals.
    for side,sgn in [('L',1),('R',-1)]:
        pins=[k for k in obj if re.fullmatch(side+' pin[01][0-9]',k)]
        double=num in ['181','273']
        x0=41 if alice else 40
        z0=-28 if alice else -36 if num=='14' else -29
        register(side+' connector',sgn*(46.8 if alice else 42.7),z0,None)
        cols=6 if alice else 5 if num=='273' else 8 if num in ['112','182'] else 7
        pitch=12.25 if alice else 13.2 if double else 8.3 if cols==8 else 9.7
        for i in range(cols):
            for row in range(2 if double else 1):
                key=side+' pin'+str(row)+str(i)
                x=sgn*(x0+(cols*.5-.5-i)*pitch)
                z=z0+(9.4-18.8*row if double else 0)
                if key in pins:
                    w,h=register(key,x,z,'N')
                    slot=cham(x,z,w+1.15,h+1.25,.64)
                    holes.append(slot)
                    add('K',slot.buffer(1.01,join_style='mitre'))
                else:
                    # Insulated socket where the V2 design deliberately leaves a gap.
                    add('M',cham(x,z,3.2,7 if double else 14,1))
                    add('N',cham(x,z,7,14 if double else 27,1))
        ww=76 if alice else 71
        hh=42 if double else 37
        add('A',cham(sgn*x0,z0,ww,hh,3.7))
        add('N',cham(sgn*x0,z0,ww+2,hh+2,4.3))
        add('W',cham(sgn*x0,z0,ww+4,hh+4,5.6))
        add('M',cham(sgn*x0,z0,ww+5.6,hh+5.6,6))
        if alice:
            add('A',line([(sgn*16,-106),(sgn*16,-70)],1.8))
            add('M',line([(sgn*76,-57),(sgn*66,3),(sgn*66,69)],2.1))
            add('A',line([(sgn*72,6),(sgn*72,70)],4))
        else:
            ic={'00':4,'05':6,'06':6,'07':6,'11':3,'14':6,'20':2,'27':3,'30':1,'112':2,'182':4,'273':8}[num]
            for j in range(ic):
                step=(j+.5)/ic
                x=sgn*(10+step*52)
                add('G' if j==0 else 'M',line([(x,z0-hh/2-4),(x*.86,z0-hh/2-10)],min(4.2,20/ic)))
            add('M',line([(sgn*22,39),(sgn*52,39),(sgn*68,51)],1.5))
            add('A',line([(sgn*29,43),(sgn*50,43),(sgn*64,54)],3.0))
    if alice:
        add('M',line([(-47,39),(47,39)],1.6))
        add('A',line([(-45,36),(45,36)],1.1))
        for sg in (-1,1):
            add('N',line([(0,-40),(sg*21,-58),(sg*21,-128)],2.15))
            add('A',line([(sg*25,-63),(sg*25,-120)],3))
            add('M',line([(sg*66,69),(sg*66,118)],2.1))
            add('A',line([(sg*72,70),(sg*72,110)],4))
    add('G',cham(0,-63,7,6,1.4))
    add('N',Polygon([(-15,-73),(-15,-62),(0,-48),(15,-62),(15,-73)]))
    assert alice
    ports_cut=[box(2,-68.8,77,-8.1),box(-77,-68.8,-2,-8.1)]
    holes.extend(ports_cut)
    plan={k:v for k,v in plan.items() if not k.startswith(('L ','R ','visor'))}
    # Partition the actual spherical leaves. Marks, frames and through holes never stack.
    used=sh.union_all(holes)
    by={}
    for mat,part in design:
        q=part-used
        if not q.is_empty:by.setdefault(mat,[]).append(q)
        used=used|part
    by={k:sh.union_all(v) for k,v in by.items()}
    meshes={}
    for j in (1,2):
        r=174.45-1.30*j
        for sign in (-1,1):
            name=('L' if sign==1 else 'R')+('belt' if alice else 'mantle')+str(j)
            def project(u,v):
                lat=math.asin(sign*u/174)
                ang=math.radians(v)
                a,b=r*math.sin(lat),r*math.cos(lat)*math.sin(ang)
                return (a,b) if alice else (-b,a)
            aa=-60.0+.23 if j==1 else .23
            bb=-.23 if j==1 else 60-.23
            def edge(i):
                a=np.linspace(.24,(82 if j==2 else 84.2) if alice else 86,24)
                b=np.linspace(aa,bb,36)
                return [project(u,v) for u,v in ([(x,aa) for x in a]+[(a[-1],x) for x in b[1:]]+[(x,bb) for x in a[-2::-1]]+[(a[0],x) for x in b[-2:0:-1]])]
            mask=Polygon(edge(0))
            layer={'base':mask-used,**{k:mask&q for k,q in by.items()}}
            for mat,shape in layer.items():
                if shape.area<.1:continue
                # Tessellate on a shared projected grid for thin-shell curvature.
                shape=sh.set_precision(shape,.004)
                l,b,h,t=shape.bounds
                gx,gz=np.meshgrid(np.arange(math.floor(l/5.5)*5.5,h,5.5),np.arange(math.floor(b/5.5)*5.5,t,5.5))
                tiles=sh.intersection(sh.box(gx,gz,gx+5.5,gz+5.5).ravel(),shape)
                tris=sh.get_parts(sh.constrained_delaunay_triangles(tiles))
                if not len(tris):continue
                xy=sh.get_coordinates(tris).reshape(-1,4,2)[:,:3]
                xy=xy[sh.area(tris)>.00004]
                pts,faces=np.unique(xy.reshape(-1,2),axis=0,return_inverse=True)
                faces=faces.reshape(-1,3)
                edges=np.concatenate([faces[:,[q,(q+1)%3]] for q in range(3)])
                e,cnt=np.unique(np.sort(edges,1),axis=0,return_counts=True)
                sides=e[cnt==1]
                vp=[]
                for rr in [r-.55,r+{'K':-.16,'N':-.12,'M':-.065,'G':.065,'E':.065}.get(mat,0)]:
                    vp.extend(np.column_stack((pts[:,0],-np.sqrt(rr**2-(pts**2).sum(1)),pts[:,1])).tolist())
                f=faces.tolist()+(faces+len(pts)).tolist()+np.hstack((sides,sides[:,::-1]+len(pts))).tolist()
                meshes[name+'_'+mat]=[vp,f]
    Path('Skins/'+tag+'-arm-ports.json').write_text(json.dumps([plan,meshes],separators=(',',':')))
    print(num,len(plan),len(meshes),flush=True)
if __name__=='__main__':
    for n in sys.argv[1:]:prep(n)


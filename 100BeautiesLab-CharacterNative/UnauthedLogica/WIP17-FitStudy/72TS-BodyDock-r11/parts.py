"""Solid geometry. Coordinates in mm. Each group belongs to exactly one joint."""
from model import *

def box(S,n,m,c,size,angle=0):
    q=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])*size/2
    v=q@Rot.from_euler('z',angle,degrees=True).as_matrix().T+c
    f=np.array([(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    S.add(n,m,v[f[:,[[0,1,2],[0,2,3]]]])

def rod(S,n,m,a,b,r,count=20):
    a,b=np.array(a,float),np.array(b,float)
    z=b-a;z/=np.linalg.norm(z)
    u=np.cross(np.eye(3)[np.argmin(abs(z))],z);u/=np.linalg.norm(u)
    t=2*pi*np.arange(count)[:,None]/count
    xy=r*(np.cos(t)*u+np.sin(t)*np.cross(z,u))
    i=np.arange(count);j=(i+1)%count
    A=xy+a;B=xy+b
    S.add(n,m,np.stack([A[i],A[j],B[j],B[j],B[i],A[i]],1))
    for C,c,d in [(A,a,j),(B,b,i)]:
        S.add(n,m,np.stack([C[d],C[i if C is A else j],np.tile(c,(count,1))],1))

def ring(S,n,m,c,ri,ro,l,h0,start=0,end=360,axis='z',N=None):
    # Positive extrusion along Z, or Y for bezels.
    t=np.radians(np.linspace(start,end,(N or max(5,round((end-start)*.34)))+1))
    u,v=np.cos(t),np.sin(t)
    def points(r,z):
        r=r(u,v) if callable(r) else r
        x,y=r*u,r*v
        p=np.stack((x,y,np.full_like(x,z)),axis=1)
        return (p if axis=='z' else p[:,[0,2,1]])+c
    p=np.stack([points(ri,l),points(ro,l),points(ro,h0),points(ri,h0)],1)
    a=p[:-1];b=p[1:];aa=np.roll(a,-1,1);bb=np.roll(b,-1,1)
    q=np.stack([a,aa,bb,a,bb,b],2).reshape(-1,3,3)
    if end-start<360:
        q=np.vstack([q,p[0][[[0,1,2],[0,2,3]]],p[-1][[[0,2,1],[0,3,2]]]])
    S.add(n,m,q if axis=='y' else q[:,::-1])

def bolt(S,n,x,y,z,r=4):
    rod(S,n,dark,(x,y,z),(x,y+1,z),r+1.3)
    rod(S,n,silver,(x,y+1,z),(x,y+3,z),r,8)
    rod(S,n,dark,(x,y+3,z),(x,y+3.3,z),r*.43,6)

def indicator(S,n,idx,x,y,z,r,at):
    # A shutter with two different faces snaps over at lock release.
    rod(S,n,dark,(x,y,z),(x,y+3,z),r+2.4)
    ring(S,n,gold,(x,y,z),r,r+1.35,3,5,axis='y',N=24)
    a=S.node('Witness__'+idx,n,[x,y+4,z],quat('x',180.*(T>=at)),True)
    rod(S,a,lamp,(0,0,0),(0,.7,0),r-.25)
    rod(S,a,red,(0,-.7,0),(0,0,0),r-.25)

def side_doors(S):
    for side in (-1,1):
        # Local coordinates reference the hinge centre at the rear of the structural cheek.
        n=S.node('Hatch__'+str(side),p=[side*224,223,0],q=quat('z',-side*88*phase(8,61)))
        c=(-side*224,0,0)
        lo,hi=(-89.78,89.78) if side==1 else (90.22,269.78)
        def outline(w,h):return lambda x,y:((x/w)**8+(y/h)**8)**(-1/8)
        def bezel(m,r,R,z,Z,a=lo,b=hi):ring(S,n,m,c,r,R,z,Z,a,b,axis='y')
        bezel(steel,105,outline(212,175),-17,12)
        bezel(white,127,outline(211,174),12,17)
        bezel(dark,104,132,17,20)
        bezel(silver,107,126,20,24)
        bezel(gold,108,111,24,25.3)
        bezel(dark,104,107,-17,24)
        for t in np.linspace(lo+11,hi-11,8):
            a=radians(t);bolt(S,n,c[0]+119*cos(a),24,119*sin(a),2.7)
        for s in (-1,1):
            indicator(S,n,str(side)+'_'+str(s),-147*side,17,s*132,9,8)
            for x in [116,196]:bolt(S,n,(x-224)*side,17,131*s)
            box(S,n,pink,(-69*side,17.65,s*96),(90,1.3,5))
            box(S,n,steel,(-69*side,18.2,s*82),(53,2.4,4))
        box(S,n,steel,(-52*side,18,0),(73,2,96))
        for i in range(-2,3):
            box(S,n,dark,(-52*side,19.4,17*i),(59,.8,9))
            box(S,n,silver,(-52*side,20.9,17*i+4),(61,3,2))
        post='Dock__Frame'
        box(S,post,steel,(side*233,197,0),(23,14,345))
        for z in (-117,0,117):
            rod(S,post,steel,(224*side,223,z-27),(224*side,223,z+27),5.2)
            ring(S,n,silver,(0,0,z),5.65,10,-15,15,N=28)
            box(S,n,silver,(-side*16,0,0),(16,9,27))
            for sign in (-1,1):
                p=z+sign*21
                ring(S,post,steel,(side*224,223,p),5.2,10,-5,5,N=28)
                rod(S,post,gold,(224*side,223,p+sign*5),(224*side,223,p+sign*8),8)
                box(S,post,steel,(side*233,213,p),(12,18,9))
    for s in (-1,1):
        box(S,'Dock__Frame',dark,(0,199,s*184),(456,18,13))
        box(S,'Dock__Frame',silver,(0,210,s*184),(433,4,9))

def armor(S):
    k=S.k
    S.node('Dock__Frame')
    if k=='4052':
        spin=quat('z',45*phase(10,67))
        S.node('Rotor__Rear',q=spin)
    legnum=0
    for node in S.src['nodes']:
        name=node['name']
        if not name.startswith(k+'_') or 'mesh' not in node:continue
        n=name[5:]
        if n.startswith('Door_') or (k=='4030' and n=='TS_base_1'):continue
        assert not node.get('translation') and not node.get('rotation')
        separating=k=='4030' and n.startswith(('Hip_','TS_sole_','TS_deck_','Scissor_1','Scissor_3')) and not n.startswith('Scissor_lift')
        rear=k=='4052' and n=='TS_leaf_2'
        blade=k=='4052' and n=='Blade_3'
        for v,f,p in h.mesh(S.src,S.raw,node):
            v=v.astype(float)*1000
            ma=p['material']
            if not (separating or rear):
                if name not in S.nodes:S.node(name,q=spin if blade else None)
                S.add(name,ma,v,f)
                continue
            for tri in shell.pieces(v,f):
                l,r=tri.min((0,1)),tri.max((0,1));c=(l+r)/2
                if rear and c[1]>c[0]:
                    # Remove the old fixed root spanning r143..348. Rebuild as a track.
                    if l[1]>=355:S.add('Rotor__Rear',ma,tri)
                    continue
                if k=='4030' and n=='TS_deck_1' and abs(c[0])<5 and abs(c[1])<5 and -216<c[2]<-200:continue
                if separating and (n!='TS_deck_1' or c[2]<-240):
                    a=legnum;legnum+=1
                    radial=np.array([np.sign(c[0])*276,np.sign(c[1]+40)*353,0.])
                    shift=phase(4,35)[:,None]*60*radial/np.linalg.norm(radial)
                    u=np.clip((-c[2]-254)/500,0,1)
                    if -655<c[2]<-410:u=.5
                    if n.startswith('TS_sole'):u=1.
                    if n.startswith('Hip'):u=0.
                    q=None
                    if r[2]-l[2]>390:
                        axis=np.linalg.eigh(np.cov((tri-c).reshape(-1,3).T))[1][:,-1]
                        if axis[2]<0:axis=-axis
                        normal=np.cross([0,0,1],axis);normal/=np.linalg.norm(normal)
                        angle=np.arccos(axis[2]*(500-S.drop)/500)-np.arccos(axis[2])
                        q=Rot.from_rotvec(angle[:,None]*normal).as_quat()
                        u=.5
                    joint=S.node('XLink__'+str(a),p=c+shift+tr(z=u*S.drop),q=q)
                    S.add(joint,ma,tri-c)
                else:
                    if name not in S.nodes:S.node(name)
                    S.add(name,ma,tri)
    if k=='4052':
        for z in (-290,302):
            n='Dock__Frame'
            box(S,n,steel,(0,293,z),(60,110,42))
            ring(S,n,steel,(0,0,z),340,348.4,-21,21,82,143)
            ring(S,n,gold,(0,0,z),348.4,348.9,-16,16,82,143)
            for side in (-1,1):
                ring(S,n,dark,(0,0,z+side*23),343,354,-2,2,82,143)
            ring(S,'Rotor__Rear',silver,(0,0,z),349.4,357,-19,19,84,96)
            for e in (-1,1):
                box(S,'Rotor__Rear',steel,(e*18,362,z),(18,10,41))
                rod(S,'Rotor__Rear',gold,(e*18,362,z-29),(e*18,362,z+29),6)

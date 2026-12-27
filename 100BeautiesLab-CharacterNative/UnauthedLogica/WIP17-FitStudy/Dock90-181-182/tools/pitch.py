"""Blender 5.3.1. Separate 90-degree rig, using the merged dual VRM exporter."""
import sys,math,json,struct
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HERE.parent/'Dock-181-182'/'tools'))
import dock as d
from dock import A,L,P,limb,about,T,R4,rx,rz,slerp,box,tube
N=205
ROOT=-321.
STOP=-373.
STAND=-1140.
BAR=420.
D=920.
H=645.
OFFSET=180.
def ease(f,a,b):
    t=np.clip((f-a)/(b-a),0.,1.)
    return t*t*t*(10+t*(-15+6*t))
def ry(deg):
    s,c=np.sin(np.deg2rad(deg)),np.cos(np.deg2rad(deg))
    return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def elbow(z):
    return math.degrees(math.asin((ROOT-z)/(2*BAR)))
def plane(y,z):
    return (0,y-BAR*math.cos(math.radians(elbow(z))),(ROOT+z)*.5)
endElbow=plane(D,STOP)
def base(f):
    # Wrist pin on Lukka's belly. Capture before lifting, pitch in free space.
    y=H+(D-H)*ease(f,60,103)
    z=STAND+(STOP-STAND)*ease(f,135,183)
    pitch=rx(-90*ease(f,89,134))
    return T((0,y,z))@R4(pitch)@T((0,-H,-OFFSET))
HOME=base(N)
def skin(f,pose=0):
    S={b:np.eye(4) for b in A.org}
    M=base(f)
    for b in L.org:S[P+b]=M
    for side,s in (('left',1),('right',-1)):
        for t,angles,window in ((1,(-27,46,0,0),(69,110)),(-1,(18,0,8,-18),(81,123))):
            names,h,k,_=limb(s,t)
            a,b,c,j=angles
            if pose:
                u=math.sin(math.pi*min(1,max(0,(pose-(0 if s*t>0 else 22))/73)))**2
                c+=u*(12 if t==1 else 11)
                j+=u*(-12 if t==1 else 10)
            r=slerp(np.eye(3),rz(s*c)@ry(s*b)@rx(a),ease(f,*window))
            S[P+names[0]]=S[P+names[1]]=M@about(h,r)
            S[P+names[2]]=M@about(h,r)@about(k,rx(j*ease(f,window[0]+5,window[1]+4)))
        S['Pin_'+side]=T([s*29*(1-ease(f,44,56)),0,0])
        S['Bolt_'+side]=T([0,0,29*(1-ease(f,184,195))])
    y=H+(D-H)*ease(f,60,103)
    z=STOP+(STAND-STOP)*(ease(f,4,43)-ease(f,135,183))
    a=elbow(z)-elbow(STOP)
    S['Lift']=T((0,y-D,0))
    S['LinkA']=S['Lift']@about((0,D,ROOT),rx(a))
    S['LinkB']=T([0,y-D,z-STOP])@about((0,D,STOP),rx(-a))
    S['Wrist']=T([0,y-D,z-STOP])
    for side,s in (('left',1),('right',-1)):
        S['Pin_'+side]=S['Wrist']@S['Pin_'+side]
    S['Cross']=T(np.array(plane(y,z))-endElbow)
    S['HeelLock']=T([0,0,41*(1-ease(f,187,201))])
    return S
BONES=[('Lift','chest',(0,D,ROOT)),('LinkA','Lift',(0,D,ROOT)),('Cross','LinkA',endElbow),
       ('LinkB','Cross',endElbow),('Wrist','LinkB',(0,D,STOP)),('HeelLock','hips',(0,488,-154))]
for s,side in ((1,'left'),(-1,'right')):
    BONES.extend([('Pin_'+side,'Wrist',(s*30,D,STOP)),('Bolt_'+side,'chest',(s*138,1018,-306))])
def gear():
    g=[]
    def add(b,m,*sh):g.append((b,m,sh))
    def beam(x,y,z,r=2):
        return box((x[0],y[0],z[0]),(x[1],y[1],z[1]),r)
    def rim(b,m,x,y,z,r,h=0):
        add(b,m,tube(0,(y,z),*sorted(x),r,h))
    # Load path at the pitch spindle. All meshes written in docked coordinates.
    rim(P+'hips','Steel',(-30,30),D,STOP,29,10)
    add(P+'hips','Frame',beam((-25,25),(898,942),(-446,-391),4))
    # Bridge the open center of the guest hip, ending inside both side rails.
    add(P+'hips','Frame',beam((-194,194),(868,912),(-452,-412),5))
    add(P+'hips','Armor',beam((-111,111),(875,900),(-417,-407),3))
    for s in (-1,1):
        add(P+'hips','Plate',tube(2,(s*91,887),-410,-402,8))
    add('chest','Frame',beam((-153,153),(967,989),(-279,-246),5),
        beam((-147,147),(750,806),(-279,-246),5))
    add('Lift','Steel',beam((-95,95),(901,939),(-295,-282),2))
    add('Lift','Frame',beam((-10,10),(906,934),(-321,-292),3))
    rim('Lift','Steel',(-36,36),D,ROOT,10)
    _,ey,ez=endElbow
    rim('Cross','Steel',(-60,60),ey,ez,9)
    add('Cross','Frame',beam((-10,10),(ey-13,ey+13),(ez-10,ez+16),2))
    add('Cross','Steel',tube(2,(0,ey),ez+15,ez+40,12,7))
    add('hips','Steel',beam((-23,23),(516,534),(-168,-66),3),
        tube(2,(0,ey),-290,-110,18,7))
    add('HeelLock','Plate',tube(2,(0,ey),ez+18,-100,6))
    for s,side in ((1,'left'),(-1,'right')):
        def x(a,b):return (s*a,s*b)
        def b(xs,y,z,r=2):return beam(x(*xs),y,z,r)
        def link(bone,xr,lo,hi):
            for y,z in (lo,hi):rim(bone,'Steel',x(*xr),y,z,19,10.5)
            def rail(a,l,r,t):
                v,n=b(xr,(lo[0]+a,lo[0]+l),(lo[1]+r,lo[1]+t),3)
                ang=math.degrees(math.atan2(hi[1]-lo[1],hi[0]-lo[0]))
                r=rx(ang);org=np.array((0,lo[0],lo[1]))
                return (v-org)@r.T+org,n@r.T
            add(bone,'Frame',rail(15,BAR-15,-11,11))
            add(bone,'Armor',rail(48,276,-16,-9))
            add(bone,'Input',rail(300,327,-14,-9))
            add(bone,'Steel',rail(345,389,-14,-9))
        link('LinkA',(14,29),(ey,ez),(D,ROOT))
        link('LinkB',(39,53),(ey,ez),(D,STOP))
        rim('Pin_'+side,'Steel',x(2,60),D,STOP,9)
        rim('Pin_'+side,'Input',x(57,63),D,STOP,12)
        rim('Cross','Input',x(56,62),ey,ez,12)
        add('chest','Steel',b((74,86),(567,996),(-315,-302),3))
        add('chest','Frame',b((67,94),(962,1006),(-314,-273),3),
            b((67,94),(563,588),(-314,-179),3))
        add('Lift','Armor',b((63,97),(890,950),(-300,-282),3))
        add('Lift','Steel',b((88,98),(895,945),(-325,-297)),b((64,72),(895,945),(-325,-297)),b((66,96),(895,945),(-330,-318)))
        # Belly upper locating bush and retractable lock.
        add(P+'hips','Frame',b((119,157),(913,1032),(-425,-394),4),b((119,157),(888,930),(-464,-400),4))
        add(P+'hips','Steel',tube(2,(138*s,1018),-398,-354,20,9))
        add('chest','Steel',tube(2,(138*s,1018),-337,-277,17,9))
        add('chest','Frame',b((121,155),(981,1005),(-332,-255),2))
        add('Bolt_'+side,'Plate',tube(2,(138*s,1018),-382,-298,8))
    return g
def build():
    parts,bones=original()
    # Use a real rotating parent at the wrist. Static built-in joints stay local.
    bones['L182_hips']=('Wrist',np.array((0,D,STOP),float))
    return parts,bones
original=d.build
d.skin=skin;d.BONES=BONES;d.gear=gear;d.N=N;d.HERE=HERE;d.build=build
d.OUT=HERE/'7274IS181-182-Docked-WIP.vrm'
def arms():
    # Local joint rotations for the two diagonal pairs, stored as a third glTF clip.
    raw=d.OUT.read_bytes()
    n=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+n]);buf=bytearray(raw[28+n:])
    nodes=doc['nodes'];ix={x['name']:i for i,x in enumerate(nodes) if 'mesh' not in x}
    end=skin(N)
    def put(data,kind):
        start=len(buf);buf.extend(np.array(data,dtype='<f4').tobytes())
        doc['bufferViews'].append(dict(buffer=0,byteOffset=start,byteLength=len(buf)-start))
        ac=dict(componentType=5126,bufferView=len(doc['bufferViews'])-1,type=kind,count=len(data))
        if kind=='SCALAR':ac.update(min=[0],max=[float(data[-1])])
        doc['accessors'].append(ac);return len(doc['accessors'])-1
    tm=put(np.arange(96,dtype='f')/24,'SCALAR')
    action=dict(name='BladeCycle',channels=[],samplers=[])
    frames=[skin(N,i) for i in range(96)]
    tracks=[]
    for s in (1,-1):
        for t in (1,-1):
            nm=limb(s,t)[0]
            for child in [nm[0],nm[2]]:
                key=P+child
                parent=P+L.up[child]
                def turn(a,b):return a[b][:3,:3]@end[b][:3,:3].T
                qs=[d.M3(turn(f,parent).T@turn(f,key)) for f in frames]
                for prev,nextq in zip(qs,qs[1:]):
                    if prev.dot(nextq)<0:nextq.negate()
                v=np.array([[q.x,q.y,q.z,q.w] for q in qs])
                action['channels'].append(dict(sampler=len(tracks),target=dict(node=ix[key],path='rotation')))
                action['samplers'].append(dict(input=tm,output=put(v,'VEC4'),interpolation='LINEAR'))
                tracks.append(dict(bone=key,rotation=True,data=(v*[1,-1,-1,1]).ravel().round(9).tolist()))
    doc['animations'].append(action);doc['buffers'][0]['byteLength']=len(buf)
    name='7274IS181-182-Dock90'
    doc['extensions']['VRMC_vrm']['meta'].update(name=name,version='90-WIP1')
    j=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode();j+=b' '*(-len(j)%4)
    d.OUT.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(j)+len(buf),len(j),b'JSON')+j+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
    (HERE/'7274IS181-182-Docked-blades.json').write_text(json.dumps(dict(model='7274IS181-182-Docked',frames=96,fps=24,tracks=tracks),separators=(',',':'))+'\n')
if __name__=='__main__':
    d.export()
    arms()

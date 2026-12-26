"""Static posed silhouette constructions. Millimetres in glTF axes, +Z toward viewer."""
from pathlib import Path
from math import sin,cos,pi
import json,sys
import numpy as np
from render import unit,X,Y,Z
here=Path(__file__).resolve().parent
r3=here.parents[1]
tmp=r3.parents[3]/'.cache/wip17/detail27/stanceP'
sys.path.insert(0,str(r3.parent/'Armed-27/Tools'))
from packet import File,tag
A,P,D,S,K,O='Armor','Plate','Frame','Steel','Rubber','Input'

def section(w,h,r):
    r=min(r,.75*min(w,h))
    return [(-w+r,-h),(w-r,-h),(w,-h+r),(w,h-r),(w-r,h),(-w+r,h),(-w,h-r),(-w,-h+r)]

class Study:
    def __init__(self,n,stage):
        self.n=n
        self.shutter=H=n=='189'
        self.strong=B=stage=='B'
        self.stage=stage
        self.shift=z=(165 if H else 210) if B else 0
        self.spread=(170 if H else 200) if B else 0
        self.fore=225 if B else 0
        self.back=135 if B else 0
        self.groups={'new':[],'moved':[]}
        self.arr=[]
        self.hide=[]
        self.oldcount=0
        self.badgex=(894 if B else 771) if H else (1085 if B else 866)
        self.original()
        if stage!='r3':
            self.head()
            self.front()
            self.shoulders()
            self.legs()
        for k in self.groups:
            self.groups[k]=np.vstack(self.groups[k])*.001 if self.groups[k] else np.empty((0,3,3),'f')
        self.data=np.vstack(self.arr).astype('f')
        self.hide=np.concatenate(self.hide)
        self.originalTriangles=self.oldcount
        self.raw=len(self.data)//3
        v=self.data[:,:3]
        self.bound=np.stack([v.min(0),v.max(0)])
        assert abs(self.bound[1,1]-(1540.3 if H else 1540.))<.05,self.bound
        assert abs(self.bound[0,1])<.02,self.bound
    def push(self,xyz,norm,mat,what=None,can_hide=False):
        if what:self.groups[what].append(xyz.reshape(-1,3,3))
        if what!='new':self.oldcount+=len(xyz)//3
        self.arr.append(np.c_[xyz,norm,np.broadcast_to(self.palette[mat],xyz.shape)].astype('f'))
        self.hide.append(np.full(len(xyz)//3,can_hide,dtype=bool))
    def original(self):
        H=self.shutter;B=self.strong;z=self.shift
        m=File(next((r3/'Axis'/tag(self.n)).glob('*.vrm')))
        self.palette={q['name'][3:]:np.array(q['pbrMetallicRoughness']['baseColorFactor'][:3]) for q in m.doc['materials']}
        records=json.loads((tmp/(self.n+'.json')).read_bytes())
        self.palette['Signal']=np.array([.85,.43,.067])
        self.palette['Output']=np.array([.015,.65,.72])
        for node in m.nodes:
            if 'mesh' not in node:continue
            name=node['name'];p=m.doc['meshes'][node['mesh']]['primitives'][0]
            a=p['attributes'];k=m.nodes[m.joints[m.get(a['JOINTS_0'])[0,0]]]['name']
            material=m.doc['materials'][p['material']]['name'][3:]
            ix=m.get(p['indices']).ravel()
            pos=m.get(a['POSITION'])[ix]*1000.
            normal=m.get(a['NORMAL'])[ix]
            groups=records[name] if k!='Core' else [('Core',0,len(ix)//3)]
            for label,j,num in groups:
                sl=slice(j*3,(j+num)*3)
                v=pos[sl].copy();N=normal[sl].copy()
                badge=label.startswith(('Armor |','Armor Blank insignia'))
                side=1 if v[:,0].mean()>0 else -1
                hide=(k.startswith(('left','right')) and 'Door' not in k or k in ['chest','head']) and not badge and material not in (O,'Heat','Output','Signal')
                if self.stage!='r3':
                    v[:,2]+=z
                    if badge:
                        v[:,0]+=side*(self.badgex-465)
                        v[:,1]+=-57 if H else -34
                        v[:,2]+=199 if H else -257
                    if B:
                        if k.startswith(('left','right')) and 'Door' not in k:
                            # Move the existing feet as rigid groups. Only the upper
                            # support fairings follow the re-angled leg axes.
                            front='Arm' in k or 'Hand' in k
                            delta=(self.fore if front else -self.back)-z
                            coeff=np.clip((730.-v[:,1])/290.,0,1) if 'Upper' in k else np.ones(len(v))
                            v[:,0]+=side*self.spread*coeff
                            v[:,2]+=delta*coeff
                        if k=='head' or k=='chest' and v[:,1].min()>(1346 if H else 1266):
                            v[:,2]+=85 if H else 115
                self.push(v,N,material,'moved' if np.max(abs(v-pos[sl]))>.0001 else None,hide)
    def solid(self,mat,rings):
        v=np.vstack(rings);count=len(rings[0]);fs=[]
        for j in range(len(rings)-1):
            for i in range(count):
                a=j*count+i;b=j*count+(i+1)%count
                fs.extend(((a,b,b+count),(a,b+count,a+count)))
        for i in range(1,count-1):
            a=count*(len(rings)-1)
            fs.extend(((0,i+1,i),(a,a+i,a+i+1)))
        tri=v[np.array(fs)]
        normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        ok=np.linalg.norm(normal,axis=1)>.001
        tri=tri[ok];normal=normal[ok]
        if (normal*(tri[:,0]-v.mean(0))).sum()<0:
            normal*=-1;tri=tri[:,::-1]
        self.push(tri.reshape(-1,3),np.repeat(unit(normal),3,axis=0),mat,'new')
    def cross(self,mat,rows,d=1,axis='y'):
        a,b={'x':(Y,Z),'y':(Z,X),'z':(X,Y)}[axis]
        rings=[]
        for x,y,z,w,h,r in rows:
            if axis=='y':a,b=X,Z
            rings.append([([x,y,z]+a*u+b*v)*[d,1,1] for u,v in section(w,h,r)])
        self.solid(mat,rings)
    def panel(self,mat,p,depth,d=1,side=False,cut=5):
        v=np.array(p,dtype=float)
        face=X if side else Z
        inner=v+(v.mean(0)-v)*min(.3,cut/max(1,np.ptp(v,0).max()/2))
        self.solid(mat,[(v-depth*face)*[d,1,1],(v-min(cut,depth*.45)*face)*[d,1,1],inner*[d,1,1]])
    def pin(self,mat,c,r,h,a=Z,N=12,rad=2):
        a=unit(a);u=unit(np.cross(Y if abs(a[1])<.94 else X,a));v=np.cross(a,u)
        self.solid(mat,[[c+a*z+(cos(t)*u+sin(t)*v)*w for t in np.arange(N)*2*pi/N]
                 for z,w in [(-h,r),(-rad,r),(0,r-rad)]])
    def line(self,mat,a,b,w,h=6):
        a,b=map(np.array,[a,b]);ax=unit(b-a)
        u=unit(np.cross(Z if abs(ax[2])<.87 else X,ax));v=np.cross(ax,u)
        self.solid(mat,[[p+i*u+j*v for i,j in section(w,h,min(4,w*.3,h*.3))] for p in (a,b)])
    def head(self):
        H=self.shutter;B=self.strong;z=self.shift+(85 if H else 115)*int(B)
        x,y=258,1382+(80 if H else 0)
        # Low armoured brow and stepped temple sockets keep the existing lenses.
        self.cross(A,[(0,y+5,z+376,253,100,14),(0,y+27,z+390,272,116,18),
                      (0,y+(76 if H else 67),z+330,205,142,23)])
        self.cross(D,[(0,y-3,z+453,230,30,9),(0,y+8,z+454,248,37,9)])
        for d in (-1,1):
            self.cross(P,[(238,y-80,z+235,27,196,15),(271,y+12,z+213,38,206,23),
                          (242,y+45,z+162,29,171,16)],d)
            if not H:
                # Rearward sweep under the existing forked horns.
                self.cross(A,[(246,1358,z+291,45,61,18),(278,1430,z+250,40,104,15),
                              (376 if B else 330,1534,z-87,21,94,12)],d)
    def front(self):
        H=self.shutter;B=self.strong;z=self.shift
        depth=z+(610 if H else 460)
        if not H:
            self.cross(A,[(0,1250,z+385,314,21,9),(0,1250,z+459,286,11,8)],1,'z')
            self.cross(A,[(0,670,z+387,314,19,9),(0,670,z+464,292,12,8)],1,'z')
        for d in (-1,1):
            u=352
            if not H:
                self.cross(A,[(293,661,z+416,17,56,9),(301,722,z+421,22,51,8),
                              (301,1200,z+421,22,51,8),(293,1263,z+416,17,56,9)],d)
            # Chamfered cheeks point into the weapons, leaving the centre open.
            self.cross(D,[(u+23,635,depth-143,54,110,25),(u+25,817,depth-125,62,152,30),
                          (u+42,1167,depth-95,71,160,26),(u+50,1284,depth-122,45,117,16)],d)
            self.cross(A,[(u+5,657,depth-38,22,49,13),(u+55,802,depth-63,64,114,24),
                          (u+49,1106,depth-58,63,112,20),(u+17,1198,depth-4,36,81,15)],d)
            self.panel(S,[(u+10,869,depth+50),(u+30,767,depth+50),(u+36,1095,depth+58),
                          (u+11,1150,depth+66)],18,d)
            if H:
                for j in range(4):
                    y=1170-140*j
                    self.pin(D,np.array([d*(u+45),y,depth+95]),35,72)
                    self.pin(S,np.array([d*(u+45),y,depth+99]),22,12)
                    self.pin(O,np.array([d*(u+45),y,depth+102]),8,6,N=6)
            else:
                for j in range(3):
                    y=797+22*j
                    self.line(D,[d*(u+42),y,depth+60],[d*(u+96),y+24,depth+58],6)
        self.cross(P,[(0,541,depth-220,201,108,31),(0,646,depth-141,346,134,21),
                      (0,678,depth-122,328,144,15)])
        self.cross(D,[(0,548,depth-111,176,32,14),(0,626,depth-21,207,27,12)])
        for d in (-1,1):
            self.panel(A,[(0,624,depth+10),(306,682,depth+30),(254,607,depth-29),(56,564,depth-66)],28,d)
    def shoulders(self):
        H=self.shutter;B=self.strong;z=self.shift
        for d in (-1,1):
            u=(720 if B else 586) if H else (669 if B else 545)
            # An inset carries the original number and maker plate at full scale.
            self.cross(P,[(u-136,1038,z-85,99,185,53),(u-117,1140,z-14,103,201,39),
                          (u-117,1338,z-36,105,172,28)],d)
            self.cross(D,[(411,730,z-22,68,113,34),(456,958,z-7,115,208,22),
                          (422,1273,z+64,72,156,20)],d)
            if H:
                # Layered armoured cheeks descend either side of the four shutters.
                outside=710 if B else 592
                self.cross(A,[(409,682,z+162,45,161,28),(460,842,z+205,118,257,39),
                              (outside-64,1100,z+156,119,316,41),(outside-44,1242,z+296,90,118,30)],d)
                self.cross(D,[(outside-31,836,z+385,87,109,32),(outside-45,1130,z+283,104,246,48),
                              (outside-47,1283,z+273,97,158,31)],d)
                self.cross(A,[(outside-107,856,z+421,65,112,31),(outside-18,1045,z+399,107,158,48),
                              (outside+2,1226,z+294,108,163,45),(outside-68,1313,z+140,70,147,29)],d)
                # Four short lapped lands on the protected outside of each track.
                for j in range(4):
                    y=718+140*j
                    x=416+15*j
                    w=(246 if B else 181)+[0,38,86,59][j]
                    self.cross(D,[(x+22,y+21,z+380,98,54,24),(x+40,y+21,z+547,81,35,14)],d,'z')
                    self.panel(P,[(x,y+61,z+570),(x+w+32,y+109,z+510),
                                  (x+w,y+14,z+559),(x+8,y-17,z+602)],94,d)
                    self.line(D,[d*(x+16),y+25,z+595],[d*(x+w-5),y+70,z+556],8,14)
                    self.pin(D,np.array([d*(x+w+26),y+61,z+539]),28,55,d*X,N=8)
                    self.pin(S,np.array([d*(x+w+34),y+61,z+539]),17,14,d*X,N=8)
                if B:
                    # The rear pack narrows towards the open core bay.
                    self.cross(A,[(427,813,z-437,84,143,25),(574,924,z-416,143,215,44),
                                  (618,1213,z-455,116,243,54),(664,1431,z-617,74,210,40)],d)
                    self.cross(D,[(663,897,z-446,58,186,38),(735,1188,z-413,53,219,35),
                                  (765,1387,z-622,36,176,23)],d)
                    for k in range(4):
                        y=966+k*55
                        self.panel(S,[(784,y,z-488),(784,y+17,z-511),(789,y+26,z-274),(789,y+9,z-261)],18,d,True,3)
            else:
                # Sweep the dorsal wedges aft; they never extend over the lens line.
                high=971 if B else 754
                self.cross(D,[(high-113,1212,z-438,80,84,25),(high-133,1072,z-195,151,181,33),
                              (522,1024,z+189,106,212,25),(466,938,z+421,37,98,17)],d,'z')
                self.cross(A,[(high-20,1450,z-(803 if B else 511),27,60,12),
                              (high-65,1344,z-293,91,142,35),
                              (high-144,1219,z+58,144,175,51),
                              (495,1163,z+388,82,120,25),(436,1036,z+542,29,50,13)],d,'z')
                self.cross(P,[(high+29,1204,z-493,22,59,13),
                              (high-17,1107,z-80,107,88,31),(high-127,891,z+202,119,101,31),
                              (451,742,z+416,26,55,18)],d,'z')
                self.cross(D,[(high-6,1242,z-347,26,49,11),(high+38,1195,z-72,31,86,15),
                              (high-13,1073,z+91,27,69,11)],d,'z')
                if B:
                    # Stepped rear edge of the second plate; no additional weapon.
                    self.cross(A,[(969,1031,z-424,49,42,11),(927,995,z-331,84,98,21),
                                  (879,982,z-78,111,99,27),(600,792,z+159,61,81,13)],d,'z')
                for k in range(3):
                    y=1027+43*k
                    self.panel(S,[(high-9,y,z-13),(high+39,y+9,z+16),
                                  (high+39,y-3,z-122),(high-5,y-24,z-119)],16,d,True)
            # Sloped undercut above the root of each leg.
            self.cross(D,[(254,501,z+58,120,202,44),(308,698,z+39,143,250,36),
                          (329,888,z-42,73,168,26)],d)
            self.cross(A,[(351,438,z+56,101,191,27),(418,601,z+106,119,257,39),
                          (393,754,z+155,84,209,36)],d)
            self.pin(D,np.array([d*522,621,z+100]),86,115,d*X)
            self.pin(S,np.array([d*536,621,z+100]),63,29,d*X)
            self.pin(K,np.array([d*541,621,z+100]),38,16,d*X,N=8)

    def legs(self):
        H=self.shutter;B=self.strong
        for front in (True,False):
            f=1 if front else -1
            x=([451,550] if H else [477,561])[int(not front)]+self.spread
            z=(392 if H else 361)+(self.fore if front else self.back)
            for d in (-1,1):
                self.cross(D,[(x,341,f*z,108,113,31),(x,460,f*z,132,124,28),
                              (301,694,self.shift+f*155,115,169,39)],d)
                self.cross(A,[(x+13,418,f*(z+23),98,106,34),(x-9,535,f*z,122,122,38),
                              (364,726,self.shift+f*181,104,93,31)],d)
                self.pin(D,np.array([d*(x+147),411,f*z]),94,106,d*X)
                self.pin(P,np.array([d*(x+157),411,f*z]),69,19,d*X)
                self.pin(S,np.array([d*(x+164),411,f*z]),51,21,d*X,N=10)
                self.pin(D,np.array([d*(x+169),411,f*z]),35,10,d*X,N=8)
                if H:
                    # Stacked wheel fenders, with the tread and twin hubs clear.
                    self.cross(D,[(x,291,f*z,161,154,47),(x,374,f*z,181,186,39),
                                  (x-15,464,f*z,129,146,35)],d)
                    self.cross(A,[(x,316,f*(z+15),186,177,32),(x,354,f*(z+18),199,174,34),
                                  (x-33,470,f*z,138,120,29)],d)
                    self.cross(P,[(x,255,f*(z+155),177,39,22),(x,335,f*(z+164),191,51,29),
                                  (x-13,421,f*(z+115),149,49,20)],d)
                    if front:
                        self.panel(D,[(x-139,371,z+220),(x+137,371,z+220),
                                      (x+109,301,z+215),(x-110,301,z+215)],41,d)
                        self.line(S,[d*(x-100),330,z+222],[d*(x+100),330,z+222],14)
                        self.line(O,[d*(x-77),339,z+227],[d*(x+77),339,z+227],6)
                    if B:
                        self.cross(A,[(x-19,277,f*(z+15),155,181,37),(x,345,f*(z-9),224,221,43),
                                      (x-41,512,f*(z-72),157,173,37),(x-103,604,f*(z-77),83,112,21)],d)
                        self.cross(P,[(x+132,193,f*z,45,166,23),(x+177,314,f*z,63,192,30),
                                      (x+135,412,f*z,48,142,24)],d)
                else:
                    self.cross(A,[(x,113,f*(z+17),102,95,22),(x,262,f*(z+31),129,128,28),
                                  (x+15,422,f*(z+59),116,146,37),(x-22,529,f*(z+12),71,113,20)],d)
                    self.cross(P,[(x+76,157,f*z,28,80,14),(x+124,263,f*z,48,122,24),
                                  (x+103,376,f*(z+13),41,95,15)],d)
                    # Open circular contact, visually tied to the original exposed toe.
                    self.pin(D,np.array([d*x,304,f*(z+191)]),94,100,f*Z)
                    self.pin(S,np.array([d*x,304,f*(z+199)]),78,19,f*Z)
                    self.pin(K,np.array([d*x,304,f*(z+207)]),61,22,f*Z)
                    self.solid(O,[[[d*x+r*cos(a),304+r*sin(a),f*(z+b)] for r,b in
                                   [(41,204),(51,204),(51,215),(41,215)]] for a in np.linspace(-.78,pi+.78,18)])
                    self.cross(P,[(x,65,f*(z+28),126,132,25),(x,118,f*(z+23),142,134,26),
                                  (x-6,195,f*(z-7),89,111,23)],d)
                    for k in [-1,1]:
                        self.cross(A,[(x+98*k,30,f*(z+236),27,128,12),
                                      (x+92*k,75,f*(z+215),35,118,12),
                                      (x+84*k,149,f*(z+116),29,66,15)],d)
                if B:
                    # The flank spring guard follows the new upper leg rake.
                    self.cross(P,[(x+54,464,f*(z-33),91,130,24),
                                 (x+14,548,f*(z-64),113,123,32),
                                 (410,760,self.shift+f*164,77,93,26)],d)
        if H and B:
            for d in (-1,1):
                self.cross(D,[(565,355,-555,124,103,23),(561,457,0,153,144,26),
                              (507,337,556,104,89,23)],d,'z')
                self.cross(A,[(708,427,-619,78,81,24),(716,561,-184,118,164,33),
                              (700,558,188,107,164,47),(642,511,509,92,94,27)],d,'z')
                self.panel(P,[(799,573,253),(805,680,-93),(800,603,-307),(800,431,-243),(800,427,190)],43,d,True,11)

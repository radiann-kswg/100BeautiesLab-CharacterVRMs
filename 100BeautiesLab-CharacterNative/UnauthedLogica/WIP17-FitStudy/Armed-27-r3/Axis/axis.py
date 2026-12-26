"""R3 working VRMs. Add rigid travel indicators at the actual bind pivots, in glTF mm."""
import sys, json, shutil
from pathlib import Path
from collections import defaultdict
from math import pi, sin, cos, radians
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'Armed-27/Tools'))
from packet import File, packet, tag, digest, origin, target, cache

allnum='00 05 06 07 11 82 89 93 189 225 273'.split()
X,Y,Z=np.eye(3)
def unit(v):
    return v/np.linalg.norm(v)
def basis(axis):
    z=unit(axis)
    x=unit(np.cross(Y if abs(z@Y)<.95 else Z,z))
    return x,np.cross(z,x),z

class Trim:
    def __init__(self,n):
        self.n=n
        self.file=target/tag(n)
        if not self.file.is_dir():self.file=origin(n)
        self.src=next(self.file.glob('*-Armored-WIP.vrm'))
        assert self.src==packet(n)
        self.model=m=File(self.src)
        ib=m.get(m.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
        poses=np.linalg.inv(ib)[:,:3,3]*1000.
        self.p={m.nodes[i]['name']:v.astype(float) for i,v in zip(m.joints,poses)}
        self.parts=defaultdict(list)
        self.audit=[]
    def push(self,k,mat,v,f):
        tri=np.asarray(v,dtype=float)[np.array(f)]
        norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        assert np.linalg.norm(norm,axis=1).min()>.05 and np.sum(norm*(tri[:,0]-tri.mean((0,1))))>0
        # Every component has opposing directed edges before splitting normals.
        A=np.array(f)
        edges=np.stack([A,np.roll(A,-1,1)],axis=2).reshape(-1,2)
        assert sorted(map(tuple,edges))==sorted(map(tuple,edges[:,::-1]))
        self.parts[k,mat].append((tri.reshape(-1,3),np.repeat(norm/np.linalg.norm(norm,axis=1)[:,None],3,axis=0)))
        self.audit.append((k,mat,len(tri)))
    def ring(self,k,mat,c,axis,r0,r1,depth,N=20,b=.0):
        # Annular sleeve with true hollow bore, optional edge relief.
        x,y,z=basis(axis)
        w=depth*.5
        profile=[(r1,-w),(r1,w),(r0,w),(r0,-w)]
        if b>0:
            assert min(w,(r1-r0)/2)>b
            profile=[(r1-b,-w),(r1,-w+b),(r1,w-b),(r1-b,w),(r0,w),(r0,-w)]
        v=[];f=[]
        for i,(r,h) in enumerate(profile):
            for j in range(N):
                t=j*2*pi/N
                v.append(c+x*(r*cos(t))+y*(r*sin(t))+z*h)
                a=i*N+j;u=i*N+(j+1)%N
                d=(i+1)%len(profile)*N+j;t=(i+1)%len(profile)*N+(j+1)%N
                f.extend([(a,u,t),(a,t,d)])
        self.push(k,mat,v,f)
    def prism(self,k,mat,c,axis,depth,poly,up=None):
        x,y,z=basis(axis)
        if up is not None:
            x=unit(np.cross(up,z));y=np.cross(z,x)
        v=[c+x*a+y*b+z*h for h in (-depth/2,depth/2) for a,b in poly]
        N=len(poly);f=[]
        for j in range(1,N-1):f.extend([(0,j+1,j),(N,N+j,N+j+1)])
        for j in range(N):
            t=(j+1)%N;f.extend([(j,t,N+t),(j,N+t,N+j)])
        self.push(k,mat,v,f)
    def pin(self,k,mat,c,axis,r,depth,N=10):
        self.prism(k,mat,c,axis,depth,[(r*cos(j*2*pi/N),r*sin(j*2*pi/N)) for j in range(N)])
    def bar(self,k,mat,c,axis,up,w,h,depth,b=0):
        a=w*.5;d=h*.5
        poly=[(-a,-d),(a,-d),(a,d),(-a,d)]
        if b:
            assert 0<b<min(a,d)
            poly=[(-a+b,-d),(a-b,-d),(a,-d+b),(a,d-b),(a-b,d),(-a+b,d),(-a,d-b),(-a,-d+b)]
        self.prism(k,mat,c,axis,depth,poly,up)
    def marker(self,k,mat,c,axis,angle,r,w,h,depth,b=1):
        x,y,z=basis(axis)
        v=x*cos(radians(angle))+y*sin(radians(angle))
        self.bar(k,mat,c+v*r,z,v,w,h,depth,b)
    def save(self,d):
        m=self.model
        def count(doc):return sum(doc['accessors'][p['indices']]['count']//3 for mesh in doc['meshes'] for p in mesh['primitives'])
        old=count(m.doc)
        # Retain the exact original outer dimensions in the assembled pose.
        v=np.array([m.doc['accessors'][p['attributes']['POSITION']][key] for mesh in m.doc['meshes'] for p in mesh['primitives'] for key in ['min','max']])*1000
        delta=np.vstack([p for items in self.parts.values() for p,_ in items])
        outside=np.maximum(delta.max(0)-v.max(0),v.min(0)-delta.min(0))
        assert outside.max()<.01,(self.n,outside,delta.min(0),delta.max(0))
        for (key,mat),items in self.parts.items():
            points,norm=map(np.vstack,zip(*items))
            m.add(key,'IS '+mat,points*.001,norm,np.arange(len(points)))
        tris=count(m.doc)
        assert tris<=250_000 and len(m.doc['materials'])<=40,(self.n,tris)
        d.mkdir(parents=True,exist_ok=True)
        for p in self.file.glob('*-Armored-*.json'):
            shutil.copyfile(p,d/p.name)
        m.write(d/self.src.name)
        new=File(d/self.src.name);source=File(self.src)
        for k in ['materials','animations','skins','extensions','images']:
            assert new.doc.get(k)==source.doc.get(k)
        assert new.bin[:len(source.bin)]==source.bin
        for k in ('nodes','meshes','accessors','bufferViews'):
            assert new.doc[k][:len(source.doc[k])]==source.doc[k]
        r=dict(model=tag(self.n),source=digest(self.src),output=digest(d/self.src.name),sourceTriangles=old,
            triangles=tris,addedTriangles=tris-old,materials=len(m.doc['materials']),components=len(self.audit),
            rigidGroups=[dict(bone=k,material=name,parts=len(g)) for (k,name),g in self.parts.items()])
        (d/'axis.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
        print(self.n,old,'+',tris-old,'=',tris,flush=True)
    def design(self):
        n=self.n
        ring,bar,mark,pin=self.ring,self.bar,self.marker,self.pin
        if n=='00':
            # Four independent turnover platforms: one lamp-coloured register and
            # a neutral diametrical stop turn, the notched stator stays on the chest.
            for j in range(4):
                key='Ring'+str(j);p=self.p[key]
                ring(key,'Steel',p+Y*27,Y,142,149,10,28,1.4)
                ring('chest','Steel',p-Y*12,Y,124,143,12,28,1.5)
                for angle in (90,270):
                    mark(key,'Input' if angle==90 else 'Plate',p+Y*26,Y,angle,152,23,11,14,2)
                    mark('chest','Frame',p-Y*12,Y,angle,143,36,8,14,2)
                    mark('chest','Input',p-Y*12,Y,angle,147,9,5,13,1)
                for angle in (0,45,135,180,225,315):
                    mark('chest','Plate',p-Y*12,Y,angle,143,9,5,13)
        if n=='05':
            for side in ('left','right'):
                for j in range(3):
                    key=side+'Wing'+str(j);p=self.p[key]
                    ring(key,'Steel',p+Z*41,Z,36,47,8,20,1.25)
                    ring(key,'Input',p+Z*44,Z,38,41,4,20)
                    ring(key,'Frame',p+Z*48,Z,9,13,6,12)
                    for a in (0,180):
                        pin(key,'Plate',p+Z*46+X*(31*cos(radians(a))),Z,4,8,6)
                    for a in range(j+1):
                        mark(key,'Frame',p+Z*46,Z,90+18*(a-j/2),41,5,10,3,1)
        if n=='06':
            # Axle keys ride the wheels. The carriage band stays below the
            # vertical exit while travelling with the recoil assembly.
            for side,i in [('left',1),('right',-1)]:
                for j,phi in enumerate([14,70,126]):
                    key=side+'Wheel'+str(j);p=self.p[key];a=X*i
                    ring(key,'Milled',p+a*138,a,34,50,8,18,1.25)
                    for q in range(3):mark(key,'Plate',p+a*142,a,120*q,42,8,13,4,1.5)
                    key=side+'Recoil'+str(j);p=self.p[key];a=Z*cos(radians(phi))+X*i*sin(radians(phi))
                    ring(key,'Frame',p+a*306,a,82,89,13,16,1.4)
                    ring(key,'Input',p+a*300,a,84,88,4,16)
                    bar(key,'Frame',p+a*286+Y*85,Y,a,20,34,6,3)
                    bar(key,'Plate',p+a*313+Y*88,Y,a,8,18,5,1)
        if n=='07':
            for i in range(6):
                key='Recoil'+str(i);p=self.p[key]
                # z=355 at the forward stroke reference, y=1172.
                for j in (-1,1):
                    bar(key,'Steel',p+X*(j*21)+Y*90+Z*250,Y,Z,12,318,10,3)
                    for k in range(2):
                        bar(key,'Input',p+X*(j*21)+Y*95+Z*(107+56*k),Y,Z,11,11,4,1.5)
                for t in (170,373):
                    ring(key,'Frame',p+Z*t,Z,81,89,15,24,2)
                    bar(key,'Plate',p+Y*89+Z*t,Y,Z,59,21,10,4)
                    for j in (-1,1):pin(key,'Steel',p+Z*t+Y*95+X*(j*20),Y,5,6,6)
                ring(key,'Steel',p-Z*774,Z,74,82,26,24,2)
                for a in (0,90,180,270):
                    mark(key,'Plate',p-Z*774,Z,a,82,19,7,22,2)
        if n=='11':
            for j in range(3):
                key='Bundle'+str(j);p=self.p[key];a=unit(p-Y*896)
                ring('chest','Steel',p+23*a,a,150,162,10,32,1.4)
                ring(key,'Frame',p+36*a,a,121,143,9,32,1.2)
                for q in (90,210,330):
                    mark('chest','Input',p+a*29,a,q,156,22,11,5,1)
                    mark(key,'Plate',p+a*41,a,q,133,17,16,6,2)
                    pin(key,'Steel',p+a*43+unit(np.cross(Y,a))*cos(radians(q))*133+Y*sin(radians(q))*133,a,5,6,6)
        if n=='82':
            rod=self.p['Carry']
            for i in (-1,1):
                ring('Carry','Frame',rod+Y*i*12,Y,15.8,20.5,5,16,1)
                ring('rightHand','Steel',rod+Y*(40.5+i*85.5),Y,14,20,14,16,1.8)
                bar('rightHand','Plate',rod+X*46+Y*(40.5+i*85.5)+Z*31,Z,Y,52,21,9,4)
            bar('rightHand','Frame',rod+X*46+Y*40.5+Z*31,Z,Y,17,164,8,3)
            for i in range(4):
                bar('rightHand','Input',rod+X*46+Y*i*27+Z*36,Z,Y,18 if i in (0,3) else 11,5,4,1)
            bar('Carry','Steel',rod+X*24+Z*11,Z,Y,20,17,9,3)
            bar('Carry','Plate',rod+X*31+Z*27,Z,Y,9,16,34,2)
            bar('Carry','Input',rod+X*41+Z*45,Z,Y,24,9,6,1)
            for key in ('Low','High'):
                p=self.p[key]
                ring(key,'Plate',p+Z*91,Z,76,84,9,24,2)
                for a in range(0,360,90):mark(key,'Steel',p+Z*91,Z,a,85,22,7,11,2)
        if n=='89':
            for j in range(16):
                key='Port%02d'%j;p=self.p[key]
                ring('chest','Steel',p-Z*7,Z,60,65,30,20,1.4)
                ring('chest','Frame',p+Z*8,Z,61,66,5,20,.8)
                mark('chest','Plate',p+Z*10,Z,90,63,19,8,5,1.2)
                # The feed index recedes with the moving socket.
                ring(key,'Plate',p+Z*34,Z,50,54,5,20,.9)
                mark(key,'Input',p+Z*34,Z,90,54,11,5,8,1)
        if n=='93':
            c=self.p['Divide8']
            ring('chest','Steel',c-Z*31,Z,158,175,11,32,1.5)
            ring('Divide8','Frame',c+Z*13,Z,156,164,11,32,1.2)
            for a in range(0,360,45):
                mark('chest','Input' if a==90 else 'Frame',c-Z*23,Z,a,168,17,13,7,1.5)
                mark('Divide8','Plate',c+Z*18,Z,a,159,11,9,6,1)
            c=self.p['Divide2']
            ring('Divide2','Steel',c+Z*651,Z,141,158,15,28,2)
            for a in (0,180):
                mark('Divide2','Input',c+Z*652,Z,a,159,35,8,20,2)
                mark('Divide2','Plate',c+Z*651,Z,a+9,157,7,6,15,1)
        if n=='189':
            # Only 151 triangles left. Three stop marks per gate on one outward face.
            for i in range(4):
                c=self.p['Gate'+str(i)]
                for j,angle in enumerate((-77,-38,0)):
                    mark('chest','Input' if j==1 else 'Plate',c+335*X,X,angle,20,6,10,3,0)
        if n=='225':
            for i in range(31):
                key='Pallet%02d'%i;c=self.p[key]
                for j in (-1,1):
                    pin(key,'Input' if i%5==0 else 'Frame',c+X*(250*j),X,8,2.4,8)
            for j in (-1,1):
                for k in (0,16):
                    c=self.p['Pallet%02d'%k]
                    p=c+X*(264*j)
                    ring('chest','Steel',p,X,8,21,8,16,1)
                    pin('chest','Frame',p+X*(5*j),X,10,9,10)
                    pin('chest','Plate',p+X*(10*j),X,6,4,6)
                    for a in (0,180):mark('chest','Input',p+X*4*j,X,a,17,5,6,4,.8)
            for i in range(-2,3):
                c=self.p['Outlet']+X*(102*i)
                ring('Outlet','Steel',c+Z*48,Z,41,46,6,14,1.2)
        if n=='273':
            for i in range(8):
                key='Lid'+str(i);p=self.p[key]
                pin('chest','Steel',p,X,5.3,96,12)
                ring(key,'Frame',p,X,6.7,10,61,12,1.2)
                for j in (-1,1):
                    q=p+X*(42*j)
                    bar('chest','Plate',q-Z*11,X,Y,34,17,10,3)
                    pin('chest','Input',q+X*(5*j),X,6,5,8)
                    bar(key,'Steel',p+X*(21*j)-Y*13,Z,Y,11,15,8,1.5)
            for j in (-1,1):
                c=X*j*616+Y*1426+Z*505
                bar('chest','Steel',c+X*j*34+Z*6,X,Y,32,143,11,4)
                bar('chest','Frame',c+X*j*34+Z*21,Z,Y,7,137,7,1)
                for i in (-1,1):bar('Clear','Plate',c+Y*26+X*33*j+Z*43+Y*22*i,Z,Y,22,20,31,3)

if __name__=='__main__':
    for n in sys.argv[1:] or allnum:
        assert n in allnum
        work=Trim(n)
        work.design()
        work.save(cache/'axis'/tag(n))

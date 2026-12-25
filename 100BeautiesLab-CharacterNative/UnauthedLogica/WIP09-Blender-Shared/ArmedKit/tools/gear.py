# gear.py  shared assemblies: gun pod body, tracks, wheels, wedge shoulder, nameplate
from kit import *
import os
FONT=os.environ.get('PENCHANT_FONT','PenchantManufacture-zero-numeral.otf')  # the numeral-zero build of PenchantManufacture; set PENCHANT_FONT to its path
def pod_frame(k,bone='leftLowerArm'): h=k.P[bone][:3,3]*1000;return frame(h,(1,0,0),(0,-1,0))      # local x outward, y = top of the pod when raised, z = muzzle
def upper_arm(k,r=57,top=1050,mat='Ceramic'):
    x,y,z=k.P['leftLowerArm'][:3,3]*1000;k.add('left upper sleeve','leftUpperArm',mat,on(disc(r,34,top-z,4,40),(x,y,z)))
    k.add('left elbow ball','leftUpperArm','Charcoal',on(dome(r-1,36,9),(x,y,z)));k.add('left upper ring','leftUpperArm','Brass',on(tube(r+4,r-6,44,52,1.5,40),(x,y,z)));k.add('left upper collar','leftUpperArm','Steel',on(tube(r+7,r-6,56,82,2.5,40),(x,y,z)))
def slot_tool(r=62,t0=-62):
    a=np.linspace(0,math.pi,17);return prism([(r*math.cos(q),r*math.sin(q)) for q in a]+[(-r,-240),(r,-240)],t0,240,'y')  # polygon (s,a) pushed along t
def nameplate(k,lines,x1,y,bone='leftShoulder',mat='Burnt umber'):
    # lines: (text, width mm, baseline z), right-aligned to x1 on the plane y (front)
    f=bpy.data.fonts.load(FONT,check_existing=True);ms=[]
    for s,w,z in lines:
        v,q=text(s,f,30,w,'LEFT',1.6);v[:,0]-=v[:,0].max();v[:,2]-=.4;ms.append((ap(frame((x1,y,z),(1,0,0),(0,0,1)),v),q))
    return k.add('Nameplate','%s'%bone,mat,join(*ms),0,mirror=False,flat=True)
def closecap(name):
    # the shoulder cap is open behind the plate: close it with the convex surface through the cap around the opening (work in mm)
    B=np.array([x.co for x in bpy.data.objects[name].data.vertices])*1000;lo,hi=B.min(0),B.max(0)
    for q in (' cap',' cap step'):
        o=bpy.data.objects.get(name.replace(' shoulder badge',q))
        if not o: continue
        V=np.array([x.co for x in o.data.vertices])*1000;m=(V[:,0]>lo[0]-12)&(V[:,0]<hi[0]+12)&(V[:,2]>lo[2]-12)&(V[:,2]<hi[2]+12)&(V[:,1]<hi[1]+25)
        if m.sum()<8: continue
        V=np.unique(V[m].round(3),axis=0);h=bmesh.new();vs=[h.verts.new(p) for p in V];r=bmesh.ops.convex_hull(h,input=vs);bmesh.ops.recalc_face_normals(h,faces=h.faces[:]);h.normal_update()
        bmesh.ops.delete(h,geom=[f for f in h.faces if f.normal.y>-.15],context='FACES');bmesh.ops.delete(h,geom=[x for x in h.verts if not x.link_faces],context='VERTS')
        for ax,s_,c in ((0,-1,max(lo[0]-3,V[:,0].min()+.5)),(0,1,min(hi[0]+3,V[:,0].max()-.5)),(2,-1,max(lo[2]-3,V[:,2].min()+.5)),(2,1,min(hi[2]+3,V[:,2].max()-.5))):
            n=[0,0,0];n[ax]=s_;p=[0,0,0];p[ax]=c;bmesh.ops.bisect_plane(h,geom=h.verts[:]+h.edges[:]+h.faces[:],plane_co=p,plane_no=n,clear_outer=True)
        bmesh.ops.triangulate(h,faces=h.faces[:]);h.normal_update();h.verts.index_update();pv=[(np.array(x.co)-np.array(x.normal)*.15)/1000 for x in h.verts];pf=[[x.index for x in f.verts] for f in h.faces];h.free()
        b=bmesh.new();b.from_mesh(o.data);b.verts.ensure_lookup_table();b.faces.ensure_lookup_table();d=b.verts.layers.deform.verify();w=dict(b.verts[0][d].items());mi=b.faces[0].material_index;nv=[b.verts.new(p) for p in pv]
        for x in nv:
            for g,z in w.items(): x[d][g]=z
        for f in pf: b.faces.new([nv[i] for i in f]).material_index=mi
        b.to_mesh(o.data);b.free();o.data.update();print('closed',o.name,len(pf))
def typeplate(k,n):
    # model number on a second plate below the shoulder number (User, 2026-12-24 16:10: Cyrillic, same form as 181 and 182); the black shoulder plates of the core are removed whole
    gone=[o.name for o in bpy.data.objects if o.type=='MESH' and 'badge' in o.name]
    for x in gone:
        if 'shoulder badge' in x: closecap(x)
    for x in gone: bpy.data.objects.remove(bpy.data.objects[x],do_unlink=True)
    P,T=bpy.data.objects['ID plaque'],bpy.data.objects['ID Penchant'];q=k.posed(P);lo,hi=q.min(0),q.max(0);cx=(lo[0]+hi[0])/2;b=T.vertex_groups[0].name;v=k.posed(T);front=v[:,1].max();z=np.sort(v[:,2]);g=np.diff(z);m=z<z[0]+.4*np.ptp(z)
    c=z[:-1][g>1.2];c=c[c<z[0]+.45*np.ptp(z)][0]+.6;w=v[v[:,2]<c];lw,hw=w.min(0),w.max(0)       # the small line under the number was the model number in Latin letters
    bm=bmesh.new();bm.from_mesh(T.data);bm.verts.ensure_lookup_table();bmesh.ops.delete(bm,geom=[x for x,h in zip(bm.verts,v[:,2]) if h<c],context='VERTS');bm.to_mesh(T.data);bm.free();T.data.update()
    f=bpy.data.fonts.load(FONT,check_existing=True);t,g=text('АМ-ЛГ 7274ИС'+n,f,30,None,'LEFT',max(1.6,np.ptp(w[:,1])));s=min(8.2/np.ptp(t[:,1]),84./np.ptp(t[:,0]));t[:,:2]*=s;t[:,0]-=(t[:,0].min()+t[:,0].max())/2;t[:,1]-=(t[:,1].min()+t[:,1].max())/2
    k.add('Type Penchant',b,T.data.materials[0].name,(ap(frame((cx,front,max((lw[2]+hw[2])/2,lo[2]+3+4.1)),(1,0,0),(0,0,1)),t),g),0,mirror=False,flat=True);print('type line',n,'old %.1f-%.1f h %.1f w %.0f, next text from %.1f, new h %.1f w %.0f'%(lw[2],hw[2],np.ptp(w[:,2]),np.ptp(w[:,0]),v[v[:,2]>c][:,2].min(),np.ptp(t[:,1]),np.ptp(t[:,0])),'removed',len(gone))
def wedge_shoulder(k,poly,y0,y1,mat='Ceramic',bev=5,name='left wedge pauldron'):
    return k.add(name,'leftShoulder',mat,prism(poly,y0,y1,'y'),bev)
def wheel(r,x0,x1,seg=36):
    # tyre + dished disc + hub, turning about x; returns {material: mesh}
    w=x1-x0;m=(x0+x1)/2
    T=lathe([(r*.74,-w/2),(r-3,-w/2),(r,-w/2+3),(r,w/2-3),(r-3,w/2),(r*.74,w/2)],seg,hole=True)
    D=lathe([(0,-w/2+6),(r*.76,-w/2+6),(r*.76,w/2-7),(r*.62,w/2-9),(r*.4,w/2-1),(r*.3,w/2+3),(0,w/2+3)],seg)
    H=lathe([(0,w/2),(r*.2,w/2),(r*.2,w/2+7),(r*.13,w/2+9),(0,w/2+9)],20)
    B=join(*[move(disc(max(2.2,r*.055),w/2-4,w/2+2,.6,10),tr(r*.52*math.cos(a),r*.52*math.sin(a),0)) for a in np.linspace(0,TAU,8,endpoint=False)])
    return {'Charcoal':T,'Accent':D,'Brass':H,'Steel':B},m
def gear(r,n,x0,x1,dep=7):
    P=[]
    for i in range(n):
        for q,rr in ((-.30,r-dep),(-.17,r),(.17,r),(.30,r-dep)): a=TAU*(i+q)/n;P.append((rr*math.cos(a),rr*math.sin(a)))
    return prism(P,x0,x1,'z')
def track(k,pre,bone,wheels,lanes,face=1,sprocket=None,band=7,pad=15,grs=20,pitch=38,wx=9):
    # wheels: (y,z,r); lanes: [(x0,x1)]; sprocket: index of the toothed wheel; face: which side shows the discs
    X,N,T,L=hull2(wheels,0,2.0);n=int(round(L/pitch));Xo,No,To,_=hull2(wheels,0,L/n)
    acc={}
    def put(m,mat): acc.setdefault(mat,[]).append(m)
    def ring(o0,o1,x0,x1):
        a=X+N*o0;b=X+N*o1;m=len(X);V=np.vstack([np.c_[np.full(m,x),q] for x,q in ((x0,a),(x1,a),(x1,b),(x0,b))]);F=[]
        for i in range(m):
            j=(i+1)%m
            for s in range(4): u=(s+1)%4;F.append((s*m+i,s*m+j,u*m+j,u*m+i))
        return V,F
    for x0,x1 in lanes:
        put(ring(0,band,x0+6,x1-6),'Glass')
        for i in range(len(Xo)):
            M=np.eye(4);M[:3,0]=(1,0,0);M[1:3,1]=To[i];M[1:3,2]=No[i];M[1:3,3]=Xo[i];h=L/n*.41
            put(move(prism([(-h,band-1),(h,band-1),(h,pad),(h-4,pad+1),(-h+4,pad+1),(-h,pad)],x0,x1,'x'),M),'Charcoal')
            put(move(prism([(-5,pad),(5,pad),(3.2,grs),(-3.2,grs)],x0+3,x1-3,'x'),M),'Steel')
        for i,(y,z,r) in enumerate(wheels):
            out=x1==max(l[1] for l in lanes)
            if sprocket is not None and i==sprocket:
                R_=frame(((x0+x1)/2,y,z),(0,1,0),(0,0,1));w=(x1-x0)
                put(move(gear(r+3,16,-w/2+wx,w/2-wx),R_),'Steel');put(move(disc(r*.62,-w/2+wx-3,w/2-wx+4,2),R_),'Accent');put(move(disc(r*.2,-w/2+wx-8,w/2-wx+10,2),R_),'Brass')
                put(move(join(*[move(disc(3,-w/2+wx-5,w/2-wx+6,.8,10),tr(r*.45*math.cos(a),r*.45*math.sin(a),0)) for a in np.linspace(0,TAU,6,endpoint=False)]),R_),'Steel');continue
            d,_=wheel(r,x0+wx,x1-wx);R_=frame(((x0+x1)/2,y,z),(0,1,0),(0,0,1)) if out else frame(((x0+x1)/2,y,z),(0,0,1),(0,1,0))
            for mat,m in d.items(): put(move(m,R_),mat)
    nm={'Glass':'belt','Charcoal':'links','Steel':'grousers and bolts','Accent':'wheel discs','Brass':'hubs'}
    for mat,ms in acc.items(): k.add('%s %s'%(pre,nm[mat]),bone,mat,join(*ms),0)
    return X,N,L
def arm_link(p,q,r0,r1,x0,x1):
    # flat link with round ends between two (y,z) points
    p,q=np.array(p,float),np.array(q,float);d=q-p;a=math.atan2(d[1],d[0]);P=[p+r0*np.array([math.cos(t),math.sin(t)]) for t in np.linspace(a+math.pi/2,a+3*math.pi/2,12)]+[q+r1*np.array([math.cos(t),math.sin(t)]) for t in np.linspace(a-math.pi/2,a+math.pi/2,12)]
    return prism(P,x0,x1,'x')
def bolts(pts,ax,r=4,h=3,seg=6): return join(*[on(disc(r,-1,h,.8,seg),p,ax) for p in pts])
def raise_arms(k,deg=-75,down=20,f=205,bones=('leftLowerArm','rightLowerArm')):
    # frames 1..down: the pods swing down clear of the doors; mirrored at the end
    A=[deg*(1-ease((x-1)/(down-1))) if x<=103 else deg*(1-ease((f+1-x-1)/(down-1))) for x in range(1,f+1)]
    for b in bones: k.turn(b,(1,0,0),A)
    return A
def splay_arms(k,deg=-75,yaw=85,out=20,f=205):
    # the pods stay level and swing outwards about the upright upper-arm sleeves: clear of the doors and of hips or skirts below
    w=[ease((x-1)/(out-1)) if x<=103 else ease((f+1-x-1)/(out-1)) for x in range(1,f+1)]
    for s,b in((1,'left'),(-1,'right')): k.turn(b+'LowerArm',(1,0,0),[deg]*f);k.turn(b+'UpperArm',(0,0,1),[s*yaw*q for q in w])
def pod(k,w=78,h=76,L=250,r=48,c=28,tail=-74,wall=True,mat='Ceramic',bezel=True,ox=0):
    # box-shaped forearm with cut corners; the upper-arm sleeve (radius r) sinks into its slot.  returns the maker for further parts in pod space
    F=pod_frame(k)@tr(ox,0,0);E_=pod_frame(k)   # ox: the box sits this far outside the elbow
    def p(name,mt,m,bev=0,bone='leftLowerArm',**kw): return k.add('left '+name,bone,mt,move(m,F),bev,**kw)
    ring=lambda w,h,c,a:np.c_[octa(w,h,c),np.full(8,float(a))];g=r+5
    b=p('pod',mat,loft([ring(w-8,h-9,c-4,tail),ring(w,h,c,tail+15),ring(w,h,c,L-20),ring(w-4,h-4,c-2,L)]),4);k.cut(b,move(slot_tool(g,-g),E_))
    p('pod slot liner','Charcoal',move(prism([((g-1)*math.cos(q),(g-1)*math.sin(q)) for q in np.linspace(0,math.pi,13)]+[(-g+1,tail+18),(g-1,tail+18)],-g-4,-g+1.5,'y'),tr(-ox,0,0)))
    p('pivot','Steel',join(on(disc(32,w-1,w+7,2.5),(0,0,0),'x'),on(disc(32,w-1,w+7,2.5),(0,0,0),'-x')));p('pivot cap','Brass',join(on(disc(13,w+6,w+10,1.5),(0,0,0),'x'),on(disc(13,w+6,w+10,1.5),(0,0,0),'-x')))
    if bezel: p('pod bezel','Charcoal',loft([ring(w-6,h-6,c-2,L-3),ring(w-6,h-6,c-2,L+8),ring(w-10,h-10,c-3,L+12)]),1.5)
    p.ring=ring;p.F=F;p.w,p.h,p.L,p.c=w,h,L,c;p.body=b;return p
def barrel(p,name,x,y,a0,a1,r,ri=None,bone='leftLowerArm',brake=True,mat='Accent',seg=28,tipmat='Charcoal'):
    ri=r*.62 if ri is None else ri
    p(name,mat,on(tube(r,ri,a0,a1,1.8,seg),(x,y,0)),0,bone);p(name+' bore','Glass',on(disc(ri+.4,a0,a1-14,.3,20),(x,y,0)),0,bone)
    if brake: p(name+' brake',tipmat,on(tube(r+4,ri+2,a1-26,a1-4,2,seg),(x,y,0)),0,bone)
def fender(k,name,bone,wheels,x0,x1,zmin,mat='Ceramic',o0=27,o1=35):
    # plate that follows the upper run of a belt
    a,n,_,_=hull2(wheels,o0,8);b,_,_,_=hull2(wheels,o1,8)
    def up(P): i=np.where(P[:,1]>zmin)[0];s=np.where(np.diff(i)>1)[0];i=np.r_[i[s[0]+1:],i[:s[0]+1]] if len(s) else i;return P[i]
    A,B=up(a),up(b);return k.add(name,bone,mat,prism(np.vstack([A,B[::-1]]),x0,x1,'x'),0,deg=50)
def crawler(k,pre,bone,wheels,lanes,sprocket,frame_x=None,axle=None,fend=True,zmin=None,pitch=32):
    # triangular running gear: belt, wheels, side frame, fender
    track(k,pre,bone,wheels,lanes,sprocket=sprocket,pitch=pitch,band=6,pad=12,grs=16,wx=6)
    for i,(x0,x1) in enumerate(lanes):
        if fend: fender(k,'%s fender%d'%(pre,i),bone,wheels,x0-3,x1+3,zmin,o0=20,o1=27)

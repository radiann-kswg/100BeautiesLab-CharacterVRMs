# kit.py  small builder for the armed gear: closed solids, one bone each, modelled in the standing pose (mm) and carried back to the rest pose.
# front = -y, left = +x, up = +z.  Everything is built on the left side; mirror=True makes the right-hand twin on the matching bone.
import bpy,bmesh,math,numpy as np
from mathutils import Matrix,Vector
TAU=math.tau
def rot(ax,deg): return np.array(Matrix.Rotation(math.radians(deg),4,Vector(ax)))
def tr(x,y,z): M=np.eye(4);M[:3,3]=(x,y,z);return M
def frame(o,u,v,w=None):
    # local x,y,z -> world directions u,v,w at origin o (mm)
    u,v=np.array(u,float),np.array(v,float);u/=np.linalg.norm(u);v=v-u*(u@v);v/=np.linalg.norm(v);w=np.cross(u,v) if w is None else np.array(w,float)
    M=np.eye(4);M[:3,0]=u;M[:3,1]=v;M[:3,2]=w/np.linalg.norm(w);M[:3,3]=o;return M
def ap(M,v): v=np.asarray(v,float);return v@M[:3,:3].T+M[:3,3]
# ---- shapes: return (verts Nx3, faces list) in local mm
def join(*ms):
    V=[];F=[];n=0
    for v,f in ms: V.append(np.asarray(v,float));F+=[tuple(i+n for i in q) for q in f];n+=len(v)
    return np.vstack(V),F
def move(m,M): return ap(M,m[0]),m[1]
def loft(rings):
    n=len(rings[0]);V=np.vstack(rings);F=[tuple(range(n))[::-1]]
    for k in range(len(rings)-1):
        a=k*n;b=a+n
        F+=[(a+i,a+(i+1)%n,b+(i+1)%n,b+i) for i in range(n)]
    F.append(tuple(range((len(rings)-1)*n,len(rings)*n)));return V,F
def prism(poly,lo,hi,ax='z'):
    # polygon (u,v) pushed along ax; ax 'x': (u,v)=(y,z), 'y': (x,z), 'z': (x,y)
    P=np.asarray(poly,float)
    def r(h):
        c=np.full(len(P),float(h))
        return np.c_[c,P] if ax=='x' else np.c_[P[:,0],c,P[:,1]] if ax=='y' else np.c_[P,c]
    return loft([r(lo),r(hi)])
def box(lo,hi):
    lo,hi=np.array(lo,float),np.array(hi,float);return prism([(lo[0],lo[1]),(hi[0],lo[1]),(hi[0],hi[1]),(lo[0],hi[1])],lo[2],hi[2])
def octa(w,h,c,cx=0,cy=0,c2=None):
    # rectangle 2w x 2h with cut corners; c2 = the cut on the lower pair
    d=c if c2 is None else c2
    return np.array([(w,-h+d),(w,h-c),(w-c,h),(-w+c,h),(-w,h-c),(-w,-h+d),(-w+d,-h),(w-d,-h)],float)+[cx,cy]
def lathe(prof,seg=32,ph=0,hole=False):
    # prof: (radius, height) list, closed onto the axis (or onto itself when hole=True), turning about local z
    P=list(prof);A=[TAU*i/seg+ph for i in range(seg)];V=[];F=[];idx=[]
    for r,h in P:
        if r<1e-6: idx.append([len(V)]);V.append((0,0,h))
        else: idx.append(list(range(len(V),len(V)+seg)));V+=[(r*math.cos(a),r*math.sin(a),h) for a in A]
    K=len(P);pairs=[(i,(i+1)%K) for i in range(K)] if hole else [(i,i+1) for i in range(K-1)]
    for a,b in pairs:
        A_,B_=idx[a],idx[b]
        for i in range(seg):
            j=(i+1)%seg
            if len(A_)==1 and len(B_)==1: continue
            if len(A_)==1: F.append((A_[0],B_[j],B_[i]))
            elif len(B_)==1: F.append((A_[i],A_[j],B_[0]))
            else: F.append((A_[i],A_[j],B_[j],B_[i]))
    return np.array(V,float),F
def disc(r,h0,h1,ch=1.5,seg=32): c=min(ch,(h1-h0)*.45,r*.4);return lathe([(0,h0),(r-c,h0),(r,h0+c),(r,h1-c),(r-c,h1),(0,h1)],seg)
def tube(ro,ri,h0,h1,ch=1.2,seg=28): return lathe([(ri,h0),(ro-ch,h0),(ro,h0+ch),(ro,h1-ch),(ro-ch,h1),(ri+ch,h1),(ri,h1-ch)],seg,hole=True)
def dome(r,seg=32,n=8,h=None): h=r if h is None else h;return lathe([(0,-h)]+[(r*math.cos(t),h*math.sin(t)) for t in np.linspace(-math.pi/2,math.pi/2,2*n+1)[1:-1]]+[(0,h)],seg)
AX={'x':frame((0,0,0),(0,1,0),(0,0,1)),'y':frame((0,0,0),(0,0,1),(1,0,0)),'z':np.eye(4),'-y':frame((0,0,0),(1,0,0),(0,0,1)),'-x':frame((0,0,0),(0,0,1),(0,1,0)),'-z':frame((0,0,0),(0,1,0),(1,0,0))}
def on(m,o,ax='z'): return move(m,tr(*o)@AX[ax])
def hull2(circ,off,step=6.0):
    # outline of a belt drawn round circles (y,z,r), off outside them; evenly spaced closed list of (point, outward normal)
    pts=[]
    for y,z,r in circ: a=np.linspace(0,TAU,180,endpoint=False);pts.append(np.c_[y+(r+off)*np.cos(a),z+(r+off)*np.sin(a)])
    from scipy.spatial import ConvexHull
    P=np.vstack(pts);h=P[ConvexHull(P).vertices];d=np.linalg.norm(np.roll(h,-1,0)-h,axis=1);L=d.sum();s=np.r_[0,np.cumsum(d)];Q=np.vstack([h,h[:1]])
    n=int(round(L/step));t=np.arange(n)*L/n;X=np.c_[np.interp(t,s,Q[:,0]),np.interp(t,s,Q[:,1])];T=np.roll(X,-1,0)-np.roll(X,1,0);T/=np.linalg.norm(T,axis=1)[:,None]
    return X,np.c_[T[:,1],-T[:,0]],T,L
def text(s,font,size,width=None,align='LEFT',depth=2.0):
    # engraved-look raised lettering from the User's own typeface, local x right / y up / z out
    cu=bpy.data.curves.new('t','FONT');cu.body=s;cu.font=font;cu.size=size;cu.align_x=align;cu.extrude=depth/2;cu.resolution_u=3
    o=bpy.data.objects.new('t',cu);bpy.context.scene.collection.objects.link(o);dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-3);bmesh.ops.dissolve_limit(bm,angle_limit=math.radians(1),verts=bm.verts,edges=bm.edges)
    v=np.array([x.co[:] for x in bm.verts]);f=[tuple(q.index for q in p.verts) for p in bm.faces];bm.free();bpy.data.objects.remove(o);bpy.data.curves.remove(cu);bpy.data.meshes.remove(me)
    if width: v[:,:2]*=width/(np.ptp(v[:,0]) or 1)
    v[:,2]+=depth/2;return v,f
class Kit:
    def __init__(k,src):
        bpy.ops.wm.open_mainfile(filepath=src);k.s=bpy.context.scene;k.s.frame_set(1)
        k.arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0];bpy.context.view_layer.update();k.coll=k.arm.users_collection[0];k.log=[]
        k.P={b.name:np.array(b.matrix) for b in k.arm.pose.bones};k.R={b.name:np.array(b.matrix_local) for b in k.arm.data.bones}
        k.cb=[c for l in k.arm.animation_data.action.layers for st in l.strips for c in st.channelbags][0]
        k.S={n:k.P[n]@np.linalg.inv(k.R[n]) for n in k.P}   # rest -> standing pose
    def bone(k,n): return n
    def parts(k,bone): return [o for o in bpy.data.objects if o.type=='MESH' and [g.name for g in o.vertex_groups]==[bone]]
    def drop(k,*names):
        for n in names:
            for q in ({n,n.replace('left','right')} if 'left' in n else {n}):
                o=bpy.data.objects.get(q)
                if o: bpy.data.objects.remove(o,do_unlink=True)
                else: print('drop: not found',q)
    def dropwhere(k,fn):
        n=[o.name for o in bpy.data.objects if o.type=='MESH' and not o.name.startswith('Core_') and fn(o.name,[g.name for g in o.vertex_groups])]
        for x in n: bpy.data.objects.remove(bpy.data.objects[x],do_unlink=True)
        return n
    def posed(k,o):
        v=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',v);return ap(k.S[o.vertex_groups[0].name],v.reshape(-1,3))*1000
    def repose(k,o,M):
        # move an existing part by M (4x4, mm, standing pose)
        b=o.vertex_groups[0].name;v=ap(M,k.posed(o))/1000;v=ap(np.linalg.inv(k.S[b]),v);o.data.vertices.foreach_set('co',v.ravel());o.data.update()
    def mesh(k,name,bone,mat,m,bevel=0,seg=2,flat=False,deg=32):
        v,f=m;me=bpy.data.meshes.new(name);me.from_pydata((np.asarray(v)).tolist(),[],[list(q) for q in f]);bm=bmesh.new();bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4);bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
        if bevel:
            e=[e for e in bm.edges if len(e.link_faces)==2 and e.calc_face_angle(0)>math.radians(24)]
            bmesh.ops.bevel(bm,geom=e,offset=bevel,offset_type='OFFSET',segments=seg,profile=.5,affect='EDGES',clamp_overlap=True)
            bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-3)
        op=sum(1 for e in bm.edges if not e.is_manifold);vol=bm.calc_volume()
        if vol<0: bmesh.ops.reverse_faces(bm,faces=bm.faces)
        if op: print('  open edges',name,op)
        bm.to_mesh(me);bm.free()
        T=np.linalg.inv(k.S[bone]);w=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',w);w=ap(T,w.reshape(-1,3)/1000);me.vertices.foreach_set('co',w.ravel())
        me.materials.append(bpy.data.materials[mat]);me.polygons.foreach_set('use_smooth',[not flat]*len(me.polygons))
        me.update();o=bpy.data.objects.new(name,me);k.coll.objects.link(o)
        if not flat:
            me.set_sharp_from_angle(angle=math.radians(deg));bpy.context.view_layer.objects.active=o
            wn=o.modifiers.new('wn','WEIGHTED_NORMAL');wn.keep_sharp=True;wn.weight=80
            for q in bpy.context.selected_objects: q.select_set(False)
            o.select_set(True);bpy.ops.object.modifier_apply(modifier='wn')
        o.parent=k.arm;o.vertex_groups.new(name=bone).add(list(range(len(me.vertices))),1.0,'REPLACE');mo=o.modifiers.new('Rigid','ARMATURE');mo.object=k.arm;o['ArmedKit']=True
        k.log.append(dict(name=name,bone=bone,mat=mat,open=op,verts=len(me.vertices)));return o
    def add(k,name,bone,mat,m,bevel=0,mirror=True,**kw):
        r=[k.mesh(name,bone,mat,m,bevel,**kw)]
        if mirror:
            v,f=m;q=np.asarray(v,float).copy();q[:,0]*=-1
            r.append(k.mesh(name.replace('left','right'),bone.replace('left','right'),mat,(q,[tuple(x)[::-1] for x in f]),bevel,**kw))
        return r
    def cut(k,obs,m,mirror=True):
        # drill/cut closed tool m out of each object (left one first, then the mirrored twin)
        for i,o in enumerate(obs):
            v,f=m;v=np.asarray(v,float).copy()
            if i and mirror: v[:,0]*=-1;f=[tuple(x)[::-1] for x in f]
            b=o.vertex_groups[0].name;me=bpy.data.meshes.new('cut');me.from_pydata(ap(np.linalg.inv(k.S[b]),v/1000).tolist(),[],[list(q) for q in f]);bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
            c=bpy.data.objects.new('cut',me);k.s.collection.objects.link(c);mo=o.modifiers.new('cut','BOOLEAN');mo.operation='DIFFERENCE';mo.solver='EXACT';mo.object=c
            bpy.context.view_layer.objects.active=o
            for q in bpy.context.selected_objects: q.select_set(False)
            o.select_set(True);bpy.ops.object.modifier_move_to_index(modifier='cut',index=0);bpy.ops.object.modifier_apply(modifier='cut');bpy.data.objects.remove(c);bpy.data.meshes.remove(me)
            o.vertex_groups[0].add(list(range(len(o.data.vertices))),1.0,'REPLACE')
    # ---- motion: turn a bone about a world axis through its head, on top of the standing pose
    def fc(k,bone,prop,i):
        dp='pose.bones["%s"].%s'%(bone,prop);f=k.cb.fcurves.find(dp,index=i);return f or k.cb.fcurves.new(dp,index=i,group_name=bone)
    def turn(k,bone,axis,deg,NF=205):
        # deg: list of NF angles; the parents keep the standing pose
        pb=k.arm.pose.bones[bone];pb.rotation_mode='QUATERNION';par=pb.parent.name;rel=np.linalg.inv(k.R[par])@k.R[bone];h=k.P[bone][:3,3];Q=[];prev=None
        for d in deg:
            W=tr(*h)@rot(axis,d)@tr(*-h)@k.P[bone];B=np.linalg.inv(rel)@np.linalg.inv(k.P[par])@W;q=np.array(Matrix(B[:3,:3].tolist()).to_quaternion())
            if prev is not None and q@prev<0: q=-q
            Q.append(q);prev=q
        Q=np.array(Q)
        for i in range(4):
            f=k.fc(bone,'rotation_quaternion',i)
            while len(f.keyframe_points): f.keyframe_points.remove(f.keyframe_points[0],fast=True)
            f.keyframe_points.add(NF);co=np.empty(NF*2);co[0::2]=np.arange(1,NF+1);co[1::2]=Q[:,i];f.keyframe_points.foreach_set('co',co)
            for p in f.keyframe_points: p.interpolation='LINEAR'
            f.update()
    def save(k,out):
        bpy.ops.outliner.orphans_purge(do_recursive=True);k.s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=out,compress=True);print('saved',out,'parts',len(k.log),'open',[l['name'] for l in k.log if l['open']])
def ease(t): t=np.clip(t,0,1);return t*t*(3-2*t)

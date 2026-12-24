"""Mechanical joints in millimetres. Build once in Blender. Bake only local slides and turns."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector, Quaternion
Y=Vector((0,1,0))
def axis(d):
    return Y.rotation_difference(d.normalized())
def action(bag,pb,attr,values):
    path=pb.path_from_id(attr)
    for i,track in enumerate(np.array(values).T):
        fc=next((f for f in bag.fcurves if f.data_path==path and f.array_index==i),None)
        if not fc:fc=bag.fcurves.new(path,index=i)
        fc.keyframe_points.clear()
        fc.keyframe_points.add(205)
        fc.keyframe_points.foreach_set('co',np.c_[np.arange(1,206),track].astype('f').ravel())
        for pt in fc.keyframe_points:pt.interpolation='LINEAR'
        fc.update()

class Joints:
    def __init__(self,s,arm,bag,make):
        self.arm,self.s,self.bag,self.make=arm,s,bag,make
        self.jigs=[]
        self.motions=[]
        self.joints={}
        self.pose={}
        for key,color in {'dark':(.043,.051,.067),'brass':(.486,.255,.047),'steel':(.275,.314,.365),'joint':(.106,.122,.149)}.items():
            if 'v2_'+key not in bpy.data.materials:
                bpy.data.materials.new('v2_'+key).diffuse_color=(*color,1)
    def bone(self,part):
        return self.s.objects[part].vertex_groups[0].name
    def measure(self,plan):
        for side in ['L','R']:
            for spec in plan.values():
                for k in ('a','b'):
                    name=self.bone(self.mirror(spec[k],side))
                    self.pose[name]=[]
        for f in range(1,206):
            self.s.frame_set(f)
            for k,m in self.pose.items():
                b=self.arm.pose.bones[k]
                m.append(b.matrix@b.bone.matrix_local.inverted())
        self.s.frame_set(88)
    def mirror(self,k,side):
        if side=='L':return k
        return k.replace('V2_L ','V2_R ').replace('181.L.','181.R.').replace('frame B','frame A').replace('helmet B','helmet A')
    def add_bone(self,k,p,parent,q):
        self.jigs.append((k,p.copy(),parent,q.copy()))
    def lathe(self,k,b,mat,p,q,rings,n=20,closed=True):
        # Positive winding around +Y. Profile goes along +Y on the outside.
        v=[];fs=[]
        for y,r in rings:
            for j in range(n):
                phi=2*math.pi*j/n
                v.append(tuple((p+q@Vector((r*math.cos(phi),y,-r*math.sin(phi))))*.001))
        for i in range(len(rings)-int(not closed)):
            l=i*n;h=(i+1)%len(rings)*n
            for j in range(n):
                z=(j+1)%n
                fs.append((l+j,l+z,h+z,h+j))
        if not closed:
            fs.extend([(0,i+1,i) for i in range(1,n-1)])
            fs.extend([(h,h+i,h+i+1) for i in range(1,n-1)])
        self.make(None,k,np.array(v),np.array([t for f in fs for t in ([f] if len(f)==3 else [(f[0],f[1],f[2]),(f[0],f[2],f[3])])]),bpy.data.materials['v2_'+mat],b)
    def bearing(self,k,b,p,post,r,w):
        q=axis(p-post)
        L=(p-post).length
        d=w*r
        self.lathe(k+' foot',b,'joint',post,q,[(-.4,.57*d),(.1,.69*d),(.83,.67*d),(1.45,.46*d),(L,.46*d)],16,False)
        self.lathe(k+' ball',b,'brass',p,q,[(r*math.sin(t),r*math.cos(t)) for t in np.linspace(-1.54,1.54,17)],20,False)
    def build(self,tag,side,spec):
        prefix='Ram.'+tag+'.'+side
        def socket(j,key):
            mesh=self.mirror(spec[key],side)
            b=self.bone(mesh)
            T=self.pose[b][0].inverted()
            def rest(name):
                p=Vector(spec[name]);p.x*=1 if side=='L' else -1
                return (T@(p*.001))*1000
            p=rest(j)
            return b,p,rest('post'+j),[1000*(m@(p*.001)) for m in self.pose[b]]
        a,A,footA,U=socket('A','a')
        c,C,footC,V=socket('C','b')
        ra,rc=[r*.85 for r in spec['r']]
        self.bearing(prefix+'.A',a,A,footA,ra,spec.get('widthA',1))
        self.bearing(prefix+'.B',c,C,footC,rc,spec.get('widthC',1))
        span=np.array([(v-u).length for u,v in zip(U,V)]+[(C-A).length])
        H=span-ra-rc-.22
        for count in range(2,9):
            length=min(H)-.6*(count-1)
            steps=(H-length)/(count-1)
            if length-max(steps)>1.25:break
        assert length-max(steps)>1.25,(tag,side,H.min(),H.max(),length)
        R=axis(C-A)
        # The first joint owns the swing. Its children can only slide along local Y.
        series=[]
        q=R
        for w,u,v in zip(self.pose[a],U,V):
            q=(q@Y).rotation_difference((v-u).normalized())@q
            local=R.inverted()@w.to_quaternion().inverted()@q
            local.normalize()
            if series and local.dot(series[-1])<0:local.negate()
            series.append(local)
        taper=np.linspace(ra*.885,ra*.365,count)
        prev=a
        for j,r in enumerate(taper):
            name=prefix+'.'+str(j)
            p=A+R@Y*(ra+.11+j*steps[-1])
            self.add_bone(name,A if not j else p,prev,R)
            if j==0:self.motions.append((name,'rotation_quaternion',series))
            else:self.motions.append((name,'location',[(0,(d-steps[-1])*.001,0) for d in steps[:-1]]))
            # Internal bore and lead-in. The gland stays on the fixed tube.
            x=taper[j+1]+.13 if j+1<count else r*.35
            self.lathe(name+' sleeve',name,('dark' if j==0 else 'steel' if j%2 else 'joint'),p,R,[(0,r-.13),(.42,r),(length-.45,r),(length,r-.13),(length,x),(0,x)],24)
            if j==0:
                self.lathe(name+' gland',name,'joint',p,R,[(length-4,r+.08),(length-3.45,r+.52),(length-.53,r+.52),(length-.18,r+.04),(length-4,r-.05)],24)
                self.lathe(name+' index',name,'brass',p,R,[(length-6,r+.16),(length-4.6,r+.16),(length-4.6,r-.04),(length-6,r-.04)],24)
            if j==count-1:
                self.lathe(name+' nose',name,'steel',p,R,[(length-.50,r+.03),(length-.15,r+.38),(length+.12,r+.38),(length+.12,r-.12),(length-.50,r-.12)],24)
            prev=name
        self.joints[prefix]=dict(parent=a,tip=c,root_mm=list(A),socket_mm=list(C),radii=[ra,rc],stages=count,barrel_mm=length,stroke_mm=[min(span),max(span)],engagement_mm=length-max(steps))
    def rocker(self):
        # Single rear rocker, pivot and axle. Both rollers are captive on the axle.
        name='Stay181.Rocker'
        guide=self.bone('V2_stay arm')
        pivot=Vector((0,91,39.8))
        axle=Vector((0,118,20))
        q=axis(Vector((1,0,0)))
        self.add_bone(name,pivot,guide,Quaternion())
        for obj in list(self.s.objects):
            if obj.name.startswith(('V2_stay1 ','V2_stay-1 ')):
                obj.vertex_groups[0].name=name
        # The old tyre had a notch where the previous mount crossed it.
        # The fork now runs between the rollers. Restore both continuous treads.
        for h in (-1,1):
            key='V2_stay%d tyre'%h
            bpy.data.objects.remove(self.s.objects[key],do_unlink=True)
            center=axle+Vector((h*24,0,0))
            self.lathe(key,name,'black',center,q,[(-7.9,18.1),(-7.45,19.1),(-6.5,19.8),
                (-5.4,20),(-2.4,20),(-2.1,19.44),(-1.55,19.44),(-1.25,20),
                (1.25,20),(1.55,19.44),(2.1,19.44),(2.4,20),(5.4,20),(6.5,19.8),
                (7.45,19.1),(7.9,18.1),(7.9,13.2),(7.15,12.6),(-7.15,12.6),(-7.9,13.2)],48)
        # Replace the old fork end up to the knee with a machined strut and a through-pin.
        old=self.s.objects['V2_stay arm']
        import bmesh
        bm=bmesh.new();bm.from_mesh(old.data)
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=(0,0,.068),plane_no=(0,0,1),clear_inner=True)
        bm.to_mesh(old.data);bm.free()
        top=Vector((0,85,72))
        self.lathe('Stay181.Strut',guide,'joint',pivot,axis(top-pivot),[(0,7),(6,8),(26,9),(32,9),(35,7.5)],8,False)
        self.lathe('Stay181.Pin',guide,'brass',pivot,q,[(-14.6,4.1),(-14.1,4.6),(14.1,4.6),(14.6,4.1)],16,False)
        self.lathe('Stay181.Yoke',guide,'dark',pivot,q,[(-8.55,7),(-7.8,8),(7.8,8),(8.55,7),(8.55,4.5),(-8.55,4.5)])
        for h in [-1,1]:
            d=Vector((h*11.8,0,0))
            self.lathe('Stay181.Hinge'+str(h),name,'steel',pivot+d,q,[(-2.8,6.5),(-2,7.3),(2,7.3),(2.8,6.5),(2.8,4.93),(-2.8,4.93)])
            self.lathe('Stay181.Link'+str(h),name,'dark',pivot+d,axis(axle-pivot),[(5,2.52),(9,2.85),(27,2.85),(33.6,2.6)],8,False)
        self.lathe('Stay181.Axle',name,'joint',axle,q,[(-27,3.8),(-17,4.2),(-15,5),(15,5),(17,4.2),(27,3.8)],20,False)
        def rot(f):
            u=max(0,min(1,(min(f,206-f)-29)/10))
            return Quaternion((1,0,0),math.radians(64)*(1-u*u*(3-2*u)))
        self.motions.append((name,'rotation_quaternion',[rot(f) for f in range(1,206)]))
    def finish(self):
        bpy.ops.object.select_all(action='DESELECT')
        self.arm.select_set(True)
        bpy.context.view_layer.objects.active=self.arm
        bpy.ops.object.mode_set(mode='EDIT')
        for k,p,parent,q in self.jigs:
            b=self.arm.data.edit_bones.new(k)
            b.head=p*.001
            b.tail=b.head+(q@Y)*.012
            b.align_roll(q@Vector((0,0,1)))
            b.parent=self.arm.data.edit_bones[parent]
        bpy.ops.object.mode_set(mode='OBJECT')
        for k,attr,values in self.motions:
            b=self.arm.pose.bones[k]
            b.rotation_mode='QUATERNION'
            action(self.bag,b,attr,values)
        self.s.frame_set(88)

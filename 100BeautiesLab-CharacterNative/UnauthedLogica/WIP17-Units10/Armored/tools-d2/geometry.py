"""Host armor from the two linked rough scenes, in Blender world mm."""
from source import *
K='Black ceramic'
def difference(mesh,cutter):
    obj,tool=[bpy.data.objects.new('Temporary',m) for m in (mesh,cutter)]
    for o in (obj,tool):bpy.context.scene.collection.objects.link(o)
    mod=obj.modifiers.new('Mill','BOOLEAN')
    mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=tool
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    result=bpy.data.meshes.new_from_object(ev)
    for o in (obj,tool):bpy.data.objects.remove(o,do_unlink=True)
    assert len(result.polygons)>0
    return result

def stamp(m,i,face,y0,z0):
    # Front of the die (-Y) points along the outward normal.
    c=Carrier('Mark'+str(i))
    scale={'LE2':1,'LR1':1,'LR3':.52}[unit]
    if i>0:
        with bpy.data.libraries.load(str(proof)) as (src,dst):
            dst.meshes=[k for k in src.meshes if '7 solids' in k]
        logo,=dst.meshes
        for v in logo.vertices:
            x,y,z=v.co*1000
            v.co=(face-y,y0+scale*(-73+.59*x),z0+.59*scale*z)
        m=difference(m,logo)
        fac.textmesh(c,'АМ-ЛГ 755ИУ.'+fac.cyr,142*scale,24*scale,lambda x,y,z:(face+z*.42/.225,y0+33*scale+x,z0+y),A)
    else:
        fac.textmesh(c,fac.number,117*scale,52*scale,lambda x,y,z:(-face-z*.6/.225,y0-x,z0+y),D,True)
    return difference(m,c.parts[0])

def assembled(add):
    with bpy.data.libraries.load(str(study)) as (_,tar):
        tar.scenes=[unit+'-armed',unit+'-armed-LD1']
    plain,combined=tar.scenes
    paired={o.data for o in combined.objects if o.type=='MESH'}
    assert sum('armor_id' in o for o in combined.objects)==418
    def emit(bone,m,mat,label,plate=None):
        m.calc_loop_triangles()
        v=np.array([v.co[:] for v in m.vertices])
        f=np.array([t.vertices[:] for t in m.loop_triangles])
        if plate:
            i,face,y,z=plate
            tri=v[f]
            depth=face-i*tri[:,:,0].mean(1)
            mask=(depth>.001)&(depth<.61)&(abs(tri[:,:,1]-y).max(1)<109)&(abs(tri[:,:,2]-z).max(1)<32)
            assert mask.sum()>50,(label,mask.sum())
            add(bone,A if mat==D else D,label,v,f[mask])
            f=f[~mask]
        add(bone,mat,label,v,f)
    def fit(m,axis,mid,factor,off=0):
        for v in m.vertices:v.co[axis]=mid+(v.co[axis]-mid)*factor+off
    def move(m,x=0,y=0,z=0):m.transform(M.Translation((x,y,z)))
    head,end={'LE2':(180,220),'LR1':(168,208),'LR3':(164,204)}[unit]
    arms={'LE2':(285,432),'LR1':(256,379),'LR3':(306,475)}[unit]
    shoulder={'LE2':(336,475),'LR1':(307,422),'LR3':(357,526)}[unit]
    index=0
    for o in sorted(plain.objects,key=lambda v:v.name):
        if o.type!='MESH' or not o.data.name.startswith(unit+' ' ) and not o.data.name.startswith(unit+'.Closed '):continue
        door='.Closed.' in o.name
        uid=o.name.split()[1]
        n=int(uid.split('.')[-1])
        label=uid+' '+o.data.name.split(' ',1)[1].split('.')[0]
        kind=label.split(' ',1)[1]
        if not door:assert o.data in paired
        mat=o.data.materials[0].name.split('.')[0]
        m=o.data.copy()
        m.transform(M.Scale(1000,4))
        bone='chest';plate=None
        if door:
            i=-1 if n<22 else 1
            bone='DoorR' if i<0 else 'DoorL'
            fit(m,0,0,.948,i*.65)
            fit(m,2,915,.92)
        elif n==82:fit(m,1,672.5,.989)
        elif n==78 or 107<=n<head:
            bone='Hatch'
            if n==78:
                fit(m,0,0,.82);fit(m,2,915,.946);fit(m,1,-190,.7,-37)
            if n==107:fit(m,1,-262.5,.21)
            if unit=='LE2':
                if 149<=n<=170:
                    bone='Shutter'
                    if n<=151:fit(m,1,-359,.52)
                for k,start in enumerate((117,133)):
                    if start<=n<start+12 and (n-start)%3!=1:mat='in'+str(4*k+(n-start)//3)
                if n in (132,148):mat='out'+str(int(n==148))
            elif unit=='LR1':
                for k,start in enumerate((117,138)):
                    if start<=n<start+16:
                        j,r=divmod(n-start,8)
                        if r in (0,2,5):mat='in'+str(4*k+2*j+int(r!=0))
                if n in (137,158):mat='out'+str(int(n==158))
            else:
                for j,start in enumerate([117,127,135,143]):
                    if start<=n<start+(6 if not j else 4) and kind=='input':mat='in'+str(j)
                    if n==start+(7 if not j else 5):mat='sum'+str(j)
                if n==154:mat='out0'
        elif head<=n<end:
            bone='head'
        elif n>=end:
            for j,first in enumerate(legs):
                if first<=n<first+({'LE2':65,'LR1':48,'LR3':51}[unit]):
                    bone=feet[j]
                    if unit=='LR3' and kind=='hot edge':mat='in'+str([2,0,3,1][j])
            for j,i in enumerate((-1,1)):
                h='right' if i<0 else 'left'
                if arms[j]<=n<shoulder[j]:
                    r=n-arms[j]
                    bone=h+('UpperArm' if r<7 else 'LowerArm' if r<18 else 'Hand')
                if unit=='LE2':
                    if 461<=n<=469:bone='Blade'
                    if n in (366,505):fit(m,1,-126,.54)
                if unit=='LR1':
                    for t,(side,k) in forks.items():
                        if t<=n<t+9:bone=fork(side,k)
                if kind in ('gate pier','pivot guard','pauldron') and n>=shoulder[j] and n<shoulder[j]+20:
                    face,y,z={'LE2':(545,1,1231),'LR1':(476.5,0,1100),'LR3':(458,0,1094)}[unit]
                    plate=(i,face,y,z)
                    m=stamp(m,*plate)
        # Recess just the blade tangs that crossed the casing and guards.
        if bone=='Blade' or bone.startswith('Fork'):
            for v in m.vertices:
                p=v.co
                if bone=='Blade':
                    if p.z>677:p.z=677+(p.z-677)*.46
                else:
                    if p.z<1200:p.z=1200+(p.z-1200)*.385
                    if abs(p.x)<300:p.x=math.copysign(300+(abs(p.x)-300)*.39,p.x)
        if unit=='LR3' and kind in ('piston','boot','fold','stop'):
            # Alternating samples of the four 24-sided rings, same bevel and caps.
            assert len(m.vertices)==96
            rows=np.array([v.co[:] for v in m.vertices]).reshape(4,24,3)[:,::2]
            assert np.linalg.norm(rows[0].mean(0)-rows[-1].mean(0))>1
            faces=[(r*12+j,r*12+k,r*12+k+12,r*12+j+12)
                   for r in range(3) for j in range(12) for k in [(j+1)%12]]
            faces.extend([tuple(reversed(range(12))),tuple(range(36,48))])
            m=bpy.data.meshes.new('Reduced')
            m.from_pydata(rows.reshape(-1,3).tolist(),[],faces)
            bm=bmesh.new();bm.from_mesh(m)
            if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
            bm.to_mesh(m);bm.free()
        if kind in ('hot edge','heater') and mat==B:mat='Heater'
        emit(bone,m,mat,label,plate)
        index+=1
    print('rough parts',index,flush=True)
    bpy.data.batch_remove(ids=list(tar.scenes)+list({o for sc in tar.scenes for o in sc.objects}))
    def finish(key,c):
        for j,m in enumerate(c.parts):emit(key,m,m.materials[0].name.split('.')[0],c.key+str(j)+' '+m.name)
    for prefix,y in [('',0),('Guest',430)]:
        for j,key in enumerate(('Rail','SlideA','SlideB','Tray')):
            c=Carrier(prefix+key)
            for i in (-1,1):
                c.box('track',(i*72,y,727+3.5*j),(33-j*5,302,3),D if j%2 else A,.65)
            if j==3:
                c.box('seat',(0,y,738.1),(136,235,4.2),D,1)
                for i in (-1,1):c.box('lip',(i*72,y,739),(6,205,3),P,.7)
            finish(prefix+key if j else 'chest',c)
    c=Carrier('Hinge')
    for i in (-1,1):
        c.pin('pin',(i*156,-266,1136),11,46,D,X,16)
        c.box('lug',(i*156,-265,1127),(35,14,27),A,2)
        c.bolt((i*179,-266,1136),i*X,7,A)
    finish('Hatch',c)
    c=Carrier('Guide')
    for i in (-1,1):
        c.box('rail',(i*181,-148,1095),(11,202,13),D,1.4)
        c.box('strut',(i*182,-249,1114),(11,6,49),A,1.25)
        c.box('cap',(i*187,-259,1136),(7,26,13),D,1.5)
    finish('HatchGuide',c)
    if unit=='LE2':
        c=Carrier('BladeRoot')
        c.pin('pivot',(522,-397,719),20,113,A,X,24)
        c.box('tang',(522,-375,718),(79,49,22),D,4)
        finish('Blade',c)
    if unit=='LR1':
        for h,j in forks.values():
            i=1 if h=='L' else -1
            key=fork(h,j)
            c=Carrier(key+'Root')
            c.pin('pivot',(i*(352 if j<0 else 362),j*79,1156),16,83,A,Y,24)
            c.box('tang',(i*(335 if j<0 else 391),j*79,1158),(74,65,18),D,4)
            finish(key,c)
    c=Carrier('Trim')
    for i in (-1,1):
        c.box('split',(i*113,11,1509.35),(2,208,1.2),K,.35)
        for y in (-125,128):c.bolt((i*102,y,1507.99),Z,4,A)
        for y in (0,430):
            c.box('split',(i*269.4,y,1048),(1.6,189,3),K,.45)
    finish('chest',c)
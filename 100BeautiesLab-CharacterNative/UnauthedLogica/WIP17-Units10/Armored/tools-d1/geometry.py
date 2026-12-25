"""Preserve each armor_id. All finishing is in component-local mm."""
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

def engrave(m,side):
    c=Carrier('Type'+side)
    if side=='L':
        with bpy.data.libraries.load(str(proof)) as (src,dst):
            dst.meshes=[k for k in src.meshes if '7 solids' in k]
        logo,=dst.meshes
        for v in logo.vertices:
            x,y,z=v.co*1000
            v.co=(x*.41-54,y-114.5,z*.41)
        m=difference(m,logo)
        fac.textmesh(c,'АМ-ЛГ 755ИУ.ЛД1',103,19,lambda x,y,z:(x+22,-114.5-z*(.42/.225),y),A)
    else:
        fac.textmesh(c,'60',108,41,lambda x,y,z:(x,-114.5-z*(.6/.225),y),A,True)
    m=difference(m,c.parts[0])
    return m

def assembled(add):
    items,poses,scenes=inventory()
    tool=Carrier('Counterbore')
    centres=[V((100*cos(rad(45*j-67.5)),0,100*sin(rad(45*j-67.5)))) for j in range(4)]
    for p in centres:tool.pin('clearance',p-400*Y,24,100,K,Y,24)
    cache={}
    def emit(key,label,m,mat,pose,plate=False):
        m.calc_loop_triangles()
        v=np.array([v.co[:] for v in m.vertices])
        f=np.array([t.vertices[:] for t in m.loop_triangles])
        w=v@np.array(pose)[:3,:3].T+np.array(pose)[:3,3]
        if plate:
            dark=v[f,1].mean(1)<-113.8
            dark &= v[f,1].mean(1)>-114.48
            dark &= (abs(v[f,0]).max(1)<77)&(abs(v[f,2]).max(1)<23)
            assert sum(dark)>50
            add(key,A,label,w,f[dark])
            f=f[~dark]
        add(key,mat,label,w,f)
    for uid,o in sorted(items.items()):
        side,section,part=uid.split('.')
        n=int(part)
        key=dict(Rotor='GunSpin',Shoe='GunGrip',Belt='Belt',Hood='Hood',Pylon='Latch',Shin='Shin')[section]+side
        plate=section=='Belt' and n==2
        if o.data not in cache or plate:
            m=o.data.copy()
            m.transform(M.Scale(1000,4))
            if section=='Shoe' and n==5:
                c=Carrier('Deck')
                pts=[(-59,-120),(59,-120),(101,-78),(101,78),(59,120),(-59,120),(-101,78),(-101,-78)]
                c.mesh('deck',[(x,y,z) for z in (110,120) for x,y in pts],
                    [tuple(range(8)),tuple(range(8,16))]+[(a,b,b+8,a+8) for a in range(8) for b in [(a+1)%8]],A,4.8)
                m=c.parts[0]
            if section=='Shin':
                # Recess the ankle pads at the latching faces. Keep the visible greave.
                for v in m.vertices:
                    if v.co.y>60:v.co.y=60+(v.co.y-60)*.32
                    if n in (0,12,16):
                        if v.co.z<30:v.co.z=12+(v.co.z*.6)
                        elif v.co.z>255:v.co.z=255+(v.co.z-255)*.44
            if section=='Rotor' and n in (70,71,74,75):
                m.transform(M.Translation(X*9+Z*(5 if n>72 else -5)))
            if plate:m=engrave(m,side)
            if section=='Pylon' and n in (24,25):m.transform(M.Translation(X*7))
            if section=='Pylon':
                for v in m.vertices:
                    if v.co.z < -197:v.co.z=-197+(v.co.z+197)*.2
            if section=='Rotor':
                if n==0:
                    for v in m.vertices:
                        if v.co.y>-10:v.co.y=-10+(v.co.y+10)*.68
                if n in (4,5,6):
                    for cutter in tool.parts:m=difference(m,cutter)
                if 7<=n<55:
                    j,h=divmod(n-7,12)
                    p=centres[j]
                    c=Carrier('Barrel'+str(n))
                    if h==0:c.pin('tube',p-202*Y,26,338,A,Y,32)
                    if h==6:c.ring('guide',p-445*Y,33,9,8,A,Y)
                    if h==7:c.pin('bore',p-420*Y,23,92,K,Y,32)
                    if h==11:c.ring('flange',p-437*Y,36,12,13,A,Y)
                    if c.parts:m=c.parts[0]
            cache[o.data]=m
        if section=='Rotor' and 7<=n<55 and 7<=(n-7)%12<=10:
            key='Barrel'+side+str(1+(n-7)//12)
        m=cache[o.data]
        emit(key,uid,m,o.data.materials[0].name,poses[0][uid],plate)
    for sc in list(scenes):bpy.data.scenes.remove(sc)
    # Seat and three nested rail stages stay with the core at hand-off.
    for key,z,width in [('BaseRail',608,26),('SlideA',610,22),('SlideB',612,18),('Tray',614.16,14)]:
        c=Carrier(key)
        for i in (-1,1):
            c.box('track',(i*83,0,z),(width,222,1.7),A if key in ('BaseRail','SlideB') else D,.45)
        if key=='Tray':
            c.box('saddle',(0,0,614.16),(151,195,2.08),D,.54)
            for i in (-1,1):
                c.box('lip',(i*75.8,0,614.16),(1.3,162,1.7),A,.4)
                c.box('stop',(i*84,-101,618),(11,15,7),P,1.3)
        for m in c.parts:emit(key,m.name,m,m.materials[0].name,M.Identity(4))
    for side in 'RL':
        c=Carrier('Finish'+side)
        for i in (-1,1):
            c.box('seam',(i*88,0,120),(3,180,1.6),K,.5)
            for j in (-1,1):
                c.bolt((i*72,j*96,120),Z,6,D)
                c.box('split',(i*95,j*149,18),(3,2,128),K,.55)
        for m in c.parts:emit('GunGrip'+side,m.name,m,m.materials[0].name,poses[0][side+'.Shoe.000'])
    return poses

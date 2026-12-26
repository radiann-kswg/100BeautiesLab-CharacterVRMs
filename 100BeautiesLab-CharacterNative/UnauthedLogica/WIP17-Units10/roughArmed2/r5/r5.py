"""Blender 5.3.1 --background --factory-startup --disable-autoexec --offline-mode
--python-exit-code 1 -P r5.py -- silhouette | check | preview | final
All dimensions in the detail constructors are mm. Source armatures are in m.
The four source scenes are appended independently. Never save back to Armored.
"""
import bpy, sys, json, math
import numpy as np
from pathlib import Path
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree

out=Path(__file__).resolve().parent
W=out.parents[1]
cache=W.parents[2]/'.cache/units10/rough2-r5'
cache.mkdir(exist_ok=True,parents=True)
mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'check'
assert mode in ('silhouette','check','preview','final')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.refresh_devices()
for d in prefs.devices:
    d.use=d.type=='OPTIX' and '5060 Ti' in d.name
gpu=[d.name for d in prefs.devices if d.use]
assert gpu
print('OptiX only',gpu,flush=True)
Z=V((0,0,1))
views={
    1: [('GunCycle',63,(.34,-1,.18),(0,-.06,.751),1.79),
        ('CoreTray',1,(-.72,1,.34),(0,-.05,.747),1.82)],
    2: [('BladeCycle',80,(.49,-1,.22),(.063,0,.68),1.83),
        ('BladeCycle',38,(-.72,1,.34),(.04,.01,.69),1.86)]}

def frame(s,spec):
    action,f,direction,focus,scale=spec
    rig=next(o for o in s.objects if o.type=='ARMATURE')
    rig.animation_data.action=None
    for pb in rig.pose.bones:
        pb.matrix_basis=Matrix.Identity(4)
    rig.animation_data.action=bpy.data.actions[s.name+' '+action]
    s.frame_set(f)
    cam=s.camera
    q=V(direction).to_track_quat('Z','Y')
    cam.location=V(focus)+q@Z*8
    cam.rotation_euler=q.to_euler()
    cam.data.ortho_scale=scale*1200/1180

def studio(s):
    r=s.render
    r.engine='CYCLES'
    s.cycles.device='GPU'
    s.cycles.samples={'silhouette':2,'preview':6}.get(mode,40)
    s.cycles.max_bounces=4
    s.cycles.use_denoising=mode!='silhouette'
    s.cycles.denoiser='OPTIX'
    r.resolution_x,r.resolution_y=1000,1200
    r.resolution_percentage={'silhouette':25,'preview':55}.get(mode,100)
    r.film_transparent=True
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGBA'
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.world=bpy.data.worlds.new(s.name+' Studio')
    s.world.use_nodes=True
    bg=s.world.node_tree.nodes['Background'].inputs
    bg[0].default_value=(.65,.77,1,1)
    bg[1].default_value=.55
    studio=bpy.data.collections.new(s.name+' Studio')
    s.collection.children.link(studio)
    for pos,power,size,color in [((-3,-4,6),530,4,(1,.94,.87)),((4,-1,3),305,3,(.78,.87,1)),((1,4,4),540,3,(.87,.95,1)),((-4,1,2),220,3,(.78,.87,1))]:
        data=bpy.data.lights.new('Softbox','AREA')
        data.energy=power
        data.size=size
        data.color=color
        light=bpy.data.objects.new(data.name,data)
        studio.objects.link(light)
        light.location=pos
        light.rotation_euler=(Z*.75-light.location).to_track_quat('-Z','Y').to_euler()
    cam=bpy.data.objects.new(s.name+' Orthographic',bpy.data.cameras.new('Camera'))
    studio.objects.link(cam)
    cam.data.type='ORTHO'
    s.camera=cam
    if mode=='silhouette':
        black=bpy.data.materials.new('Ink')
        black.use_nodes=True
        nt=black.node_tree
        ink=nt.nodes.new('ShaderNodeEmission')
        ink.inputs[0].default_value=(0,0,0,1)
        nt.links.new(ink.outputs[0],nt.nodes['Material Output'].inputs[0])
        s.view_layers[0].material_override=black

def load(n):
    root=W/f'Armored/7274IS{n}'
    with bpy.data.libraries.load(str(root/f'7274IS{n}-Armored-jointed.blend'),link=False) as (src,dst):
        dst.scenes=src.scenes
        dst.actions=src.actions
    s=dst.scenes[0]
    s.name=str(n)
    bpy.context.window.scene=s
    for a in dst.actions:
        a.name=f'{n} '+a.name.split('.')[0]
        a.use_fake_user=True
    mats={}
    for o in s.objects:
        o.name=f'{n} '+o.name
        if o.type=='MESH':
            m=o.data.materials[0]
            mats[m.name.split('.')[0].removeprefix('IS ')]=m
    for key,m in mats.items():
        m.name=f'{n} IS {key}'
    studio(s)
    return s,mats

def render(s,path):
    s.render.filepath=str(path)
    assert bpy.ops.render.render(write_still=True,scene=s.name)=={'FINISHED'}


X,Y=V((1,0,0)),V((0,1,0))
A,P,D,S,B='Armor','Plate','Frame','Steel','Input'

class Face:
    """Local tangent frame, including mirrored instances. Depth zero is the host skin."""
    def __init__(self,bone,label,p,u,v,normal):
        self.bone=bone
        self.label=label
        self.p,self.u,self.v,self.n=map(V,(p,u,v,normal))
        self.flip=u.cross(v).dot(normal)<0
        self.items=[]
        faces.append(self)

    def prism(self,xy,base,top,mat,bevel=0):
        # One-sided bevel. Intersect adjacent shifted edges for a constant width.
        loop=np.array(xy,dtype=float)
        edge=np.roll(loop,-1,0)-loop
        assert np.sum(loop[:,0]*edge[:,1]-loop[:,1]*edge[:,0])>0
        levels=[(loop,base)]
        if bevel:
            normals=edge[:,::-1]*[-1,1]/np.linalg.norm(edge,axis=1)[:,None]
            both=normals+np.roll(normals,1,0)
            inset=loop+bevel*both/(both*normals).sum(1)[:,None]
            assert ((np.roll(inset,-1,0)-inset)*edge).sum(1).min()>0
            levels.append((loop,top-bevel))
            loop=inset
        levels.append((loop,top))
        verts=[self.p+self.u*x+self.v*y+self.n*d for ring,d in levels for x,y in ring]
        k=len(loop)
        end=len(verts)-k
        polys=[tuple(reversed(range(k))),tuple(range(end,end+k))]
        for offset in range(0,end,k):
            for j in range(k):
                a,b=offset+j,offset+(j+1)%k
                polys.append((a,b,b+k,a+k))
        if self.flip:
            polys=[t[::-1] for t in polys]
        self.items.append((verts,polys,mat))

    def panel(self,x,y,w,h,cut,base,top,mat,bevel=0):
        l,r=x-w/2,x+w/2
        b,t=y-h/2,y+h/2
        c=cut
        loop=[(l+c,b),(r-c,b),(r,b+c),(r,t-c),(r-c,t),(l+c,t),(l,t-c),(l,b+c)]
        self.prism(loop if c else [(l,b),(r,b),(r,t),(l,t)],base,top,mat,bevel)

    def pin(self,x,y,z,r=6,mat=S):
        for rad,a,b,m in [(r+1,z-1,z+1,D),(r*.74,z+.5,z+3,mat)]:
            self.prism([(x+rad*math.cos(j*math.pi/3),y+rad*math.sin(j*math.pi/3))
                        for j in range(6)],a,b,m)

    def hatch(self,x,y,w,h,c=12):
        self.panel(x,y,w,h,c,-1,2,D)
        self.panel(x,y,w-5,h-5,c-2,1,7,P,2)
        for i in (-1,1):
            self.pin(x+i*(w/2-16),y+h/2-15,7,5)
        self.panel(x,y-h/2+11,w*.39,8,0,6,10,S)
        self.panel(x,y-h/2+11,3,9,0,9,10.6,D)

    def build(self,n,rig,mats,collection):
        name=f'{n} + {self.bone} | {self.label}'
        m=bpy.data.meshes.new(name)
        verts,polys,indices=[],[],[]
        for v,fs,mat in self.items:
            offset=len(verts)
            polys.extend(tuple(i+offset for i in f) for f in fs)
            verts.extend(p*.001 for p in v)
            if mat not in indices:
                m.materials.append(mats[mat])
                indices.append(mat)
        m.from_pydata(verts,[],polys)
        m.update()
        start=0
        for v,fs,mat in self.items:
            for f in m.polygons[start:start+len(fs)]:
                f.material_index=indices.index(mat)
            start+=len(fs)
        assert not m.validate()
        ob=bpy.data.objects.new(name,m)
        collection.objects.link(ob)
        ob['area']=self.bone
        ob['r5']=self.label
        ob.vertex_groups.new(name=self.bone).add(range(len(verts)),1,'REPLACE')
        ob.modifiers.new('Rigid','ARMATURE').object=rig

def crawler(i,side):
    # Split lower door follows the original hinge, including when fully open.
    f=Face('Hatch','Apron access',(0,-317,0),i*X,Z,-Y)
    f.hatch(126,819,145,112,16)
    for j in range(3):
        f.panel(148,802+10*j,57,3,0,6,8,D)
    f.prism([(27,675),(37,675),(37,879),(27,889)],-1,4,P,2)
    f.panel(39,782,3,182,0,-1,1,S)
    # Trim follows the folded blade instead of bridging the fold.
    up=V((0,.332,.943)).normalized()
    f=Face(side+'Foot','Lower wear strip',(207*i,-453,20),i*X,up,V((0,-up.z,up.y)))
    f.prism([(-70,22),(70,22),(70,42),(45,58),(-45,58),(-70,42)],-2,5,P,2)
    f.panel(0,39,76,3,0,4,6,S)
    for a in (-55,55):
        f.pin(a,37,5)
    up=V((0,-.383,.924)).normalized()
    f=Face(side+'Foot','Blade mounting shoe',(207*i,-361,293),i*X,up,V((0,-up.z,up.y)))
    f.panel(0,102,122,52,9,-2,3,S)
    f.panel(0,102,117,47,7,2,8,P,2)
    for a in (-42,42):
        f.pin(a,102,8)
    f.panel(0,102,46,9,0,7,10,D)
    f.panel(0,102,32,3,0,9,11,S)
    # The feed cover is aft of the rotating barrel and outside the sight arc.
    bone=side+'Hand'
    f=Face(bone,'Feed fairing',(0,0,702),i*X,Y,Z)
    for x in (328,504):
        f.panel(x,-216,36,173,9,-1,4,D)
        f.panel(x,-216,31,168,7,3,13,P,3)
        f.panel(x,-219,10,94,0,12,14,S)
        for y in (-282,-151):
            f.pin(x,y,13,5)
    f=Face(bone,'Feed race',(541,0,0) if i>0 else (-541,0,0),Y,Z,i*X)
    f.prism([(-219,496),(74,496),(116,524),(116,533),(-219,533),(-237,518)],-1,5,D,2)
    f.panel(-76,515,274,11,0,4,9,S,2)
    for y in (-185,-62,61):
        f.panel(y,515,18,33,0,4,12,P,2)
    f=Face(bone,'Breech lock',(416*i,224,587),i*X,Z,Y)
    for a in (-1,1):
        f.panel(0,a*56,82,22,6,-1,5,S,2)
        for x in (-27,27):
            f.pin(x,a*56,5,5,P)
    f=Face(side+'UpperArm','Drive access',(416*i,128,0),i*X,Z,Y)
    f.hatch(0,934,136,102)
    for j in range(3):
        f.panel(0,920+11*j,75,3,0,6,8,S)
    f=Face(side+'UpperArm','Yoke rib',(531*i,0,0),Y,Z,i*X)
    f.prism([(-79,832),(-59,832),(-31,870),(59,870),(76,887),(-42,887)],-1,7,P,2)
    for a in (-33,45):
        f.pin(a,878,7,5)
    f=Face(side+'LowerArm','Elbow keeper',(550*i,14,791),Y,Z,i*X)
    for a in (-51,51):
        f.pin(a,0,0,7,P)
    # Rear crossbar leaves the 381 sockets and their annular seats free.
    f=Face('chest','Rear catch '+side,(0,266,0),i*X,Z,Y)
    f.panel(149,998,25,68,6,-1,6,S,2)
    for z in (978,1018):
        f.pin(149,z,6,5,P)
    f=Face('chest','Rear hinge '+side,(0,246,0),i*X,Z,Y)
    f.panel(71,1075,83,24,6,-1,5,P,2)
    f.panel(71,1075,56,7,0,4,9,S)
    f.panel(71,1075,3,8,0,8,10,D)

def walker(i,side):
    f=Face('chest','Spine access '+side,(252*i,0,0),Y,Z,i*X)
    f.hatch(257,1111,171,110,17)
    for j in range(3):
        f.panel(280,1097+j*11,70,3,0,6,8,D)
    f=Face('chest','Louvre rail '+side,(0,392,0),i*X,Z,Y)
    for x in (46,227):
        f.panel(x,1149,17,153,0,-2,6,P,2)
        for z in (1090,1208):
            f.pin(x,z,6,5)
    f=Face('chest','Spine inlet '+side,(0,64,0),i*X,Z,-Y)
    f.panel(137,1239,126,22,6,-1,4,P,2)
    f.panel(137,1239,74,3,0,3,5,D)
    for a in (87,187):
        f.pin(a,1239,4,5)
    f=Face('Hatch','Grille saddle '+side,(0,-356,0),i*X,Z,-Y)
    for z in (946,1110):
        f.panel(182,z,53,13,0,-1,5,P,2)
    for t in (-1,1):
        front=t<0
        upper=side+('UpperArm' if front else 'UpperLeg')
        lower=side+('LowerArm' if front else 'LowerLeg')
        foot=side+('Hand' if front else 'Foot')
        hip,knee=((V((i*354,-93,854)),V((i*220,-409,564))) if front else
                  (V((i*260,141,803)),V((i*468,317,564))))
        axis=(knee-hip).normalized()
        # Restrict the saddle to the fixed sleeve, between existing crimp rings.
        normal=V((0,t,0))
        normal=(normal-axis*axis.dot(normal)).normalized()
        u=axis.cross(normal)
        f=Face(upper,'Hydraulic saddle',hip.lerp(knee,.285)+normal*62,u,axis,normal)
        f.panel(0,0,62,48,7,-11,4,D,2)
        f.panel(0,0,57,43,6,3,9,P,2)
        f.panel(0,0,12,47,0,8,12,S)
        for a in (-17,17):
            f.pin(a,0,9,6)
        # Pinned flanges, separate from both the telescoping rod and the blade.
        f=Face(lower,'Knee retainer',knee+i*X*102,Y,Z,i*X)
        f.panel(0,0,31,23,6,-2,4,D,2)
        f.pin(0,0,4,7,P)
        q=Matrix.Rotation(math.radians(-i*t*18),3,'Z')
        p=V((knee.x,knee.y,0))
        u,v=q@(i*X),q@(t*Y)
        f=Face(foot,'Blade shoe',p+v*72.5,u,Z,v)
        f.prism([(-32,405),(32,405),(26,464),(-26,464)],-2,4,D,2)
        f.prism([(-29,408),(29,408),(23,461),(-23,461)],3,10,P,2)
        for x in (-16,16):
            f.pin(x,424,10,5)
        f.panel(0,447,31,7,0,9,12,S)
        f=Face(foot,'Blade inner conduit',p-v*53,u,Z,-v)
        f.panel(0,444,84,24,6,-2,4,D,2)
        f.panel(0,444,55,7,0,3,7,S)
        for x in (-31,31):
            f.panel(x,444,12,23,0,3,10,P,2)



def lamps(n,mats,spec):
    clip,fr,*_=spec
    lights=json.loads((W/f'Armored/7274IS{n}/7274IS{n}-Armored-lights.json').read_text())
    if n==381:
        selection=lights['weights'][fr-1].index(1) if clip=='GunCycle' else 0
        values={f'Select{b}':(.5,.233,.032) for b in (4,2,1) if b & selection}
    elif n==382:
        values={k:((.016,.64,.72) if k=='cn4' else (.85,.43,.067))
                for k,w in zip(lights['expressions'],lights['weights'][fr-1]) if w and clip=='BladeCycle'}
    else:
        values={}
    for key,rgb in values.items():
        mats[key].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(*rgb,1)
    return values

def compare(n):
    # Concatenate two already colour-managed renders without a second view transform.
    ims=[bpy.data.images.load(str(p)) for p in (cache/f'{n}-old.png',out/f'{n}-stand.png')]
    canvas=bpy.data.images.new(f'{n} compare',2000,1200,alpha=True)
    arr=np.empty((1200,2000,4),np.float32)
    for j,im in enumerate(ims):
        a=np.empty(1200*1000*4,np.float32)
        im.pixels.foreach_get(a)
        arr[:,j*1000:(j+1)*1000]=a.reshape((1200,1000,4))
    canvas.pixels.foreach_set(arr.ravel())
    canvas.filepath_raw=str(out/f'{n}-compare.png')
    canvas.file_format='PNG'
    canvas.save()
    for im in ims+[canvas]:
        bpy.data.images.remove(im)

scenes={}
for n in (181,381,182,382):
    s,mats=load(n)
    scenes[n]=(s,mats)
    rig=next(o for o in s.objects if o.type=='ARMATURE')
    if mode=='silhouette':
        frame(s,views[n%10][0])
        render(s,cache/f'{n}-silhouette.png')
        continue
    faces=[]
    details=bpy.data.collections.new(f'{n} | R5')
    s.collection.children.link(details)
    for i,side in [(1,'left'),(-1,'right')]:
        (crawler if n%10==1 else walker)(i,side)
    for face in faces:
        face.build(n,rig,mats,details)
    s.frame_set(1)
    total=sum(len(o.data.loop_triangles) for o in s.objects if o.type=='MESH')
    shell=total-sum(len(o.data.loop_triangles) for o in s.objects if o.get('area')=='Core')
    added=sum(len(o.data.loop_triangles) for o in details.objects)
    print(n,'total',total,'shell',shell,'added',added,flush=True)
    s['Triangles']=total
    s['Exterior']=shell
    s['R5 added']=added
    assert total<=250000 and shell<=120000
    if mode in ('check','final'):
        verify(n,s,rig,details)
    frame(s,views[n%10][0])
    s.render.filepath=f'//{n}-stand.png'

if mode=='final':
    bpy.context.window.scene=scenes[181][0]
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.overlay.show_overlays=False
            sp.shading.color_type='MATERIAL'
            sp.region_3d.view_location=Z*.75
            sp.region_3d.view_distance=4
            sp.region_3d.view_rotation=V((.4,-1,.23)).to_track_quat('Z','Y')
            sp.region_3d.view_perspective='ORTHO'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'r5.blend'),compress=True)

if mode in ('preview','final'):
    for n,(s,mats) in scenes.items():
        bpy.context.window.scene=s
        details=next(c for c in s.collection.children if c.name==f'{n} | R5')
        for label,spec in zip(('stand','back'),views[n%10]):
            frame(s,spec)
            lit=lamps(n,mats,spec)
            if label=='stand' and mode=='final':
                details.hide_render=True
                render(s,cache/f'{n}-old.png')
                details.hide_render=False
            render(s,(out if mode=='final' else cache)/f'{n}-{label}.png')
            for key in lit:
                mats[key].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(0,0,0,1)
        if mode=='final':
            compare(n)


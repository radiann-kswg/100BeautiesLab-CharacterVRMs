"""Render geometry sampled from the final VRMs via the NVIDIA OptiX backend."""
from pathlib import Path
import bpy,sys,math
from mathutils import Vector
import numpy as np
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(W/'WIP13'))
from capture import Capture
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
dev=[d.name for d in prefs.devices if d.use];assert dev
print('GPU / OPTIX',dev,flush=True)
s.cycles.device='GPU';s.cycles.samples=10;s.cycles.use_denoising=True;s.cycles.denoiser='OPTIX'
s.cycles.max_bounces=5
s.render.resolution_x=2160;s.render.resolution_y=1056;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Overcast');s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.63,.75,.95,1)
s.world.node_tree.nodes.get('Background').inputs[1].default_value=.52
def surface(m,c):
    m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=c
    bs.inputs['Roughness'].default_value=.34
    bs.inputs['Metallic'].default_value=.32 if max(c[:3])<.6 else .12
    if c[1]>.45 and c[0]<.14 and c[2]>.5:
        bs.inputs['Emission Color'].default_value=c
        bs.inputs['Emission Strength'].default_value=.6
    return bs
bpy.ops.mesh.primitive_plane_add(size=120)
floor=bpy.data.materials.new('Studio floor')
bs=surface(floor,(.47,.57,.67,1));bs.inputs['Roughness'].default_value=.85;bs.inputs['Metallic'].default_value=0
bpy.context.object.data.materials.append(floor)
def lamp(pos,energy,size,color):
    bpy.ops.object.light_add(type='AREA',location=pos)
    o=bpy.context.object;o.data.energy=energy;o.data.size=size;o.data.color=color
    o.rotation_euler=(Vector((0,0,.6))-o.location).to_track_quat('-Z','Y').to_euler()
lamp((-3,-4,5),370,4,(1,.935,.84))
lamp((3,-2,3),175,3,(.75,.87,1))
lamp((.9,2.4,3.8),420,3,(.94,.98,1))
bpy.ops.object.camera_add(location=(0,-8,2.8))
cam=s.camera=bpy.context.object
cam.data.type='ORTHO';cam.data.ortho_scale=1.96
cam.rotation_euler=(Vector((0,0,.31))-cam.location).to_track_quat('-Z','Y').to_euler()
def label(x,y,txt,size,align='CENTER',teal=False):
    font=bpy.data.curves.new('Caption','FONT');font.body=txt;font.size=size
    font.align_x=align;font.align_y='CENTER'
    file=Path('C:/Windows/Fonts/bahnschrift.ttf')
    if file.exists():font.font=bpy.data.fonts.load(str(file),check_existing=True)
    o=bpy.data.objects.new('Caption',font);s.collection.objects.link(o)
    o.parent=cam;o.location=(x,y,-1.0);o.visible_shadow=False
    m=bpy.data.materials.new('Ink');m.use_nodes=True;tree=m.node_tree
    em=tree.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value=(.007,.17,.20,1) if teal else (.012,.035,.06,1)
    tree.links.new(em.outputs[0],tree.nodes['Material Output'].inputs[0]);font.materials.append(m)
from mathutils import Matrix
import re,json
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
out.mkdir(parents=True,exist_ok=True)
def move(x,y,z):return Matrix.Translation((.001*x,.001*y,.001*z))
def r(a):return Matrix.Rotation(math.radians(a),4,'Z')
def plate(parent,x,y,z,dy,dx=12,h=38,col=(.037,.052,.074,1)):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o=bpy.context.object;o.name='IO carrier';o.parent=parent
    o.location=(x*.001,y*.001,z*.001)
    o.scale=(.001*dx,.001*dy,.001*h)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    mod=o.modifiers.new('Edge','BEVEL');mod.width=min(.008,min(dx,dy,h)*.00026);mod.segments=3
    m=bpy.data.materials.new('Base');surface(m,col);o.data.materials.append(m)
def plot(n,model,mode,offset):
    f=1 if mode=='C' else 88
    cap=Capture(model)
    pivot=bpy.data.objects.new('Section '+mode,None);s.collection.objects.link(pivot)
    cap.create(s,pivot);cap.pose(f)
    report={'vrm':cap.source,'omitted':[],'indicators':{},'transfers':[]}
    for key,o in cap.objects.items():
        group=cap.nodes[cap.bind[key]]['name']
        term=re.match(r'^(V2_|Seat )([LR])[ _]pin(\d+)$',key)
        if term:
            # Use both the metal seat and the matching lamp, retaining the exact VRM materials.
            side=term[2];sg=1 if side=='L' else -1;i=int(term[3])
            if term[1]=='V2_':report['indicators'][key]=cap.color[key]
            if f==88:
                slot=cap.objects['Seat '+side+' pin%02d'%i]
                if not slot.get('reference'):
                    a=np.array([(slot.matrix_basis@v.co)[:] for v in slot.data.vertices])*1000
                    slot['reference']=list((a.max(0)+a.min(0))/2)
                a=Vector(slot['reference'])
                loc=(171*sg,(3.5-i)*10,322) if mode=='A' else (182*sg,(-94 if i<4 else 94)+(1.5-i%4)*10,217)
                o.matrix_basis=move(*loc)@r(sg*90)@move(*(-a))@o.matrix_basis
        elif group in ('Guide013','Guide029') or re.match('Armour [LR] pod lower',key):
            if key.startswith('Shoe '):o.hide_render=True
            elif f==88:
                sg=1 if group in ('Guide029','Sleeve L') else -1
                o.matrix_basis=move(-43*sg,0,-32)@o.matrix_basis
                report['transfers'].append(key)
        elif group in ('Guide012','Guide014','Guide015','Guide016','Guide017','Guide018','Guide019','Guide028','Guide030','Guide031','Guide032','Guide033','Guide034','Guide035','Sleeve L','Sleeve R','Shoe wrist L','Shoe wrist R') or key.startswith('Shoe shoulder bearing'):
            o.hide_render=True
        if o.hide_render:report['omitted'].append(key)
    assert len(report['indicators'])==16,report['indicators']
    for sg in [-1,1]:
        # One side block in both positions, flat casting in a 350 mm bay.
        # No shoulder axle, arm, wrist or connector block.
        x,y,z=(132,4,177) if f==1 else (141,0,308)
        plate(pivot,x*sg,y,z,105,49,72,(.76,.78,.8,1))
        for j in range(-3,4):
            plate(pivot,(x+24.4)*sg,y+j*10,z-23,6,2,6)
        if mode=='C':plate(pivot,155*sg,4,191,87)
        if mode=='A':plate(pivot,164*sg,0,322,87)
        if mode=='B':
            for y in [-94,94]:plate(pivot,175*sg,y,217,47)
    for m in {o.data.materials[0] for o in cap.objects.values()}:surface(m,tuple(m.diffuse_color))
    pivot.location.x=offset
    pivot.rotation_euler.z=math.radians(-48 if f==88 else -58)
    if f==1:pivot.location.z=.076
    label(offset,-.403,{'A':'A    /    BODY     8','B':'B    /    HIPS     4 + 4','C':'CORE    /    SIDE PLATE'}[mode],.030)
    return report
for n in ['182','382']:
    bpy.context.view_layer.update()
    src=W/'WIP16/series16/7274IS182' if n=='182' else W/'WIP17-FitStudy/Pilot-382/7274IS382'
    data={}
    for j,mode in enumerate('ABC'):
        data[mode]=plot(n,src,mode,(j-1)*.635)
    assert data['A']['indicators']==data['B']['indicators']==data['C']['indicators']
    label(-.915,.373,'7274IS'+n+'    /    I-O PLACEMENT',.037,'LEFT')
    label(.915,.373,'WIP17    /    STATIC TEST',.028,'RIGHT',True)
    s.render.filepath=str(out/(n+'-study.png'))
    bpy.ops.render.render(write_still=True)
    (out/(n+'-test.json')).write_text(json.dumps(data,indent=2))
    for o in list(s.objects):
        if o.parent or o.type=='EMPTY':o.hide_render=True

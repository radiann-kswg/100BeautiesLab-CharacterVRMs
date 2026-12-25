"""Rigid VRM 1.0 writer. Uses the same local transform convention as pack755."""
from source import *
import zlib

def spill():
    y,x=np.mgrid[:128,:256]
    x=(x+.5-128)*116/256
    w=(y+.5)/128
    # Recessed return above the lip and narrow reflected streak along the sill.
    power=np.where(w>.5, .94*np.exp(-(x/12)**2-(((w-.73)*34+1.3)/3.6)**2),
        .85*np.exp(-(x/15)**2-(((w-.22)*54+5)/4.6)**2))
    data=(255*np.clip(power,0,1)**(1/2.2)).round().astype('u1')
    def chunk(key,payload):
        return struct.pack('>I',len(payload))+key+payload+struct.pack('>I',zlib.crc32(key+payload))
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',256,128,8,2,0,0,0))+
        chunk(b'IDAT',zlib.compress(b''.join(b'\0'+np.repeat(row,3).tobytes() for row in data)))+chunk(b'IEND',b''))

def lighting(data):
    result={}
    imagefile=scratch/'spill.png'
    imagefile.write_bytes(spill())
    tex=bpy.data.images.load(str(imagefile))
    tex.pack()
    tex.filepath='//spill.png'
    for _,_,mat in data:
        if mat in result:continue
        base=mat
        alpha={'Glass':.055,'Bulb':.028,'Anode':.25,'Nickel':.32}.get(mat,1)
        if mat.startswith('Slot'):base='Spill'
        if mat.startswith('Wire'):base='Nickel';alpha=.15
        if mat.startswith('Gas'):base='Neon';alpha=.015
        r,g,b,metal,rough=palette[base]
        if mat.startswith('Gas'):r,g,b,metal,rough=.008,.006,.009,0,.86
        if mat==B:r,g,b,metal,rough=1,.195,.014,.35,.30
        m=bpy.data.materials.new('ID1 '+mat)
        m.use_nodes=True
        m.diffuse_color=(r,g,b,alpha)
        bs=m.node_tree.nodes.get('Principled BSDF').inputs
        bs['Base Color'].default_value=m.diffuse_color
        bs['Alpha'].default_value=alpha
        bs['Metallic'].default_value=metal;bs['Roughness'].default_value=rough
        bs['Emission Color'].default_value=(0,0,0,1)
        bs['Emission Strength'].default_value=1
        if mat.startswith('Slot'):
            node=m.node_tree.nodes.new('ShaderNodeTexImage')
            node.image=tex
            mix=m.node_tree.nodes.new('ShaderNodeVectorMath')
            mix.operation='MULTIPLY'
            mix.inputs[1].default_value=(0,0,0)
            m.node_tree.links.new(node.outputs[0],mix.inputs[0])
            m.node_tree.links.new(mix.outputs[0],bs['Emission Color'])
        result[mat]=m
    return result

def write(suffix,obj):
    path(suffix).write_text(json.dumps(obj,separators=(',',':'))+'\n',encoding='utf8')

def mtoon(desc,mat):
    # Closed shells: only draw the front face, even on the inactive layers.
    digit=mat.startswith(('Wire','Gas'))
    if not (digit or mat.startswith('Slot') or mat in ('Glass','Bulb')):return
    desc['doubleSided']=False
    pbr=desc['pbrMetallicRoughness']
    pbr.update(metallicFactor=0,roughnessFactor=1)
    # Black shade keeps a fully lit wire independent of the lighting direction.
    shade=[0,0,0] if digit else [v*.55 for v in pbr['baseColorFactor'][:3]]
    desc['extensions']={'VRMC_materials_mtoon':dict(specVersion='1.0',
        transparentWithZWrite=False,renderQueueOffsetNumber=-order.index(int(mat[-1])) if digit else 0,
        shadeColorFactor=shade,shadingToonyFactor=0,outlineWidthMode='none')}

def linear(rgb):
    return [((v/255+.055)/1.055)**2.4 if v>10 else v/3294.6 for v in rgb]

def export(objects,bind,parents,clips):
    raw=bytearray()
    views=[];acc=[];meshes=[];nodes=[];materials=[]
    keys=list(bind)
    def blob(buf):
        raw.extend(bytes(-len(raw)%4))
        views.append(dict(buffer=0,byteOffset=len(raw),byteLength=len(buf)))
        raw.extend(buf)
        return len(views)-1
    def put(values,kind=5126,bounds=False):
        a=np.asarray(values,dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[kind])
        w=a.shape[1] if a.ndim==2 else 1
        info=dict(bufferView=blob(a.tobytes()),componentType=kind,count=len(a),
                  type={1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4',16:'MAT4'}[w])
        if bounds:
            info.update(min=a.reshape(-1,w).min(0).tolist(),max=a.reshape(-1,w).max(0).tolist())
        acc.append(info)
        return len(acc)-1
    def xyz(p):return [p.x,p.z,-p.y]
    def quat(q):return [q.x,q.z,-q.y,q.w]
    ib=[]
    for key in keys:
        node=dict(name=key,translation=xyz(bind[key]-bind.get(parents[key],O)))
        children=[i for i,k in enumerate(keys) if parents[k]==key]
        if children:node['children']=children
        nodes.append(node)
        ib.append(np.array(M.Translation(xyz(-bind[key]))).T.flatten())
    skin=dict(joints=list(range(len(keys))),skeleton=0,inverseBindMatrices=put(ib))
    animations=[]
    for (name,count,channels),suffix in zip(clips,('tray','cycle')):
        time=put(np.arange(count)/24,bounds=True)
        anim=dict(name=name,channels=[],samplers=[])
        tracks=[]
        for (key,prop),values in channels.items():
            i=keys.index(key)
            rotation=prop=='rotation'
            arr=np.array([quat(v) if rotation else np.array(xyz(v))+nodes[i]['translation'] for v in values],dtype='f')
            anim['channels'].append(dict(sampler=len(tracks),target=dict(node=i,path=prop)))
            anim['samplers'].append(dict(input=time,output=put(arr),interpolation='LINEAR'))
            flip=[1,-1,-1,1] if rotation else [-1,1,1]
            tracks.append(dict(bone=key,rotation=rotation,data=(arr*flip).ravel().round(9).tolist()))
        animations.append(anim)
        write(suffix+'.json',dict(model=model,frames=count,fps=24,tracks=tracks))
    images=[dict(name='Socket falloff',mimeType='image/png',bufferView=blob(spill()))]
    ids={}
    def priority(o):
        mat=o.data.materials[0].name[4:]
        if mat in ('Glass','Bulb'):return 50
        if mat=='Anode':return 45
        if mat.startswith(('Wire','Gas')):return 30-2*order.index(int(mat[-1]))+int(mat.startswith('Gas'))
        return 1 if mat=='Nickel' else 0
    for obj in sorted(objects,key=priority):
        m=obj.data
        material=m.materials[0]
        mat=material.name[4:]
        if mat not in ids:
            ids[mat]=len(materials)
            bs=material.node_tree.nodes.get('Principled BSDF').inputs
            base=list(material.diffuse_color)
            desc=dict(name=material.name,pbrMetallicRoughness=dict(baseColorFactor=base,
                metallicFactor=bs['Metallic'].default_value,roughnessFactor=bs['Roughness'].default_value),
                emissiveFactor=[0,0,0])
            if base[3]<1:desc.update(alphaMode='BLEND',doubleSided=True)
            if mat.startswith('Slot'):desc['emissiveTexture']=dict(index=0)
            mtoon(desc,mat)
            materials.append(desc)
        j=keys.index(obj.vertex_groups[0].name)
        # Keep corner normals, vertex splits and independent touching shells.
        n=len(m.loops)
        index=np.empty(n,'i');m.loops.foreach_get('vertex_index',index)
        coords=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',coords)
        normals=np.empty(n*3,'f');m.corner_normals.foreach_get('vector',normals)
        normals=normals.reshape(-1,3)
        norm=np.linalg.norm(normals,axis=1)
        assert norm.min()>.99,(m.name,norm.min())
        arrays=[index[:,None],normals.round(5)]
        if m.uv_layers:
            uv=np.empty(n*2,'f');m.uv_layers.active.data.foreach_get('uv',uv)
            uv=uv.reshape(-1,2)
            arrays.append(uv)
        _,first,idx=np.unique(np.hstack(arrays),axis=0,return_index=True,return_inverse=True)
        def convert(a):return a[:,[0,2,1]]*[1,1,-1]
        attrib=dict(POSITION=put(convert(coords.reshape(-1,3)[index[first]]),bounds=True),
            NORMAL=put(convert(normals[first])),JOINTS_0=put(np.tile([j,0,0,0],(len(first),1)),5123),
            WEIGHTS_0=put(np.tile([1,0,0,0],(len(first),1))))
        if m.uv_layers:attrib['TEXCOORD_0']=put(uv[first]*[1,-1]+[0,1])
        nodes.append(dict(name=obj.name,skin=0,mesh=len(meshes)))
        meshes.append(dict(name=obj.name,primitives=[dict(attributes=attrib,indices=put(idx.ravel(),5125),material=ids[mat])]))
    custom={}
    wire=linear((255,138,51))
    gas=linear((255,106,26))
    for digit in range(10):
        binds=[]
        for prefix,rgb,alpha in [('Wire',wire,1),('Gas',gas,.34)]:
            idx=ids[prefix+str(digit)]
            binds.append(dict(material=idx,type='emissionColor',targetValue=[*rgb,1]))
            binds.append(dict(material=idx,type='color',targetValue=[0,0,0,alpha]))
        for bit in leaks:
            if digit&bit:
                binds.append(dict(material=ids['Slot'+str(bit)],type='emissionColor',
                                  targetValue=[*(v*.5 for v in gas),1]))
        custom['digit'+str(digit)]=dict(isBinary=False,materialColorBinds=binds)
    write('lights.json',dict(model=model,frames=480,fps=24,expressions=list(custom),
        weights=[state(f)[0] for f in range(480)]))
    normal=decode(corefile)[0]['extensions']['VRMC_vrm']
    human={name:dict(node=keys.index(name)) for name in normal['humanoid']['humanBones']}
    ext=dict(specVersion='1.0',meta=dict(normal['meta'],name=model),humanoid=dict(humanBones=human),
             expressions=dict(custom=custom))
    raw.extend(bytes(-len(raw)%4))
    doc=dict(asset=dict(version='2.0',generator='755IU Armored / Blender'),scene=0,
        scenes=[dict(nodes=[0]+list(range(len(keys),len(nodes))))],nodes=nodes,meshes=meshes,materials=materials,
        images=images,textures=[dict(source=0)],skins=[skin],animations=animations,
        extensionsUsed=['VRMC_vrm','VRMC_materials_mtoon'],
        extensions=dict(VRMC_vrm=ext),accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(raw))])
    data=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode()
    data+=b' '*(-len(data)%4)
    path('WIP.vrm').write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(data)+len(raw),len(data),b'JSON')+
        data+struct.pack('<I4s',len(raw),b'BIN\0')+raw)
    print('VRM',len(meshes),len(materials),len(raw),flush=True)

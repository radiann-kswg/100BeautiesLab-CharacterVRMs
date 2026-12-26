"""Rigid VRM 1.0 writer. Uses the same local transform convention as pack755."""
from source import *

def lighting(data,palette):
    for mat in decode(corefile)[0]['materials']:
        p=mat['pbrMetallicRoughness']
        palette['Core '+mat['name']]=(*p.get('baseColorFactor',[1]*4)[:3],p.get('metallicFactor',0),p.get('roughnessFactor',.4))
    result={}
    for _,_,mat in data:
        if mat in result:continue
        r,g,b,metal,rough=palette[mat]
        m=bpy.data.materials.new('IS '+mat)
        m.use_nodes=True
        m.diffuse_color=(r,g,b,.085 if mat=='Core Glass' else 1)
        bs=m.node_tree.nodes.get('Principled BSDF').inputs
        bs['Base Color'].default_value=m.diffuse_color
        bs['Alpha'].default_value=m.diffuse_color[3]
        bs['Metallic'].default_value=metal
        bs['Roughness'].default_value=rough
        scale=int(glow(mat) and mat not in lamps)
        bs['Emission Color'].default_value=(r*scale,g*scale,b*scale,1)
        bs['Emission Strength'].default_value=1
        result[mat]=m
    return result

def write(suffix,obj):
    path(suffix).write_text(json.dumps(obj,separators=(',',':'))+'\n',encoding='utf8')

def mtoon(desc,mat):
    if not glow(mat):return
    pbr=desc['pbrMetallicRoughness']
    pbr.update(metallicFactor=0,roughnessFactor=1)
    # 常に点く灯は地の色と発光が足されて白飛びする。色は発光だけに持たせる
    if mat=='Heater':desc['emissiveFactor']=list(palette[B][:3])
    elif max(desc['emissiveFactor'])>0:
        desc['emissiveFactor']=pbr['baseColorFactor'][:3]
        pbr['baseColorFactor']=[v*.08 for v in pbr['baseColorFactor'][:3]]+[1]
    desc['extensions']={'VRMC_materials_mtoon':dict(specVersion='1.0',
        transparentWithZWrite=False,renderQueueOffsetNumber=0,
        shadeColorFactor=[v*.55 for v in pbr['baseColorFactor'][:3]],shadingToonyFactor=0,outlineWidthMode='none')}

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
    for (name,count,channels),suffix in zip(clips,('tray','cycle','dock')):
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
    ids={}
    for obj in objects:
        m=obj.data
        material=m.materials[0]
        mat=material.name[3:]
        if mat not in ids:
            ids[mat]=len(materials)
            bs=material.node_tree.nodes.get('Principled BSDF').inputs
            base=list(material.diffuse_color)
            desc=dict(name=material.name,pbrMetallicRoughness=dict(baseColorFactor=base,
                metallicFactor=bs['Metallic'].default_value,roughnessFactor=bs['Roughness'].default_value),
                emissiveFactor=list(bs['Emission Color'].default_value[:3]))
            if mat=='Core Glass':desc.update(alphaMode='BLEND',doubleSided=True)
            mtoon(desc,mat)
            materials.append(desc)
        j=keys.index(obj.vertex_groups[0].name)
        # Keep corner normals, vertex splits and independent touching shells.
        n=len(m.loops)
        index=np.empty(n,'i');m.loops.foreach_get('vertex_index',index)
        coords=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',coords)
        m.update()
        assert len(m.corner_normals)==n,(m.name,len(m.corner_normals),n)
        normals=np.zeros(n*3,'f');m.corner_normals.foreach_get('vector',normals)
        normals=normals.reshape(-1,3)
        norm=np.linalg.norm(normals,axis=1)
        if (norm<.99).any():
            a,b,c=coords.reshape(-1,3)[index].reshape(-1,3,3).astype(float).transpose(1,0,2)
            n=np.cross(b-a,c-a)
            normals[norm<.99]=(n/np.linalg.norm(n,axis=1,keepdims=True))[np.flatnonzero(norm<.99)//3]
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
        nodes.append(dict(name=obj.name,skin=0,mesh=len(meshes),extras={'parts':json.loads(obj['parts'])}))
        meshes.append(dict(name=obj.name,primitives=[dict(attributes=attrib,indices=put(idx.ravel(),5125),material=ids[mat])]))
    custom={k:dict(isBinary=True,materialColorBinds=[dict(material=ids[k],
        type='emissionColor',targetValue=list(palette[b][:3])+[1])]) for k,b in lamps.items()}
    write('lights.json',dict(model=model,frames=96,fps=24,expressions=list(custom),weights=[signals(f) for f in range(1,97)]))
    normal=decode(corefile)[0]['extensions']['VRMC_vrm']
    human={name:dict(node=keys.index(name)) for name in normal['humanoid']['humanBones']}
    ext=dict(specVersion='1.0',meta=dict(normal['meta'],name=model),humanoid=dict(humanBones=human),
             expressions=dict(custom=custom))
    raw.extend(bytes(-len(raw)%4))
    doc=dict(asset=dict(version='2.0',generator='755IU Armored / Blender'),scene=0,
        scenes=[dict(nodes=[0]+list(range(len(keys),len(nodes))))],nodes=nodes,meshes=meshes,materials=materials,
        skins=[skin],animations=animations,
        extensionsUsed=['VRMC_vrm','VRMC_materials_mtoon'],
        extensions=dict(VRMC_vrm=ext),accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(raw))])
    data=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode()
    data+=b' '*(-len(data)%4)
    path('WIP.vrm').write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(data)+len(raw),len(data),b'JSON')+
        data+struct.pack('<I4s',len(raw),b'BIN\0')+raw)
    print('VRM',len(meshes),len(materials),len(raw),flush=True)


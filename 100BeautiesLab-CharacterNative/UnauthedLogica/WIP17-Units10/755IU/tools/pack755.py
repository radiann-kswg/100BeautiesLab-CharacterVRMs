"""Serialize one skin with rest-aligned rigid meshes and mirror WIP13's Unity tracks."""
from factory import *

def export(bones):
    raw=bytearray()
    views=[];acc=[];meshes=[];nodes=[];materials=[]
    keys=list(bones)
    def put(arr,kind=None,bounds=False):
        a=np.asarray(arr,dtype='<f4' if not kind else {5123:'<u2',5125:'<u4'}[kind])
        w=a.shape[1] if a.ndim==2 else 1
        raw.extend(bytes(-len(raw)%4))
        info=dict(bufferView=len(views),componentType=kind or 5126,count=len(a),type={1:'SCALAR',3:'VEC3',4:'VEC4',16:'MAT4'}[w])
        if bounds:
            info.update(min=a.reshape(-1,w).min(0).tolist(),max=a.reshape(-1,w).max(0).tolist())
        views.append(dict(buffer=0,byteOffset=len(raw),byteLength=a.nbytes))
        raw.extend(a.tobytes());acc.append(info)
        return len(acc)-1
    for k,(r,g,b,metal,rough) in palette.items():
        material=dict(name=k,pbrMetallicRoughness=dict(baseColorFactor=[r,g,b,.085 if k==G else 1],
            metallicFactor=metal,roughnessFactor=rough))
        if k==G:material.update(alphaMode='BLEND',doubleSided=True)
        if k in emission:material.update(emissiveFactor=[c*emission[k] for c in (r,g,b)])
        materials.append(material)
    def v(p):return [p.x,p.z,-p.y]
    def q(r):return [r.x,r.z,-r.y,r.w]
    tracks=[];anim=dict(name='CoreDeploy',channels=[],samplers=[])
    time=put(np.arange(205)/24,bounds=True)
    ib=[]
    for j,(k,c) in enumerate(bones.items()):
        node=dict(name=k,translation=v(c.rest.translation))
        children=[keys.index(t) for t,b in bones.items() if b.parent==k]
        if children:node['children']=children
        nodes.append(node)
        ib.append(np.array(M.Translation(v(-c.bind.translation))).T.flatten())
        for rot,prop,flip in [(False,'translation',[-1,1,1]),(True,'rotation',[1,-1,-1,1])]:
            values=np.array([q(r) if rot else v(p) for p,r in c.track],dtype='f')
            if abs(values-node.get(prop,[0,0,0,1])).max()<1e-7:continue
            anim['channels'].append(dict(sampler=len(tracks),target=dict(node=j,path=prop)))
            anim['samplers'].append(dict(input=time,output=put(values),interpolation='LINEAR'))
            tracks.append(dict(bone=k,rotation=rot,data=(values*flip).ravel().round(9).tolist()))
    (out/(tag+'-motion.json')).write_text(json.dumps(dict(model=tag,frames=205,fps=24,tracks=tracks),separators=(',',':'))+'\n',encoding='utf8')
    skin=dict(joints=list(range(len(keys))),skeleton=0,inverseBindMatrices=put(ib))
    for j,c in enumerate(bones.values()):
        for m in c.parts:
            nodes.append(dict(name=m.name,skin=0,mesh=len(meshes)))
            m.calc_loop_triangles()
            verts=[];normals=[];idx=[];seen={}
            cn=m.corner_normals
            for tri in m.loop_triangles:
                for i in tri.loops:
                    ix=m.loops[i].vertex_index
                    normal=v(cn[i].vector);k=(ix,*np.round(normal,5))
                    if k not in seen:
                        seen[k]=len(verts);verts.append(v(m.vertices[ix].co));normals.append(normal)
                    idx.append(seen[k])
            a=dict(POSITION=put(verts,bounds=True),NORMAL=put(normals),
                   JOINTS_0=put([[j,0,0,0]]*len(verts),5123),WEIGHTS_0=put([[1,0,0,0]]*len(verts)))
            meshes.append(dict(name=m.name,primitives=[dict(attributes=a,indices=put(idx,5125),material=list(palette).index(m.materials[0].name))]))
    meta=dict(name=tag,version='WIP17',authors=['RadianN_kswg / 100BeautiesLab.'],
              copyrightInformation='100BeautiesLab. Primary Works/Creations © 2021-2026 RadianN_kswg',
              licenseUrl='https://vrm.dev/licenses/1.0/',avatarPermission='onlyAuthor',commercialUsage='personalNonProfit',
              allowExcessivelySexualUsage=False,allowExcessivelyViolentUsage=False,allowPoliticalOrReligiousUsage=False,
              allowAntisocialOrHateUsage=False,creditNotation='required',allowRedistribution=False,
              modification='allowModification',otherLicenseUrl='https://creativecommons.org/licenses/by-nc/4.0/')
    human=['hips','spine','chest','neck','head']+[s+k for s in ('left','right') for k in ('Shoulder','UpperArm','LowerArm','Hand','UpperLeg','LowerLeg','Foot')]
    ext=dict(specVersion='1.0',meta=meta,humanoid=dict(humanBones={k:dict(node=keys.index(k)) for k in human}))
    doc=dict(asset=dict(version='2.0',generator='755IU / Blender'),scene=0,scenes=[dict(nodes=[0]+list(range(len(keys),len(nodes))))],
        nodes=nodes,meshes=meshes,materials=materials,skins=[skin],animations=[anim],extensionsUsed=['VRMC_vrm'],
        extensions=dict(VRMC_vrm=ext),accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(raw))])
    data=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode()
    data+=b' '*(-len(data)%4)
    (out/(tag+'-WIP.vrm')).write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(data)+len(raw),len(data),b'JSON')+data+struct.pack('<I4s',len(raw),b'BIN\0')+raw)


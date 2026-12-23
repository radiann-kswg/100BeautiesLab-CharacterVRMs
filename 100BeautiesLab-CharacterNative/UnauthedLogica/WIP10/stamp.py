"""Add flush facets to matching native VRM + glTF files without touching the rest pose or animation buffers."""
from crowns import *
from extract_motion import write_tracks
cache=Path('BeforeCrown')
def digits(n):
    i=next(m for m in numerals.doc['nodes'] if m['name']=='Brand'+n)
    v,f=numerals.part(numerals.doc['meshes'][i['mesh']]['primitives'][0])
    return v[f]*1000
def designation(num,target):
    # The comic reads '72' above '74' followed by a full-height unit number.
    blocks=[]
    def set_type(g,x,y,h):
        low=g.min((0,1));high=g.max((0,1))
        blocks.append((g-(low+high)/2)*h/(high-low)[1]+[x,y,0])
    seven,two,four=digits('07'),digits('20'),digits('14')
    for y,last in [(8.45,two[two[:,:,0].mean(1)<0]),(-8.45,four[four[:,:,0].mean(1)>-3.3])]:
        set_type(seven[seven[:,:,0].mean(1)>0],-6,y,14.8)
        set_type(last,5.7,y,14.8)
    unit=digits(num)
    set_type(unit,16+np.ptp(unit[:,:,0])*.5*31.7/np.ptp(unit[:,:,1]),0,31.7)
    geom=np.concatenate(blocks)
    lo=geom.min((0,1));hi=geom.max((0,1))
    scale=min((99 if num=='182' else 86)/(hi-lo)[0],(39 if num=='182' else 24.5)/(hi-lo)[1])
    geom=(geom-(lo+hi)*.5)*[scale,scale,1.0]
    geom[:,:,2]=np.sign(geom[:,:,2])*.90
    if num!='182':
        # Original type data, one line beneath the stacked serial on the same pauldron.
        v,f=models.part(models.doc['meshes'][model_id(num,True)]['primitives'][0])
        typeform=v[f]*1000
        typeform=(typeform-(typeform.max((0,1))+typeform.min((0,1)))/2)
        typeform[:,:,2]=np.sign(typeform[:,:,2])*.40
        geom=np.concatenate([geom+[0,5.8,0],typeform+[0,-13.4,-.60]])
    x,y,z=(target.max(0)+target.min(0))/2
    return geom[:,:,[0,2,1]]*[1,-1,1]+[x,y,z]
def label(k):
    if k=='left mantle':return 'ModelRU182'
    if k in ['Twin hood1','Helmet','Top bar']:return 'UnitNo_'+k
    return 'Core_LTI_'+k[5:] if k.startswith('Core_') else 'LTI_'+k
def patch(path,out,p0):
    src=open_model(path);d=src.doc;buf=bytearray(src.raw[src.start:])
    wrapper=None
    if path.suffix=='.glb':
        assert d['scenes'][0]['nodes']==[len(d['nodes'])-1]
        wrapper=d['nodes'].pop()
        assert set(wrapper)<=set(('name','children'))
    def add(a,t,role,fmt):
        idx=len(d['bufferViews'])
        a=np.ascontiguousarray(a,dtype={5123:'<u2',5125:'<u4',5126:'<f4'}[fmt])
        buf.extend(b'\0'*(-len(buf)%4))
        d['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=a.nbytes,target=34963 if role=='indices' else 34962))
        buf.extend(a.tobytes())
        acc=dict(bufferView=idx,componentType=fmt,count=len(a),type=t)
        if role=='POSITION':
            acc.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        d['accessors'].append(acc)
        return len(d['accessors'])-1
    armored='Armored' in path.name
    brown=len(d['materials'])
    d['materials'].append(dict(name='LTI burnt umber',pbrMetallicRoughness=maker.doc['materials'][0]['pbrMetallicRoughness']))
    def geometry(p,t,j):
        pts=t.astype('<f4')
        u,v=(pts[:,1:]-pts[:,:1]).transpose(1,0,2)
        normal=np.cross(u.astype('float64'),v.astype('float64'))
        size=np.linalg.norm(normal,axis=1)
        valid=size>1.e-16
        a=pts[valid].reshape(-1,3)
        assert len(a)>0
        normal=np.repeat(normal[valid]/size[valid,None],3,0)
        joints=np.zeros((len(a),4),dtype='uint16');joints[:,0]=j
        w=np.zeros((len(a),4),dtype='float32');w[:,0]=1
        p.update(indices=add(np.arange(len(a)),'SCALAR','indices',5125),attributes=dict(
            POSITION=add(a,'VEC3','POSITION',5126),NORMAL=add(normal,'VEC3','NORMAL',5126),
            JOINTS_0=add(joints,'VEC4','JOINTS_0',5123),WEIGHTS_0=add(w,'VEC4','WEIGHTS_0',5126)))
    if armored:
        num=path.name.split('-')[0][6:]
        key='Crown Penchant' if num=='182' else 'ID Penchant'
        host=src.nodes[key]
        p=d['meshes'][host['mesh']]['primitives'][0]
        v,f=data(src,key)
        j,m=p0[key]
        geometry(p,packed(designation(num,vworld(v,m)),m),j)
    for k,(kept,brand) in out.items():
        node=src.nodes[k];donor=d['meshes'][node['mesh']]['primitives'][0]
        geometry(donor,kept,p0[k][0])
        prim={'material':brown};geometry(prim,brand,p0[k][0])
        n=label(k)
        assert n not in src.nodes
        new=dict(mesh=len(d['meshes']),name=n,skin=node['skin'],extras=dict(InlayHost=k))
        d['meshes'].append(dict(name=n,primitives=[prim]))
        (wrapper if wrapper else d['scenes'][0])['children' if wrapper else 'nodes'].append(len(d['nodes']))
        d['nodes'].append(new)
    if wrapper:
        d['scenes'][0]['nodes']=[len(d['nodes'])]
        d['nodes'].append(wrapper)
    # Remove superseded host accessors only, remap every reference.
    attrs=[]
    for mesh in d['meshes']:
        for p in mesh['primitives']:
            attrs.extend([(p['attributes'],k) for k in p['attributes']]);attrs.append((p,'indices'))
    for skin in d['skins']:attrs.append((skin,'inverseBindMatrices'))
    for anim in d['animations']:
        for s in anim['samplers']:attrs.extend([(s,'input'),(s,'output')])
    ids=sorted({o[k] for o,k in attrs});remap={v:k for k,v in enumerate(ids)}
    for o,k in attrs:o[k]=remap[o[k]]
    d['accessors']=[d['accessors'][i] for i in ids]
    assert not d.get('images')
    used=sorted({a['bufferView'] for a in d['accessors']})
    offsets={i:j for j,i in enumerate(used)}
    for a in d['accessors']:a['bufferView']=offsets[a['bufferView']]
    views=[d['bufferViews'][i] for i in used]
    payload=bytearray()
    for v in views:
        payload.extend(b'\0'*(-len(payload)%4))
        old=v.get('byteOffset',0)
        v['byteOffset']=len(payload)
        payload.extend(buf[old:old+v['byteLength']])
    payload.extend(b'\0'*(-len(payload)%4))
    d['bufferViews']=views
    d["buffers"][0]["byteLength"]=len(payload)
    header=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode()
    header+=b' '*(-len(header)%4)
    path.write_bytes(struct.pack("<4sIII4s",b"glTF",2,28+len(header)+len(payload),len(header),b"JSON")+header+struct.pack("<I4s",len(payload),b"BIN\0")+payload)
def save(group,num,armor=False,ref=None):
    name='7274IS'+num+('-Armored' if armor else '')
    folder=Path(group)/('Armored' if armor else '')/name
    backup=cache/folder
    backup.mkdir(exist_ok=True,parents=True)
    for f in [name+'-WIP.vrm',name+'-motion.glb',name+'-WIP.blend','audit.json','bindings.json']:
        if not (backup/f).exists():shutil.copy2(folder/f,backup/f)
        elif not f.endswith('.blend'):shutil.copy2(backup/f,folder/f)
    out,p0,sums=process(folder,ref)
    assert min(sums)>.86
    for f in [name+'-WIP.vrm',name+'-motion.glb']:patch(folder/f,out,p0)
    write_tracks(folder)
    a=json.loads((folder/'audit.json').read_text(encoding='utf8'))
    b=json.loads((folder/'bindings.json').read_text(encoding='utf8'))
    for k in out:b['bindings'][label(k)]=b['bindings'][k]
    if armor:
        a['type_badge']='Crown Penchant' if num=='182' else 'ID Penchant'
        a['outer_mark']='numeric identifier and model number only'
    a['model_glyphs']=models.doc['meshes'][model_id(num,armor)].get('name',str(model_id(num,armor)))
    a['part_number']='АМ-ЛГ 7274ИС'+num if armor and num in ('181','182') else 'AM-LG 7274IS'+num
    a['parts']=len(b['bindings'])
    if armor:a['core_objects']=sum(k.startswith('Core_') for k in b['bindings'])
    a['inlay']={label(k):k for k in out}
    (folder/'audit.json').write_text(json.dumps(a,ensure_ascii=False,indent=2),encoding='utf8')
    (folder/'bindings.json').write_text(json.dumps(b,ensure_ascii=False,indent=2),encoding='utf8')
    return out,p0,sums
if __name__=='__main__':
    for n in sys.argv[1:]:
        ref=save('series10',n)
        save('series10',n,True,ref)
        if n=='181':save('ArmStudy',n)

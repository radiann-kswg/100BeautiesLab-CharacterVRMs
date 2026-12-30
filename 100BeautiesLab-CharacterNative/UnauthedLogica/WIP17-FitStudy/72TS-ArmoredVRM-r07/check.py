"""Read back actual H r07 triangles, joints, markings and tracks on the GPU.
Based on Core350-VRM-r01 audit_vrm and Core350-H-r01 sweep.
"""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gpu
from h_rig import (base, read, sha, unpack, names, paths, mesh, world, count, parent_of,
                   array, collapsed, C, mat, np, deepcopy, exterior, json)
from armored import PINS, target, carrier, save

gpu.init()
dev=gpu.platform.renderer_get()
assert 'NVIDIA' in dev,dev
print('GPU',dev,flush=True)
def shader(code,items,size=64):
    s=gpu.types.GPUShaderCreateInfo()
    s.local_group_size(size)
    s.push_constant('INT','total')
    for i,(name,kind,wr) in enumerate(items):
        s.storage_buf(i,kind,name+'[]',qualifiers={'READ','WRITE'} if wr else {'READ'})
    s.compute_source(code)
    return gpu.shader.create_from_info(s)
def up(arr,kind='FLOAT'):
    a=np.ascontiguousarray(arr,{'UINT':np.uint32,'FLOAT':np.float32,'INT':np.int32}[kind]).ravel()
    return gpu.types.GPUStorageBuf(gpu.types.Buffer(kind,a.size,a))
def run(sh,t,**kw):
    sh.bind()
    for k,b in kw.items():sh.storage_block(k,b)
    sh.uniform_int('total',int(t))
    rows=(int(t)+32767)//32768
    gpu.compute.dispatch(sh,(int(t)+rows-1)//rows,rows,1)
def raw(x):return np.asarray(x.read(),dtype=np.uint8).ravel().copy()

CHECK=shader(r"""
void main(){
    uint i=gl_GlobalInvocationID.x;
    if (i>=uint(total)*64u || i>=uint(outpos.length()))return;
    vec4 p=outpos[i], q=source[i];
    uint j=uint(p.w)*8u;
    vec3 u=(mat4(tf[j],tf[j+1],tf[j+2],tf[j+3])*vec4(p.xyz,1.0)).xyz;
    vec3 v=(mat4(tf[j+4],tf[j+5],tf[j+6],tf[j+7])*vec4(q.xyz,1.0)).xyz;
    float mm=length(u-v)*1000.;
    atomicMax(err[uint(p.w)],floatBitsToUint(mm));
    if(i%3u==0u){
        vec3 a=outpos[i+1].xyz-p.xyz,b=outpos[i+2].xyz-p.xyz;
        vec3 d=cross(a,b);
        if(dot(d,d)==0.)atomicAdd(err[0],1u);
    }
}
""",[('outpos','vec4',False),('source','vec4',False),('tf','vec4',False),('err','uint',True)])
def gpu_positions(k,g,r,d,t):
    # Every triangle is compared in its bone frame. No dependency on the original build masks.
    # Group by bone and material in the order in which the original meshes were emitted.
    nodes=names(g);R=world(d);W0=world(g);base_nodes=names(d)
    old={};new={};matName=lambda a,p:a['materials'][p['material']]['name']
    bind={}
    for i,node in enumerate(d['nodes']):
        if 'mesh' not in node:continue
        for v,f,p in mesh(d,t,node):
            key=(node['name'],matName(d,p));assert key not in old,key
            if not node['name'].startswith(k+'_'):
                # Match the vertex precision of the VRM POSITION stream. Also count
                # original collapses without treating quantization of a new skin as geometry.
                matrix=W0[nodes[node['name']]]
                stored=(v.astype('d')@matrix[:3,:3].T+matrix[:3,3]).astype('f')
                f=f[~collapsed(stored,f)]
                if not len(f): continue
            old[key]=(v[f],p,f)
    for j,n in enumerate(g['nodes']):
        if 'mesh' not in n:continue
        skin=g['skins'][n['skin']];joints=skin['joints']
        ib=array(g,r,skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
        for a,i in enumerate(joints):
            assert i not in bind and abs(ib[a].astype(float)@W0[i]-np.eye(4)).max()<1e-6
            bind[i]=ib[a]
        for v,f,p in mesh(g,r,n):
            attrs=p['attributes']
            jj=array(g,r,attrs['JOINTS_0'])[:,0];q=jj[f[:,0]]
            assert (array(g,r,attrs['WEIGHTS_0'])==[1,0,0,0]).all() and (jj[f]==q[:,None]).all()
            nn=array(g,r,attrs['NORMAL']);assert np.isfinite(nn).all() and abs(np.linalg.norm(nn,axis=1)-1).max()<.001
            for a in np.unique(q):
                key=(g['nodes'][joints[a]]['name'],matName(g,p));assert key not in new,key
                ft=f[q==a];new[key]=(v[ft],p,ft)
    assert set(old)==set(new),(set(old)-set(new),set(new)-set(old))
    expected=[];actual=[];keys=['reserved'];tf=np.zeros((len(old)+1,2,4,4),'f')
    uv_count=0
    for key,(v,p,f) in old.items():
        pos,pr,fr=new[key];assert v.shape==pos.shape,key
        if 'TEXCOORD_0' in p['attributes']:
            a=array(d,t,p['attributes']['TEXCOORD_0'])[f]
            b=array(g,r,pr['attributes']['TEXCOORD_0'])[fr]
            assert np.array_equal(a,b);uv_count+=1
        i=nodes[key[0]];q=base_nodes[key[0]];group=len(keys);keys.append(key)
        tf[group,0]=bind[i];tf[group,1]=np.linalg.inv(W0[i])@R[q]
        y=np.empty((pos.size//3,4),'f')
        y[:,:3]=pos.reshape(-1,3);y[:,3]=group;actual.append(y)
        z=y.copy();z[:,:3]=v.reshape(-1,3);expected.append(z)
    assert uv_count==2
    x=np.vstack(actual);y=np.vstack(expected)
    err=up(np.zeros(len(keys),'I'),'UINT')
    total=len(x);run(CHECK,(total+63)//64,outpos=up(x),source=up(y),tf=up(tf.transpose(0,1,3,2)),err=err)
    result=raw(err).view('I');mm=result[1:].view('f')
    arg=int(mm.argmax());assert np.isfinite(mm).all() and mm[arg]<.002,(keys[arg+1],mm[arg])
    print(k,dev,total//3,'faces',len(keys)-1,'groups','max mm',mm[arg],keys[arg+1],'zero',result[0],flush=True)
    return dict(device=dev,triangles=total//3,groups=len(keys)-1,zero_triangles=int(result[0]),
                max_bone_local_mm=float(mm[arg]),worst=keys[arg+1],serial_uv_groups=uv_count)
def tracks(g,r,name):
    a,=[x for x in g['animations']if x['name']==name]
    return paths(dict(g,animations=[a]),r)
def imageb(g,b):
    item,=g['images'];view=g['bufferViews'][item['bufferView']]
    x=view.get('byteOffset',0)
    return b[x:x+view['byteLength']]

def check_motion(k):
    f = target(k)
    info = read(f.parent/"build.json")
    source = carrier(k)
    assert info["sha"] == sha(f) and PINS[k] == info["carrier"] == sha(source)
    assert info["rig"] == sha(base(k))
    assert info["base"] == read(base(k).parent/"audit.json")["base"]
    g,r = unpack(f)
    d,t = unpack(source)
    old,s = unpack(base(k))
    h = exterior(k,old)
    assert count(g)+sum(x['total'] for x in info['collapsed'].values())==count(d)
    assert len(names(g))==len(g['nodes'])
    assert g['materials'][:len(h['materials'])]==h['materials']
    e=deepcopy(g['extensions']);e['VRMC_vrm']['meta']['version']=h['extensions']['VRMC_vrm']['meta']['version']
    assert e==h['extensions'] and imageb(g,r)==imageb(d,t)
    for file,key in info['files'].items():assert key==sha(f.parent/file)==sha(base(k).parent/file)
    assert [a['name'] for a in g['animations']]==['CoreDeploy','cycle']
    assert g['nodes'][names(g)['TS350_Seat']]['rotation']==d['nodes'][0]['rotation']
    # All the non-door parents and transforms are identical below the seat.
    p,q=parent_of(g),parent_of(d);m=names(g)
    assert p[m['TS350_Seat']]==m[k+'_Core_1'] and p[m[k+'_Core_1']]==m['chest']
    for j,x in enumerate(h['nodes']):
        i=g['nodes'][j];a=deepcopy(i)
        if x['name']==k+'_Core_1':assert a.pop('children')==[m['TS350_Seat']]
        assert x==a
    for j,x in enumerate(d['nodes'][1:],1):
        if x['name'].startswith(k+'_'):continue
        i=m[x['name']];node=g['nodes'][i]
        assert all(node.get(a)==x.get(a) for a in ('translation','rotation','scale'))
        assert p[i]==(m['TS350_Seat'] if q[j]==0 else m[d['nodes'][q[j]]['name']])
    wa=world(g);offset=wa[m['TS350_Seat'],:3,3]-wa[m['chest'],:3,3]
    errs=[];angles=[];nrot=0
    for name,z,zr in [('cycle',h,s),('CoreDeploy',d,t)]:
        new=tracks(g,r,name);old=tracks(z,zr,name);assert new.keys()==old.keys()
        for key,(clock,val,mode)in old.items():
            tt,vv,method=new[key]
            assert mode==method and np.array_equal(tt,clock)
            if name=='CoreDeploy' and '_Door_' in key[0]:
                assert p[m[key[0]]]==m['chest']
                if key[1]=='translation':
                    x=(vv.astype('d')-offset)@C.T-val
                    errs.append(float(np.linalg.norm(x,axis=1).max()*1000))
                else:
                    x=C@mat(vv)@C.T-mat(val)
                    angles.append(float(np.rad2deg(np.linalg.norm(x,axis=(1,2)).max()/np.sqrt(2))))
            else:assert np.array_equal(val,vv),key
            if method=='STEP' and key[1]=='rotation':nrot+=1
    assert max(errs)<.001 and max(angles)<.001 and nrot>0
    val=gpu_positions(k,g,r,d,t)
    assert val['triangles']==info['tri']

    assert val["zero_triangles"] == 0
    result=dict(info,mesh=val,max_door_mm=max(errs),max_door_deg=max(angles),step_rotations=nrot,
                preserves_humanoid_expressions_cycle=True,clearance_report_sha=None)
    save(f.parent/"audit.json", (json.dumps(result, indent=2)+"\n").encode())


if __name__ == "__main__":
    for k in PINS:
        check_motion(k)

from pathlib import Path
import numpy as np, sys, struct, math, json, hashlib, time, csv
from collections import Counter
proj=Path.cwd()
base=proj/'100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy'
home=base/'Armed-CoreLite-r01'
refs=proj/'Assets/100BeautiesLab-CharacterVRM/UnauthedLogica'
sys.path[:0]=[str(proj/'.cache/wip17/detail27/round2/deps'),str(base/'Armed-27/Tools')]
from packet import File,digest
paths=sorted(refs.rglob('*-Armored-WIP.vrm'))

import moderngl as gl
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import ctypes
if sys.platform=="win32":assert ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
out=home/'DeepTrial'
gpu=gl.create_standalone_context(require=430)
assert 'RTX' in gpu.info['GL_RENDERER']
print(gpu.info['GL_RENDERER'])
program=gpu.program(vertex_shader="""#version 430
in vec3 xyz;uniform mat3 R;
void main(){gl_Position=vec4(R*xyz,1);}
""",fragment_shader="""#version 430
layout(location=0) out uint key;
uniform int offset;
void main(){key=uint(gl_PrimitiveID+1+offset);}
""")
reduce=gpu.compute_shader("""#version 430
layout(local_size_x=16,local_size_y=16) in;
layout(binding=0) uniform usampler2D idtex;
layout(std430, binding=1) buffer Hits {uint hit[];};
void main(){uint id=texelFetch(idtex,ivec2(gl_GlobalInvocationID.xy),0).x;if(id>0)atomicOr(hit[id],1u);}
""")
def views(n,p=0):
    for i in range(n):
        z=(i+.5)*2/n-1; a=(i*2.39996323+p);r=math.sqrt(1-z*z)
        v=np.array([r*math.cos(a),r*math.sin(a),z])
        yield v
def render(vbo,T,cut,angles,s):
    ib=gpu.buffer(T.astype('u4').tobytes())
    mask=gpu.buffer(reserve=(len(T)+1)*4);mask.clear();mask.bind_to_storage_buffer(1)
    vao=gpu.vertex_array(program,[(vbo,'3f','xyz')],ib)
    tx=gpu.texture((s,s),1,dtype='u4');tx.filter=(gl.NEAREST,gl.NEAREST)
    depth=gpu.depth_renderbuffer((s,s));fb=gpu.framebuffer([tx],depth);fb.use()
    gpu.enable(gl.DEPTH_TEST)
    for j,v in enumerate(angles):
        x=np.cross(v,[0,1,0] if abs(v[1])<.9 else [0,0,1]);x/=np.linalg.norm(x)
        # Right-handed view, front-facing geometry at negative clip depth.
        R=np.stack((x,np.cross(v,x),-v));program['R'].write(R.T.astype('f4').tobytes())
        fb.clear()
        for start,end,one in [(0,cut,True),(cut,len(T),False)]:
            if start==end:continue
            if one:gpu.enable(gl.CULL_FACE)
            else:gpu.disable(gl.CULL_FACE)
            program['offset'].value=int(start)
            vao.render(mode=gl.TRIANGLES,first=3*start,vertices=3*(end-start))
        gpu.memory_barrier();tx.use(0);reduce.run(s//16,s//16,1)
        if j%16==15:gpu.finish()
    gpu.memory_barrier();seen=np.frombuffer(mask.read(),'<u4')[1:]>0
    for thing in [fb,tx,depth,mask,vao,ib]:thing.release()
    assert seen.any()
    return seen
def geometry(m):
    d=m.doc;parts=[];pos=[];indices=[];n=0;total=0
    for me in d['meshes']:
        for q in me['primitives']:
            total+=d['accessors'][q['indices']]['count']//3
            if not me['name'].startswith('Core '):continue
            a=q['attributes'];j=m.get(a['JOINTS_0'])[:,0]
            assert all([m.nodes[m.joints[int(j[0])]]['name']=='Core',j.min()==j.max(),np.all(m.get(a['WEIGHTS_0'])==[1,0,0,0]),not q.get('targets')])
            mat=d['materials'][q['material']];idx=m.get(q['indices']).reshape(-1,3)
            xyz=m.get(a['POSITION']);pos.append(xyz);indices.append(idx.astype('i4')+n)
            parts.append((me['name'],q,idx,2 if mat.get('alphaMode','OPAQUE')!='OPAQUE' else int(mat.get('doubleSided',False))))
            n+=len(xyz)
    assert parts
    return parts,np.vstack(pos),np.vstack(indices),total
def survey(f):
    m=File(f);parts,P,T,total=geometry(m)
    # Weld equal coordinates for connectivity only. No geometric approximation in the output.
    inv=np.unique(np.ascontiguousarray(P).view('V12').ravel(),return_inverse=True)[1].reshape(-1)
    ix=inv[T];h=int(inv.max()+1)
    adj=coo_matrix((np.ones(len(T)*2,dtype='u1'),(ix[:,[0,1]].ravel(),ix[:,[1,2]].ravel())),shape=(h,h))
    n,labels=connected_components(adj,directed=False)
    ids=labels[ix[:,0]];assert np.array_equal(ids,labels[ix[:,2]])
    flags=np.concatenate([np.full(len(x),k,'u1') for _,q,x,k in parts])
    perm=np.r_[np.flatnonzero(flags==0),np.flatnonzero(flags==1)]
    cut=(flags==0).sum()
    center=(P.max(0)+P.min(0))*.5
    p=P-center;p/=(np.linalg.norm(p,axis=1).max()*1.016)
    vbo=gpu.buffer(p.astype('f4').tobytes())
    a=render(vbo,T[perm],cut,list(np.eye(3))+list(-np.eye(3))+list(views(90)),512)
    b=render(vbo,T[perm],cut,views(52,1.157),896)
    c=render(vbo,T[perm],cut,views(37,2.14),1152)
    protect=np.zeros(n,bool);protect[ids[flags==2]]=True
    protect[ids[perm[a|b]]]=True
    raw=int(np.sum(~protect[ids]))
    missed=np.unique(ids[perm[c]][~protect[ids[perm[c]]]])
    protect[missed]=True
    # Independent audit at a second azimuth and pixel grid. Restore any part missed by the first passes.
    check=render(vbo,T[perm],cut,views(67,4.718),1008)
    rescued=np.unique(ids[perm[check]][~protect[ids[perm[check]]]])
    protect[rescued]=True
    # Keep a separate set out of the optimisation. A hit here vetoes the trial as-is.
    validation=render(vbo,T[perm],cut,views(61,2.713),1328)
    extra=render(vbo,T[perm],cut,views(73,2.47),768)
    vbo.release()
    keep=protect[ids];start=0
    # Preserve every material slot, node and accessor, even for fully hidden materials.
    for name,q,t,_ in parts:
        chunk=ids[start:start+len(t)]
        if not protect[chunk].any():
            keys,cnt=np.unique(chunk,return_counts=True)
            protect[keys[cnt.argmin()]]=True
        start+=len(t)
    keep=protect[ids]
    assert keep[perm[a|b|c|check]].all()
    unit=f.name.split('-Armored')[0]
    row=dict(unit=unit,total=total,core=len(T),shell=total-len(T),components=n,visibleA=int(a.sum()),unseenTriangles=int((~(a|b|c|check)).sum()),trial=raw,restored=len(missed),restoredAgain=len(rescued),validationHits=int(np.sum(validation & (~keep[perm]))),removed=int((~keep).sum()),remain=int(keep.sum()),after=int(total-(~keep).sum()),sourceBytes=f.stat().st_size,sourceSha=digest(f))
    # Narrower trial. 61 directions are now a regression set, so keep 73 fresh directions aside.
    protect[ids[perm[validation]]]=True
    protect[labels[inv[np.linalg.norm(p,axis=1)>.65/1.016]]]=True
    keep=protect[ids]
    row.update(deepRemoved=int((~keep).sum()),deepHits=int(np.sum(extra & ~keep[perm])))
    return row,m,parts,keep
def pack(f,m,parts,keep,row):
    doc=m.doc;original=File(f)
    # Prune full islands and compact their vertex streams. Other buffer views are copied byte for byte.
    changes={};start=0
    def replace(i,array):
        a=doc['accessors'][i];vi=a['bufferView']
        assert vi not in changes and not a.get('byteOffset',0) and 'byteStride' not in doc['bufferViews'][vi]
        changes[vi]=array.tobytes();a['count']=len(array)
        if 'min' in a:a['min']=array.min(axis=0).tolist()
        if 'max' in a:a['max']=array.max(axis=0).tolist()
    for name,q,idx,_ in parts:
        k=keep[start:start+len(idx)];start+=len(idx)
        if k.all():continue
        assert k.any()
        selected=idx[k];used,rev=np.unique(selected,return_inverse=True)
        replace(q['indices'],rev.astype(idx.dtype).reshape(-1,1))
        for i in q['attributes'].values():replace(i,original.get(i)[used])
    assert start==len(keep)
    new=bytearray()
    for i,v in enumerate(doc['bufferViews']):
        o=v.get('byteOffset',0)
        data=changes.get(i,m.bin[o:o+v['byteLength']])
        new.extend(bytes(-len(new)%4))
        v['byteOffset']=len(new);v['byteLength']=len(data);new.extend(data)
    m.bin=new
    dest=out/row['unit'];dest.mkdir(exist_ok=True,parents=True)
    target=dest/f.name
    assert target.resolve()!=f.resolve()
    m.write(target)
    check=File(target)
    for key in ('nodes','meshes','skins','animations','materials','extensions'):
        assert check.doc[key]==original.doc[key],key
    for i,v in enumerate(check.doc['bufferViews']):
        if i in changes:continue
        w=original.doc['bufferViews'][i]
        a,b=v.get('byteOffset',0),w.get('byteOffset',0)
        assert check.bin[a:a+v['byteLength']]==original.bin[b:b+w['byteLength']]
    start=0
    for name,q,idx,_ in parts:
        kk=keep[start:start+len(idx)];start+=len(idx)
        newidx=check.get(q['indices']).reshape(-1,3)
        for i in q['attributes'].values():
            assert np.array_equal(check.get(i)[newidx],original.get(i)[idx[kk]])
    files={}
    for key in ('tray','cycle','lights'):
        src=f.with_name(f.name.removesuffix('WIP.vrm')+key+'.json')
        if not src.is_file():continue
        (dest/src.name).write_bytes(src.read_bytes())
        assert digest(src)==digest(dest/src.name)
        files[src.name]=digest(src)
    assert digest(f)==row['sourceSha']
    row.update(afterBytes=target.stat().st_size,candidateSha=digest(target))
    (dest/'evidence.json').write_text(json.dumps(dict(**row,files=files),indent=2)+'\n','utf8')
def supplementary():
    rows=[]
    for p in paths:
        m=File(p);d=m.doc
        tag=next((k for k,j in enumerate(m.joints) if m.nodes[j].get('name','').endswith('_Core_1')),None)
        if tag is None:continue
        total=0;cnt=0
        for me in d['meshes']:
            for q in me['primitives']:
                a=q['attributes'];idx=m.get(q['indices']).reshape(-1,3)
                total+=len(idx)
                j,w=m.get(a['JOINTS_0']),m.get(a['WEIGHTS_0'])
                used=np.any((j==tag)&(w>0),axis=1)[idx]
                cnt+=int(used.all(axis=1).sum())
        rows.append(dict(unit=p.stem.split('-')[0],total=total,allThreeVerticesOnCore=cnt,sha=digest(p)))
    return rows
if __name__=='__main__':
    results=[]
    for f in paths:
        if len(sys.argv)>1 and f.name.split('-Armored')[0] not in sys.argv[1:]:continue
        if not any(me['name'].startswith('Core ') for me in File(f).doc['meshes']):continue
        row,m,parts,keep=survey(f)
        row.update(afterBytes=None,candidateSha=None)
        if row['deepRemoved']>0 and not row['deepHits']:pack(f,m,parts,keep,row)
        print(row['unit'],row['components'],row['core'],row['deepRemoved'],row['deepHits'],flush=True)
        results.append(row)
    if not results:raise SystemExit(1)
    if len(sys.argv)==1:
        doc=dict(gpu=gpu.info['GL_RENDERER'],design=[[96,512],[52,896]],checks=[[37,1152],[67,1008]],validation=[61,1328],deepValidation=[73,768],trials=results,separate=supplementary())
        (home/'survey.json').write_text(json.dumps(doc,indent=2)+'\n','utf8')
        with (home/'survey.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in results for k in row)))
            w.writeheader();w.writerows(results)

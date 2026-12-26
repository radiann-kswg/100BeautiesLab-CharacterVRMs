"""Blender -b -P readback.py -- <normalBodyWip> <scratch> 181 00 ...
Only reads final VRMs, grounded fold-v3 and saved armored blends.
Generates scratch geometry in millimetres for clearance.py and mounts.py."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[1]
U=W.parent
sys.path.insert(0,str(U/'WIP13'))
from capture import Capture,decode
args=sys.argv[sys.argv.index('--')+1:]
db,cache=map(lambda p:Path(p).resolve(),args[:2])
cache.mkdir(exist_ok=True,parents=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sample(cap,frames):
    handles=sorted(set(cap.bind.values()))
    labels=[cap.nodes[i]['name'] for i in handles]
    C=np.array(cap.conversion)
    def pose(t):
        D=cap.mats(t-1);P=C@np.asarray([D[k] for k in handles])@C.T
        P[:,:3,3]*=1000
        return P
    return labels,np.asarray([handles.index(j) for j in cap.bind.values()]),np.array([pose(t) for t in frames])
def checkblend(src,cap):
    bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False,load_ui=False)
    sc=bpy.context.scene
    ar,=[o for o in sc.objects if o.type=='ARMATURE']
    mesh={o.name:o for o in sc.objects if o.type=='MESH' and not o.hide_render and not o.hide_viewport and o.data.polygons}
    assert set(mesh)==set(cap.V),(src,len(mesh),len(cap.V),list(set(mesh)^set(cap.V))[:5])
    assert all(not o.data.shape_keys and len(o.vertex_groups)==1 and o.vertex_groups[0].name==cap.nodes[cap.bind[k]]['name'] for k,o in mesh.items())
    assert (sc.frame_start,sc.frame_end,sc.render.fps)==(1,205,24)
    C=np.array(cap.conversion);err=0
    for t in (1,8,20,42,59,77,88,118,159,190,205):
        sc.frame_set(t);D=cap.mats(t-1)
        for j in set(cap.bind.values()):
            bone=ar.pose.bones[cap.nodes[j]['name']]
            actual=np.array(bone.matrix@bone.bone.matrix_local.inverted())
            err=max(err,float(np.max(abs(actual-C@D[j]@C.T))))
    return dict(blend_sha256=sha(src),blend_samples=11,blend_error=err)
def verify(n):
    tag='7274IS'+n
    src=(W/'series16' if n=='181' else db)/tag
    core=Capture(src)
    root=W/'series16/Armored'/(tag+'-Armored')
    meta=json.loads((root/'core.json').read_text(encoding='utf8'))
    kit=U/'WIP09-Blender-Shared/ArmedKit'/tag/(root.name+'-kit.blend')
    assert meta['core_vrm_sha256']==core.source and meta['kit_sha256']==sha(kit)
    take=Capture(root)
    assert len(meta['core'])==len(core.bind)
    assert set(meta['core'])=={k for k in take.bind if k.startswith('Core_')}
    assert set(meta['gear'])<=set(take.bind)
    assert all(take.nodes[take.bind[k]]['name']=='CoreTray' for k in meta['core'])
    assert not any(k.startswith('LTI_') for k in take.bind) and any(k.startswith('Core_LTI_') for k in take.bind)
    assert all(len(take.F[k])==len(core.F[v]) for k,v in meta['core'].items())
    info=dict(unit=n,sha256=take.source,core_sha256=core.source,gear=len(meta['gear']),meshes=len(take.V),
        core_parts=len(core.V),triangles=sum(len(v) for v in take.F.values()),internal_logos=sum(k.startswith('Core_LTI_') for k in take.bind),
        number=[k for k in take.bind if 'Type Penchant' in k or 'ModelRU' in k])
    info.update(checkblend(root/(root.name+'-jointed.blend'),take))
    if n=='181':info['normal']=checkblend(src/(tag+'-jointed.blend'),core)
    labels,bind,M=sample(take,np.arange(1,205.01,.25))
    r=M[:,:,:3,:3]
    info['orthogonality']=float(abs(r.transpose(0,1,3,2)@r-np.eye(3)).max())
    info['min_det']=float(np.linalg.det(r).min())
    info['return_mm']=float(np.linalg.norm(M[-1,:,:3,3]-M[0,:,:3,3],axis=1).max())
    info['return_rotation']=float(np.max(abs(r[-1]-r[0])))
    info['stroke_mm']=float(np.linalg.norm(M[348,labels.index('CoreTray'),:3,3]-M[0,labels.index('CoreTray'),:3,3]))
    info['doors_mm']=[float(np.linalg.norm(M[348,labels.index(k),:3,3]-M[0,labels.index(k),:3,3])) for k in ('Bay_L','Bay_R')]
    doc,_=decode(root/(root.name+'-WIP.vrm'))
    assert doc['extensions']['VRMC_vrm']['meta']['version']=='WIP16'
    assert doc['animations'][0]['name']=='CoreBay' and all(c['target']['path'] in ('translation','rotation') for c in doc['animations'][0]['channels'])
    assert not any('targets' in p for mesh in doc['meshes'] for p in mesh['primitives'])
    aux={}
    l,b,m=sample(core,[1]);m=m[0];original=dict(zip(core.bind,m[b]))
    for i,k in enumerate(take.bind):
        aux['v'+str(i)]=take.rest[k]*1000
        aux['f'+str(i)]=np.array(take.F[k],dtype='i')
        if k in meta['core']:
            key=meta['core'][k];T=original[key]
            aux['ref'+str(i)]=core.rest[key]*1000@T[:3,:3].T+T[:3,3]+np.array(meta['center_mm'])-[0,0,174.7]
    np.savez(cache/(n+'.npz'),names=list(take.bind),labels=labels,bind=bind,motion=M,**aux)
    (cache/(n+'.json')).write_text(json.dumps(info,indent=2),encoding='utf8')
    print('READBACK',n,info['meshes'],info['blend_error'],info['stroke_mm'],info['number'][:2],flush=True)
for unit in args[2:]:verify(unit)

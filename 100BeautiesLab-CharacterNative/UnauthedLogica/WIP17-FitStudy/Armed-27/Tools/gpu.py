"""Batch all rigid GLB bind vertices on CUDA. Check independent of Blender and Unity."""
from packet import *
import torch as th
th.set_num_threads(1)
th.set_grad_enabled(False)
def cuda(x):return th.as_tensor(np.asarray(x),dtype=th.float32,device='cuda')
def basis(q):
    x,y,z,w=q.unbind(-1)
    return th.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1).view(-1,3,3)
def inspect(n,src):
    m=File(src)
    doc=m.doc
    assert doc['extensions']['VRMC_vrm']['specVersion']=='1.0'
    ib=cuda(m.get(m.skin['inverseBindMatrices'])).reshape(-1,4,4).transpose(1,2)
    verts={};tris=0
    for obj in m.nodes:
        if 'mesh' not in obj:continue
        for p in doc['meshes'][obj['mesh']]['primitives']:
            attrs=p['attributes']
            j=m.get(attrs['JOINTS_0'])[:,0]
            assert (m.get(attrs['WEIGHTS_0'])==[1,0,0,0]).all() and not p.get('targets')
            assert j.min()==j.max()
            verts.setdefault(int(j[0]),[]).append(m.get(attrs['POSITION']))
            tris+=doc['accessors'][p['indices']]['count']//3
    parent={c:i for i,node in enumerate(m.nodes) for c in node.get('children',[])}
    data={j:cuda(np.vstack(g)) for j,g in verts.items()}
    stats=dict(id=n,model=src.name,device=th.cuda.get_device_name(),triangles=tris,vertices=sum(len(a) for a in data.values()),sha=digest(src),motion={})
    for a in doc['animations']:
        samplers=a['samplers']
        frames=doc['accessors'][samplers[0]['input']]['count']
        tr={}
        for channel in a['channels']:
            c=channel['target']
            assert c['path'] in ('rotation','translation')
            s=samplers[channel['sampler']]
            assert np.allclose(m.get(s['input']).ravel()*24,np.arange(frames),atol=.0001)
            tr[c['node'],c['path']]=cuda(m.get(s['output']))
        mats={}
        for j in m.joints:
            node=m.nodes[j]
            t=th.eye(4,device='cuda').repeat(frames,1,1)
            t[:,:3,3]=tr.get((j,'translation'),cuda(node.get('translation',[0]*3)))
            q=tr.get((j,'rotation'),cuda(node.get('rotation',[0,0,0,1])).reshape(1,4))
            t[:,:3,:3]=basis(q)
            mats[j]=mats[parent[j]]@t if j in parent else t
        x=th.stack([mats[j] for j in m.joints],1)@ib
        r=x[:,:,:3,:3]
        err=(r.transpose(2,3)@r-th.eye(3,device='cuda')).abs().amax()
        lo=[];hi=[];delta=[]
        for j,v in data.items():
            pose=x[:,j,:3]
            low=[];high=[]
            for slab in v.split(24000):
                pos=th.baddbmm(pose[:,:,3,None],pose[:,:,:3],slab.T.expand(frames,-1,-1))
                low.append(pos.amin(2));high.append(pos.amax(2))
                delta.append(th.linalg.vector_norm(pos[-1]-pos[0],dim=0).amax())
            lo.append(th.stack(low).amin(0));hi.append(th.stack(high).amax(0))
        lo=th.stack(lo).amin(0)*1000;hi=th.stack(hi).amax(0)*1000
        assert bool(th.isfinite(lo).all()&th.isfinite(hi).all())
        rec=dict(frames=frames,orthogonal=float(err),returnMm=float(th.stack(delta).amax()*1000),
                 low=lo.amin(0).tolist(),high=hi.amax(0).tolist(),rest=[lo[0].tolist(),hi[0].tolist()],
                 floor=[float(lo[:,1].amin()),float(lo[:,1].amax())])
        if n=='225' and a['name']=='ArmsCycle':
            indices=[m.joints.index(i) for key,i in m.lut.items() if key.startswith('Pallet')]
            seat=ib[indices,:3,3].neg()
            final=(r[-1,indices]@seat[:,:,None]).squeeze(-1)+x[-1,indices,:3,3]
            rec['nextSeatMm']=float(th.linalg.vector_norm(final-seat.roll(-1,0),dim=1).amax()*1000)
        if n=='LD1':
            data2=json.loads((src.parent/'service.json').read_bytes())
            gaps=[]
            for k,link in enumerate(data2['linkage']):
                a1,a2=link['pair'];side=a1[-1]
                pt=[]
                for bone,p in zip((a1,a2),link['anchors']):
                    j=m.joints.index(m.lut[bone])
                    pt.append(r[:,j]@cuda(p)+x[:,j,:3,3])
                for idx in range(link['stages']):
                    key='Rail'+side+str(k%5)+'_'+str(idx)
                    pose=mats[m.lut[key]]
                    axis=pose[:,:3,2]
                    c=pose[:,:3,3]
                    if idx==0:gaps.append((c-axis*link['length_m']*.5-pt[0]).norm(dim=1))
                    if idx>0:gaps.append(((c-prev).norm(dim=1)-link['length_m']).clamp_min(0))
                    prev=c
                gaps.append((c+axis*link['length_m']*.5-pt[1]).norm(dim=1))
            rec['railGapMm']=float(th.stack(gaps).max()*1000)
        stats['motion'][a['name']]=rec
    return stats
if __name__=='__main__':
    for n in sys.argv[1:]:
        s=inspect(n,packet(n))
        (cache/(n+'-cuda.json')).write_text(json.dumps(s,indent=2)+'\n')
        print(n,s['triangles'],[(c,round(a['returnMm'],3),round(a['floor'][0],2),round(a.get('railGapMm',0),4)) for c,a in s['motion'].items()],flush=True)

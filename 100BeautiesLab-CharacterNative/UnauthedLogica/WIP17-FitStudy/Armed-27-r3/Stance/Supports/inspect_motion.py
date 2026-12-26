"""Check only proposed parts against other rigid bodies, at evaluated keyframes.
Run in Python from repo root, then in Blender with -- and the same IDs."""
from pathlib import Path
import sys,json,hashlib
from collections import defaultdict
import numpy as np
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
cache=here.parents[5]/'.cache/stance-support'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare(n):
    from studio import setup,poses,Study
    design,studies=setup(n)
    if n=='82':
        hybrid=Study(n)
        design['build'](hybrid,'mix')
        studies.append(hybrid)
    data={}
    first=studies[0]
    desc={'source':first.info['sha256'],'design':digest(here/n/'design.py'),
          'bones':first.bones,'animations':[],'variants':{}}
    for i,clip in enumerate(first.m.doc['animations']):
        a=poses(first.m,clip)
        a[:,:,:3,3]*=1000
        desc['animations'].append([clip['name'],len(a)])
        data['clip'+str(i)]=a
    for key,s in zip(('A','B','mix'),studies[1:]):
        groups=defaultdict(list)
        for name,b,c,v,nr,t in s.groups():
            groups[(name if name.startswith('new') else 'VRM',b)].append(v[t])
        rows=desc['variants'][key]=[]
        for (name,b),blocks in groups.items():
            ref=key+str(len(rows))
            a=np.vstack(blocks)
            data[ref]=a.astype('f4')
            rows.append((ref,name,s.bones.index(b)))
    target=cache/n;target.mkdir(exist_ok=True,parents=True)
    data['header']=json.dumps(desc)
    np.savez(target/'rig.npz',**data)

def check(n):
    from mathutils.bvhtree import BVHTree
    src=np.load(cache/n/'rig.npz')
    desc=json.loads(str(src['header']));assert digest(here/n/'design.py')==desc['design']
    active=np.concatenate([src['clip'+str(i)] for i in range(len(desc['animations']))])
    inv=np.linalg.inv(active)
    names=desc.pop('bones')
    bounds=np.cumsum([k for name,k in desc['animations']])
    def label(i):
        clip=int(np.searchsorted(bounds,i,side='right'))
        return desc['animations'][clip][0]+' F'+str(int(i-(0 if clip==0 else bounds[clip-1]))+1)
    def tree(t):
        return BVHTree.FromPolygons(t.reshape(-1,3).tolist(),np.arange(t.size//3).reshape(-1,3).tolist(),all_triangles=True)
    for opt in desc['variants']:
        groups=desc['variants'][opt]
        base={}
        for ref,k,j in groups:
            tri=src[ref]
            base[ref]=(tri,tri.min((0,1)),tri.max((0,1)),tree(tri))
        fixed={'VRM'};links=[];hits=[];seen=set()
        def relative(a,b):
            pair=(a,b)
            if pair not in matrices:
                r=inv[:,a]@active[:,b]
                # Resolve relative transforms at sub-micron precision.
                val,ix,back=np.unique((r[:,:3]*[1e7,1e7,1e7,1e4]).round().reshape(len(r),-1),axis=0,return_index=True,return_inverse=True)
                matrices[pair]=(r[ix,:3],ix,back.ravel())
            return matrices[pair]
        matrices={}
        for ref,name,j in groups:
            if name=='VRM':continue
            tri,lo,hi,_=base[ref]
            corners=np.where(np.indices((2,2,2)).reshape(3,8).T,hi,lo)
            for other,k,i in groups:
                if k!='VRM' and k>=name:continue
                _,l,h,bvh=base[other]
                r,ix,back=relative(i,j)
                ctr=(lo+hi)*.5;size=(hi-lo)*.5
                centers=r[:,:,:3]@ctr+r[:,:,3];half=np.abs(r[:,:,:3])@size
                take=np.flatnonzero(((centers-half<=h+.0002)&(centers+half>=l-.0002)).all(1))
                if not len(take):continue
                if len(ix)==1:
                    if bvh.overlap(base[ref][3]):links.append((name,k))
                    continue
                frames=[]
                for it in take:
                    p=tri@r[it,:,:3].T+r[it,:,3]
                    if bvh.overlap(tree(p)):frames.extend(np.flatnonzero(back==it).tolist())
                if frames:
                    hits.append(dict(part=name,owner=names[j],other=names[i] if k=='VRM' else k,
                                     count=len(frames),first=label(min(frames)),last=label(max(frames))))
        for _ in groups:
            prev=len(fixed)
            for a,b in links:
                if a in fixed or b in fixed:fixed.update([a,b])
            if len(fixed)==prev:break
        unlinked=[name for ref,name,j in groups if name not in fixed]
        desc['variants'][opt]=dict(added=sum(name!='VRM' for ref,name,j in groups),movingSurfaceHits=hits,
          noStaticSurfacePath=unlinked)
        print(n,opt,'moving hits',len(hits),'unresolved contacts',len(unlinked),flush=True)
    desc['scope']='Added parts only. Relative motion at saved keys, surface overlap. Static attachments by connected overlaps. Containment, coplanar contacts and inter-key motion are not resolved.'
    (here/n/'motion.json').write_text(json.dumps(desc,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':
    if '--' in sys.argv:
        for n in sys.argv[sys.argv.index('--')+1:]:check(n)
    else:
        for n in sys.argv[1:]:prepare(n)

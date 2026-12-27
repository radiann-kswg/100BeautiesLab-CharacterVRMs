"""Read the VRM back in Blender, with subframe translation + shortest-arc quaternion interpolation."""
from pathlib import Path
from mathutils.bvhtree import BVHTree
import sys, json
import numpy as np
sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'Armed-27/Tools'))
from packet import File, digest

args = sys.argv[sys.argv.index('--')+1:]
src, dst = map(Path,args[:2])
step = int(args[2])
q = File(src)
up = {c:i for i,n in enumerate(q.nodes) for c in n.get('children',[])}
ib = {q.nodes[i]['name']:a.reshape(4,4).T.astype(float) for i,a in zip(q.joints,q.get(q.skin['inverseBindMatrices']))}
parts = {}
for n in q.nodes:
    if 'mesh' not in n: continue
    for p in q.doc['meshes'][n['mesh']]['primitives']:
        a = p['attributes']
        j, = np.unique(q.get(a['JOINTS_0'])[:,0])
        assert (q.get(a['WEIGHTS_0'])[:,0]==1).all()
        key = q.nodes[q.joints[j]]['name']
        v = q.get(a['POSITION']).astype(float)*1000
        f = q.get(p['indices']).reshape(-1,3)
        parts.setdefault(key,[]).append((v,f,n['name']))


def tree(v,f):
    return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)


geom = {}
for k, group in parts.items():
    offs = np.cumsum([0]+[len(v) for v,_,_ in group])
    vv, idx = np.unique(np.vstack([v for v,_,_ in group]),axis=0,return_inverse=True)
    ff = idx.ravel()[np.vstack([f+i for i,(_,f,_) in zip(offs,group)])]
    labels = [name for v,f,name in group for _ in f]
    if '--cap' in args and k=='ShinL':
        use = ((vv[:,1]>500)&(vv[:,2]<-56))[ff].any(1)
        labels = [labels[j] for j in np.flatnonzero(use)]
        vv, restore = np.unique(vv[ff[use]].reshape(-1,3), axis=0, return_inverse=True)
        ff = restore.reshape(-1,3)
    geom[k] = vv,ff,vv.min(0),vv.max(0),labels,tree(vv,ff)


def matrix(clip, frames):
    tr = {}
    for c in clip['channels']:
        t = c['target']
        s = clip['samplers'][c['sampler']]
        assert s.get('interpolation','LINEAR')=='LINEAR' and t['path'] in ('translation','rotation')
        times = q.get(s['input']).ravel().astype(float)*24+1
        data = q.get(s['output']).astype(float)
        i = np.clip(np.searchsorted(times,frames)-1,0,len(times)-2)
        u = np.clip((frames-times[i])/(times[i+1]-times[i]),0,1)[:,None]
        a,b = data[i],data[i+1]
        if t['path']=='translation':
            x = (1-u)*a+u*b
        else:
            dot = (a*b).sum(1,keepdims=True)
            b = np.where(dot<0,-b,b)
            th = np.arccos(np.clip(abs(dot),0,1))/np.pi
            x = (1-u)*np.sinc((1-u)*th)*a+u*np.sinc(u*th)*b
        tr[t['node'],t['path']] = x
    memo = {}
    def world(i):
        if i in memo: return memo[i]
        n = q.nodes[i]
        assert np.allclose(n.get('scale',1),1)
        r = tr.get((i,'rotation'),np.array([n.get('rotation',[0,0,0,1])]))
        x,y,z,w = (r/np.linalg.norm(r,axis=1,keepdims=True)).T
        a = np.tile(np.eye(4),(len(frames),1,1))
        a[:,:3,:3] = np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),
                               1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],1).reshape(-1,3,3)
        a[:,:3,3] = tr.get((i,'translation'),n.get('translation',[0,0,0]))
        memo[i] = world(up[i])@a if i in up else a
        return memo[i]
    mats = {k:world(q.lut[k])@ib[k] for k in parts}
    for m in mats.values(): m[:,:3,3] *= 1000
    return mats


def chain(mats,frames,twin):
    def end(m): return m[:,:3,3]+104*m[:,:3,2]
    errors, tips = {}, []
    def gap(name,p,q):
        d = np.linalg.norm(p-q,axis=1)
        errors[name] = [round(float(d.max()),6),float(frames[d.argmax()])]
    for side,sign in [('L',1),('R',-1)]:
        bars = [mats['Bridge'+side+str(j)] for j in range(6)]
        gap(side+' anchor',bars[0][:,:3,3],(mats['Belt'+side]@[10*sign,553,49*sign,1])[:,:3])
        for j,b in enumerate(bars[1:],1):
            gap(side+str(j),end(bars[j-1]),b[:,:3,3])
            c = mats['Clevis'+side+str(j)]
            gap(side+str(j)+' shaft',end(b),end(c))
            gap(side+str(j)+' base',b[:,:3,3],c[:,:3,3])
        tips.append(end(bars[-1]))
    mask = frames<=120 if twin else frames<=145
    if mask.any(): gap('tips', tips[0][mask],tips[1][mask])
    return errors


report = dict(sha256=digest(src),subdivision=step,clips={})
for clip in q.doc['animations']:
    if not clip['name'].startswith('To'): continue
    if '--tune' in args:
        ranges = [(47,56)] if clip['name']=='ToGatling' else [(125,136)]
    elif '--shin' in args:
        if clip['name']=='ToGatling': continue
        ranges = [(91,96)]
    elif '--focus' in args:
        ranges = [(48,54),(60,65),(84,89)]
    else: ranges = [(1,145)]
    frames = np.concatenate([np.arange(a*step,b*step+1)/step for a,b in ranges])
    S = matrix(clip,frames)
    record = dict(poses=len(frames),gapsMmAndFrame=chain(S,frames,clip['name']=='ToTwin'),pairs=0,hits={})
    report['clips'][clip['name']] = record
    bars = [k for k in parts if k.startswith(('Bridge','Clevis'))]
    body = [k for k in parts if k not in bars] if '--body' in args else ['BeltL','BeltR']
    if '--cap' in args:
        # Test the altered rim against other parts in relative motion.
        bars = ['ShinL']
        body = [k for k in body if k!='ShinL']
    if '--internal' in args: body = list(bars)
    if '--all' in args: body = [k for k in parts if k not in bars]+list(bars)
    if '--tune' in args: body += list(bars)
    if '--chain' in args: body=[]
    for o in body:
        inv = np.linalg.inv(S[o])
        _,_,L,H,other,bvh = geom[o]
        for k in bars:
            if o in bars and o.startswith(('Bridge','Clevis')):
                # Adjacent members share a pivot, both halves share the tip up to release.
                j = lambda name: int(name[-1]) if name[-2]=='L' else 11-int(name[-1])
                if j(k)-j(o)<2: continue
            record['pairs']+=1
            v,f,lo,hi,names,_ = geom[k]
            m = inv@S[k]
            r,t = m[:,:3,:3],m[:,:3,3]
            c,h = r@((hi+lo)*.5)+t, abs(r)@((hi-lo)*.5)
            keep = np.flatnonzero(((c+h>=L)&(c-h<=H)).all(1))
            if not len(keep): continue
            keep = keep[np.r_[True,np.any(np.diff(m[keep],axis=0)!=0,axis=(1,2))]]
            hits = {}
            for i in keep:
                p = v@r[i].T+t[i]
                if (p.max(0)<L).any() or (p.min(0)>H).any(): continue
                cross = bvh.overlap(tree(p,f))
                if cross:
                    for pair in {other[a]+' | '+names[b] for a,b in cross}:
                        hits.setdefault(pair,[]).append(frames[i])
            if hits:
                record['hits'][o+' | '+k] = {label:[[float(x[0]),float(x[-1])] for x in np.split(t,np.where(np.diff(t)>1.01/step)[0]+1)] for label,t in hits.items()}
                print(clip['name'],o,k, min(min(t) for t in hits.values()),max(max(t) for t in hits.values()),flush=True)
    print(clip['name'], 'max gap mm',max(record['gapsMmAndFrame'].values()),flush=True)
    dst.write_text(json.dumps(report,indent=1)+'\n',encoding='utf8')

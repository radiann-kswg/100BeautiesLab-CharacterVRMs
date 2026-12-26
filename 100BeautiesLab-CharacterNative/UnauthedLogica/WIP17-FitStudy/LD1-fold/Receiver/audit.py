"""Reconstruct two VRMs from LD1Test.Record(). World matrices are Unity metres.
Run blender -b -t 1 -P audit.py -- <host id> [output-dir] from repository root.
Use the models imported by the isolated test, not a substitute pair of clips.
"""
import hashlib, json, sys
from pathlib import Path
from collections import defaultdict
from mathutils.bvhtree import BVHTree
import numpy as np

sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'Armed-27/Tools'))
from packet import File
scratch=Path('.cache/wip17')
capture=scratch/'Unity/DockResults'
packets=scratch/'Unity/Assets/DockTrial'
def posed(unit,side,keys,w,rebind=False):
    source=packets/('755IU-'+unit+'-Armored-WIP.vrm')
    file=File(source)
    ib=file.get(file.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    s=np.diag([-1,1,1,1])
    data=defaultdict(list)
    lookup={file.nodes[k]['name']:j for j,k in enumerate(file.joints)}
    changed=0
    for ob in file.nodes:
        if 'mesh' not in ob:continue
        for pr in file.doc['meshes'][ob['mesh']]['primitives']:
            a=pr['attributes']
            j=file.get(a['JOINTS_0'])[:,0]
            if j.max()!=j.min() or file.get(a['WEIGHTS_0'])[:,0].min()<.99999:
                raise ValueError('Expected one rigid bone per primitive')
            k=file.nodes[file.joints[j[0]]]['name']
            v=file.get(a['POSITION'])*[-1000,1000,1000]
            f=file.get(pr['indices']).reshape(-1,3).astype(int)
            if rebind and (k=='rightHand' or unit=='LR3' and k=='leftHand'):
                local=v@((s@ib[j[0]]@s)[:3,:3].T)+(s@ib[j[0]]@s)[:3,3]*1000
                keep=(local[:,1]>85)&(local[:,2]<-70)
                moved=keep[f]
                if not (moved.all(1)==moved.any(1)).all():
                    raise ValueError('Partial triangle on forearm guard')
                changed+=int(keep.sum())
                for part,tri in ((k,f[~moved[:,0]]),(k.replace('Hand','LowerArm'),f[moved[:,0]])):
                    if len(tri)==0:continue
                    ix,sub=np.unique(tri,return_inverse=True)
                    data[part].append((v[ix],sub.reshape(-1,3)))
            else:
                data[k].append((v,f))
    out={}
    for k,pieces in data.items():
        mat=w[:,keys.index(side+'/'+k)]@s@ib[lookup[k]]@s
        mat[:,:3,3]*=1000
        vs=np.vstack([v for v,f in pieces])
        faces=np.vstack([f+start for start,(_,f) in zip(np.cumsum([0]+[len(v) for v,f in pieces]),pieces)])
        v,idx=np.unique(vs.round(4),axis=0,return_inverse=True)
        f=idx.ravel()[faces]
        out[k]=group(mat,v,f)
    return out,hashlib.sha256(source.read_bytes()).hexdigest(),changed

def limits(mat,lo,hi):
    # Transform the local box using the centre and absolute half-extents.
    centre=mat[:,:3,:3]@((lo+hi)*.5)+mat[:,:3,3]
    radius=np.abs(mat[:,:3,:3])@((hi-lo)*.5)
    return centre-radius,centre+radius

def group(mat,v,f):
    lo,hi=v.min(0),v.max(0)
    return mat,v,f,lo,hi,limits(mat,lo,hi)

def pairs(host,guest,raw):
    hits={}
    for name,(mat,v,f,lo,hi,(a,b)) in host.items():
        inv=np.linalg.inv(mat)
        fixed=None
        for other,(mov,p,tri,low,high,(c,d)) in guest.items():
            idx=np.flatnonzero(((b>=c)&(a<=d)).all(1))
            if len(idx)==0:continue
            rel=inv[idx]@mov[idx]
            left,right=limits(rel,low,high)
            keep=((right>=lo)&(left<=hi)).all(1)
            idx=idx[keep]
            if len(idx)==0:continue
            rel=rel[keep]
            # Ignore sub-micron drift between co-moving parts when caching
            # transforms. Intersections use the unrounded candidate vertices.
            _,start,back=np.unique((rel*[1e6,1e6,1e6,1000]).round().reshape(len(idx),-1),axis=0,return_index=True,return_inverse=True)
            if fixed is None: fixed=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
            counts=[]
            for n in start:
                t=rel[n]
                pp=p@t[:3,:3].T+t[:3,3]
                tris=pp[tri]
                use=np.flatnonzero(((tris.max(1)>=lo)&(tris.min(1)<=hi)).all(1))
                if len(use):
                    ix,sub=np.unique(tri[use],return_inverse=True)
                    tree=BVHTree.FromPolygons(pp[ix].tolist(),sub.reshape(-1,3).tolist(),all_triangles=True)
                    counts.append(len(fixed.overlap(tree)))
                else:counts.append(0)
            overlap=idx[np.array(counts)[back.ravel()]>0]
            if len(overlap)==0:continue
            ranges=np.split(overlap,np.nonzero(np.diff(overlap)>1)[0]+1)
            hits[name+'/'+other]=dict(samples=len(overlap),maxTriangles=max(counts),
                steps=[[int(z[0]),int(z[-1])] for z in ranges],
                guestFrames=[[int(raw['f'][z[0]]),int(raw['f'][z[-1]])] for z in ranges])
    return hits

def fittings(keys,w):
    # The driver creates rigid unit boxes, with their one-time dimensions
    # encoded in the scale columns of the exported Unity world matrix.
    v=np.array([[x,y,z] for x in [-500,500] for y in [-500,500] for z in [-500,500]])
    f=np.array([[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],
                [2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]])
    out={}
    drift=0.
    for j,key in enumerate(keys):
        size=np.linalg.norm(w[:,j,:3,:3],axis=1)
        if np.allclose(size,1.,rtol=1e-4):continue
        drift=max(drift,float(abs(size-size[0]).max()*1000))
        mat=w[:,j].copy()
        mat[:,:3,3]*=1000
        out[key.split('/')[-1]]=group(mat,v,f)
    return out,drift

def compare(unit):
    fold='twin' if unit=='LR3' else 'gatling'
    sources=['755IU-'+unit+'-Armored-dock.json','755IU-LD1-Armored-'+fold+'.json',
             'LD1Docking.cs','LD1Test.cs','GripGate.cs']
    hashes={name:hashlib.sha256((packets/name).read_bytes()).hexdigest() for name in sources}
    keys=(capture/(unit+'.txt')).read_text(encoding='utf-8-sig').splitlines()
    if len(keys)!=len(set(keys)):raise ValueError('Duplicate transform names')
    raw=np.fromfile(capture/(unit+'.bin'),dtype=[('f','<i4'),('h','<i4'),('w','<f4',(len(keys),3,4))])
    log=json.loads((capture/(unit+'.json')).read_bytes())
    if (unit!=log['host'] or len(raw)!=log['steps']+1 or raw['f'][-1]!=145 or raw['f'][0]!=1 or
            raw['h'][0]!=1 or raw['h'][-1]!=145 or not np.isfinite(raw['w']).all() or
            not np.isin(np.diff(raw['f']),[0,1]).all()):
        raise ValueError('Incomplete capture')
    w=np.tile(np.eye(4),(len(raw),len(keys),1,1))
    w[:,:,:3,:]=raw['w']
    idx=keys.index('host/rightHand')
    socket=keys.index('host/GunSocketR')
    standoff=(w[:,idx,1,3]-w[:,socket,1,3]).mean()*1000-92
    rebind=log['guardVertices']>0
    host,ha,changed=posed(unit,'host',keys,w,rebind)
    if changed!=log['guardVertices']:raise ValueError('Forearm guard binding mismatch')
    guest,ga,_=posed('LD1','LD1',keys,w)
    hits=pairs(host,guest,raw)
    result=dict(host=unit,hostSha256=ha,guestSha256=ga,samples=len(raw),
        scope='VRM vs VRM and fittings vs each VRM. No mutual containment, self or in-between tests.',
        contactUnits='mm',playMode=log,
        motionAndDriverSha256=hashes,
        posesSha256=hashlib.sha256((capture/(unit+'.bin')).read_bytes()).hexdigest(),
        namesSha256=hashlib.sha256((capture/(unit+'.txt')).read_bytes()).hexdigest(),
        palmStandOffMm=round(float(standoff),4),forearmVertices=changed,
        loggedForearmVertices=log.get('guardVertices'),pairs=len(hits),hits=hits)
    hardware,delta=fittings(keys,w)
    if not hardware:raise ValueError('Missing fittings in capture')
    result['fittings']=dict(parts=len(hardware),maxSizeDriftMm=delta,
        guest=pairs(guest,hardware,raw),host=pairs(host,hardware,raw))
    result['surfaceClear']=not (hits or result['fittings']['host'] or result['fittings']['guest'])
    for name in sources:
        if hashes[name]!=hashlib.sha256((packets/name).read_bytes()).hexdigest():
            raise ValueError('Capture inputs changed during inspection')
    for identifier,expected in ((unit,ha),('LD1',ga)):
        source=packets/('755IU-'+identifier+'-Armored-WIP.vrm')
        if hashlib.sha256(source.read_bytes()).hexdigest()!=expected:
            raise ValueError('VRM changed during inspection')
    return result
if __name__=='__main__':
    argv=sys.argv[sys.argv.index('--')+1:]
    folder=Path(argv[1]) if len(argv)>1 else scratch/'detail27/receiver'
    folder.mkdir(parents=True,exist_ok=True)
    for unit in argv[0].split(','):
        report=compare(unit)
        (folder/(unit+'-vs-LD1.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
        print(unit,'surfaceClear',report['surfaceClear'],'VRM pairs',list(report['hits'])[:14],
              'fittings vs LD1',list(report['fittings']['guest'])[:14],
              'fittings vs host',list(report['fittings']['host'])[:14],flush=True)

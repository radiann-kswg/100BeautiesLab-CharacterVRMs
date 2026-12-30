"""Read-only r11 audit. Python 3 + NumPy. Millimetres, local z up, zero-based frame numbers."""
import os, sys, json, csv, hashlib
from pathlib import Path
for var in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):
    os.environ[var]='1'
if os.name=='nt':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
import numpy as np

sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(W/'Dock-References-r10'))
from wheel_review import Clip


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def spans(mask):
    intervals=np.flatnonzero(np.diff(np.r_[0,mask,0])).reshape(-1,2)
    return (intervals-[0,1]).tolist()


class Model(Clip):
    def vertices(self,n):
        parts=self.g['meshes'][self.nodes[n]['mesh']]['primitives']
        return np.vstack([self.array(pr['attributes']['POSITION']) for pr in parts])*1000

    def array(self,i):
        a=self.g['accessors'][i]
        v=self.g['bufferViews'][a['bufferView']]
        assert 'byteStride' not in v and a['componentType']==5126
        cols={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
        offset=self.start+v.get('byteOffset',0)+a.get('byteOffset',0)
        return np.frombuffer(self.raw,'<f4',a['count']*cols,offset).reshape(-1,cols).astype(float)

    def channel(self,n,k):
        if (n,k) in self.tracks:
            return self.tracks[n,k]
        return np.tile(self.nodes[n].get(k,[0,0,0] if k=='translation' else [0,0,0,1]),(self.count,1))

    def pos(self,n):
        return self.channel(n,'translation')*1000.

    def rot(self,n):
        return self.channel(n,'rotation')

    def audit(self,normal):
        self.count=205 if normal else 601
        self.tracks={}
        times=np.unique(np.concatenate([self.array(s['input'])[:,0] for s in self.keys.values()]))
        f=np.arange(self.count)/24.
        assert times.size==(237 if normal else 601)
        for key,s in self.keys.items():
            t=self.array(s['input'])[:,0]
            data=self.array(s['output'])
            assert np.all(np.diff(t)>0) and t[0]>=0
            if normal:
                assert s['interpolation']=='STEP'
                seq=data[np.maximum(0,np.searchsorted(t,times,'right')-1)]
                values=seq[np.searchsorted(times,f,'right')-1]
                assert np.array_equal(seq,values[np.ceil(times*24-1.e-6).astype(int)])
            else:
                assert abs(t-f).max()<1.e-6
                values=data
            assert np.allclose(values,values[::-1],atol=1.e-6,rtol=0)
            self.tracks[key]=values
        return dict(tracks=len(self.keys),frames=self.count,timestamps=len(times))


def matrix(q):
    x,y,z,w=q/np.linalg.norm(q)
    return np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],
                     [2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],
                     [2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])


def splice(a,b,k):
    # Hypothesis only: dock frozen at F300, core plays in place, no yaw.
    assert np.allclose(b.rot('Transfer__Core')[300],[0,0,0,1])
    assert set(a.g['nodes'][0]['children'])==set(range(1,len(a.nodes)))
    assert all('scale' not in n and 'matrix' not in n for n in a.g['nodes']+b.g['nodes'])
    assert np.allclose(b.rot('Dock__Body'),[0,0,0,1])
    h=b.nodes['H']['translation'][1]*1000+b.pos('Dock__Body')[300,2]
    center=h+b.pos('Transfer__Core')[300,2]
    high=h+b.pos('Ring')[300,2]
    assert abs(center-174.7)<.001 and abs(high-center-319)<.001
    # Strict inside regions of regular polygonal ring and superellipse deck.
    # Ignore a small margin and only count positive witnesses (no exclusion claim).
    regions={'ring':(175.51,178.64,high-85.99,high-51.01)}
    if k=='4030':
        regions['floor']=(185.01,249.8,h-278.99,h-216.01)
    hits={r:{} for r in regions}
    best={r:0. for r in regions}
    witnesses={}
    max_r=0.
    for n in list(a.nodes)[1:]:
        t=a.pos(n)
        q=a.rot(n)
        v=a.vertices(n)
        radius=np.sqrt((v*v).sum(1).max())
        max_r=max(max_r,float(np.hypot(t[:,0],t[:,1]).max()+radius))
        # Each part is rigid. Evaluate each relevant position once.
        keep=(t[:,2]+radius>high-86.1)&(t[:,2]-radius<h-216 if k=='4030' else t[:,2]-radius<high-51)
        if not keep.any():continue
        poses,index=np.unique(np.c_[t,q][keep],axis=0,return_inverse=True)
        for j,pose in enumerate(poses):
            xyz=v@matrix(pose[3:]).T+pose[:3]+[0,0,center-174.7]
            r=np.hypot(xyz[:,0],xyz[:,1])
            z=xyz[:,2]
            for name,(ri,ro,lo,hi) in regions.items():
                margin=np.minimum(np.minimum(r-ri,ro-r),np.minimum(z-lo,hi-z))
                i=margin.argmax()
                if margin[i]<=0:continue
                mask=np.zeros(205,bool)
                mask[keep]=index.ravel()==j
                hits[name].setdefault(n,np.zeros(205,bool))[:] |= mask
                if margin[i]>best[name]:
                    best[name]=margin[i]
                    witnesses[name]=dict(part=n,frame=int(np.argmax(mask)),xyz=xyz[i].tolist(),r=r[i])
    return dict(parked_ring_z=high,conditions=regions,upper_bound_radius=max_r,witness=witnesses,
                any_witness={r:spans(np.logical_or.reduce(list(x.values()),axis=0)) if x else [] for r,x in hits.items()},
                by_part={r:{n:spans(m) for n,m in x.items()} for r,x in hits.items()})

def escape(b,axis):
    # Conservative straight ray in +X or +Y relative to H, held at F300.
    # Whole rigid mesh AABB first; per triangle only if the whole box is too close.
    worst,part,end=1.e9,None,-1.e9
    f=300
    centre=b.pos('Transfer__Core')[f]
    def walk(i,R,p):
        nonlocal worst,part,end
        node=b.g['nodes'][i]
        n=node['name']
        if n=='Transfer__Core':return
        if n not in ('H','Dock__Body'):
            p=p+R@b.pos(n)[f]
            R=R@matrix(b.rot(n)[f])
        if 'mesh' in node:
            for prim in b.g['meshes'][node['mesh']]['primitives']:
                v=b.array(prim['attributes']['POSITION'])*1000@R.T+p-centre
                end=max(end,v[:,axis].max())
                def distance(lo,hi):
                    g=np.maximum(0,np.maximum(lo,-hi))
                    g[...,axis]=np.maximum(-hi[...,axis],0)
                    return np.linalg.norm(g,axis=-1).min()
                if distance(v.min(0),v.max(0))>=worst:continue
                acc=b.g['accessors'][prim['indices']]
                view=b.g['bufferViews'][acc['bufferView']]
                index=np.frombuffer(b.raw,{5123:'<u2',5125:'<u4'}[acc['componentType']],acc['count'],
                                   b.start+view.get('byteOffset',0)+acc.get('byteOffset',0))
                t=v[index.reshape(-1,3)]
                for depth in range(5):
                    lo,hi=t.min(1),t.max(1)
                    gap=np.maximum(0,np.maximum(lo,-hi))
                    gap[:,axis]=np.maximum(-hi[:,axis],0)
                    ds=np.linalg.norm(gap,axis=-1)
                    mask=(ds<min(181,worst)) if depth<4 else np.zeros(len(ds),bool)
                    if (~mask).any() and ds[~mask].min()<worst:
                        worst,part=ds[~mask].min(),n
                    if not mask.any():break
                    a,c,e=t[mask].transpose(1,0,2)
                    u,w,z=(a+c)/2,(c+e)/2,(a+e)/2
                    t=np.stack([[a,u,z],[u,c,w],[w,e,z],[u,w,z]]).transpose(0,2,1,3).reshape(-1,3,3)
        for child in node.get('children',[]):walk(child,R,p)
    walk(0,np.eye(3),np.zeros(3))
    return dict(clearance_lower_bound_R175=worst-175,limiting_part=part,
                max_relative=end,axis='XY'[axis])


def mechanism(b,k):
    out={}
    if k=='4030':
        for i in range(4):
            parts=[f'Belly__{i}_{j}' for j in range(4)]
            bottom=[b.pos(n)[:,2]+b.vertices(n)[:,2].min() for n in parts]
            top=[b.pos(n)[:,2]+b.vertices(n)[:,2].max() for n in parts]
            out[i]=dict(guide_overlap_min=(top[0]+253).min().clip(max=163),
                        stage_overlap_min=min((t-z).min() for t,z in zip(top[1:],bottom)),
                        lower_end_in_ring_band_z=(-51+b.pos('Ring')[:,2]-bottom[-1]).min())
    else:
        for s in (-1,1):
            arm=f'Hang__{s}_0'
            rail=f'Send__{s}_4'
            keeper=f'UpperKeeper__{s}'
            rod=b.pos(arm)
            bottom=b.pos(rail)[:,2]+b.vertices(rail)[:,2].min()
            top=rod[:,2]+b.vertices(arm)[:,2].max()
            gap=bottom-top
            # Test on the vertical rod axis at keeper centre height. The
            # 20-gon roller's inradius exceeds 7.8. Both spans are strict.
            dx,dy,dz=(rod-b.pos(keeper)).T
            crossing=(abs(dx)<7.8)&(abs(dy)<17.9)&(dz<67)&(dz>-143)
            parts=[f'Hang__{s}_{j}' for j in range(5)]
            overlap=min((b.pos(t)[:,2]-b.pos(z)[:,2]+210).min() for z,t in zip(parts,parts[1:]))
            ring=b.vertices('Ring')
            pin=ring[(ring[:,0]*s>176)&(abs(ring[:,1])<6.01)&(abs(ring[:,2]+66)<6.01)]
            assert np.max(abs(b.pos("Ring")[:,:2]-b.pos("Transfer__Core")[:,:2]))<.001
            # The 20-sided end caps have vertices only at 176.5 and 187.
            assert np.isclose(abs(pin[:,0]),176.5,atol=.0001).any()
            assert not any((n,'rotation') in b.tracks for n in [arm,rail,keeper,'Ring'])
            assert np.isclose(b.vertices(arm)[:,0],5.6,atol=.0001).any()
            assert np.isclose(b.vertices(keeper)[:,0],8,atol=.0001).any()
            # Actual surface generator at x=182+5.6, y=arm Y. Test at z=92 against
            # the fixed box placed on Dock__Frame by carrier.py.
            case=b.vertices('Dock__Frame')*[s,1,1]
            assert all(np.min(np.linalg.norm(case-[x,y,z],axis=1))<.001
                       for x in (182,188) for y in (-29.5,29.5) for z in (69,115))
            fixed=(abs(rod[:,1])<29.49)&(abs(rod[:,0]*s+5.6-185)<2.99)&(dz<58)&(dz>-143)
            out[s]=dict(gap_frames=spans(gap>.001),gap_max=gap.max(),gap_at_300=gap[300],
                        overlap_min=overlap,upper_keeper_axis_inside=spans(crossing),
                        fixed_case_witness=spans(fixed),pin_inner_clearance_R175=176.5-175,pin_outer_x=(pin[:,0]*s).max())
    return out

def wheels(a):
    out=[]
    for j in range(4):
        # Distance to the axle in XZ is invariant over all wheel angles.
        right=[(1,0),(0,1),(-1,0),(0,-1)][j]
        def local(n):
            v=a.vertices(n)@matrix(a.rot(n)[102]).T+a.pos(n)[102]
            return np.c_[v[:,:2]@right-212,v[:,2]-69]
        radius=max(np.linalg.norm(local(n),axis=1).max() for n in a.nodes if n.startswith(f'Wheel{j}__sole'))
        name=f'Armor__Fender{j}_1'
        # Lower bound from every triangle box projected into XZ.
        u=local(name)
        dist=1.e6
        start=0
        for pr in a.g['meshes'][a.nodes[name]['mesh']]['primitives']:
            ix=np.array(a.data(pr['indices'])).reshape(-1,3)
            tri=u[start+ix]
            d=np.maximum(0,np.maximum(tri.min(1),-tri.max(1)))
            dist=min(dist,np.linalg.norm(d,axis=1).min())
            start+=a.g['accessors'][pr['attributes']['POSITION']]['count']
        out.append(dict(wheel=j,tread_radius=radius,central_guard_radius_lower_bound=dist,
                        clearance_lower_bound=dist-radius))
    return out


def check(k):
    normal=W/'72TS-ArmorCore-r11'/k
    dock=W/'72TS-BodyDock-r11'/k
    path=W/'72TS-Path-r11'
    a=Model(normal/'CoreDeploy.glb')
    b=Model(dock/'dock.glb')
    info=read(normal/'study.json')
    build=read(dock/'build.json')
    digest=hashlib.sha256(b.raw).hexdigest()
    src=path/(k+'-'+digest[:8])
    motion=read(src.with_suffix('.json'))
    assert sha(normal/'ball.glb')==info['ball']==build['inputs']['ball']
    assert hashlib.sha256(a.raw).hexdigest()==info['sha256']
    assert digest==build['glb']==motion['sha']
    assert sha(W/'72TS-NormalVRM-r11'/k/f'72TS{k}-SeatRelease.glb')==build['inputs']['seat']
    out=dict(normal_sha=info['sha256'],ball_sha=info['ball'],dock_sha=digest,
             normal=a.audit(True),dock=b.audit(False))
    coverage={**info['travel_samples'],**info['boundary_pairs']}
    assert sorted(map(int,coverage))==list(range(103)) and not any(coverage.values())
    with src.with_suffix('.csv').open() as f:
        rows=list(csv.DictReader(f))
    assert [int(row['frame']) for row in rows]==list(range(601))
    xyz=b.pos('Transfer__Core')+b.pos('Dock__Body')+[0,0,b.nodes['H']['translation'][1]*1000]
    for i,axis in enumerate(['Y','Z']):
        assert abs(xyz[:,i+1]-[float(row[axis]) for row in rows]).max()<.001
    down=np.abs([float(row['bottom']) for row in rows])<.001
    lock=(abs(b.pos('Ring')-b.pos('Transfer__Core')).max(1)<.001)&(abs(b.rot('Transfer__Core')-[0,0,0,1]).max(1)<1.e-6)
    for i in range(4):
        lock &= abs(b.rot('Shoe_'+str(i))-[0,0,0,1]).max(1)<1.e-6
    assert np.max(abs(b.rot('Ring')-[0,0,0,1]))<1.e-6
    assert spans(lock)==motion['seat']['locked_pose'] and spans(down)==motion['floor']['grounded']
    gaps=np.array([[float(r[f'LowerKeeper__{s}_capsule_gap']) for s in (-1,1)] for r in rows[:93]])
    out['support']=dict(locked=spans(lock),floor=spans(down),both=spans(lock&down),
                        neither=spans(~lock&~down),both_roller_gaps_over_001=spans(gaps.min(1)>.001),
                        lower_roller_gap_max=gaps.max(),both_lower_gap_max=gaps.min(1).max(),
                        both_lower_gap_frame=int(gaps.min(1).argmax()),
                        max_pad_error=max(abs(r['radial_gap']) for r in motion['seat']['contact_edges']))
    out['arm']=mechanism(b,k)
    out['splice']=splice(a,b,k)
    axis,move=(0,1010) if k=='4030' else (1,620)
    route=escape(b,axis)
    route.update(shift=move,margin_in_all_poses=move-route['max_relative']-out['splice']['upper_bound_radius'])
    out['proposal']=route
    if k=='4052':out['wheels']=wheels(a)
    return out


if __name__=='__main__':
    print(json.dumps({k:check(k) for k in ('4030','4052')},indent=2))

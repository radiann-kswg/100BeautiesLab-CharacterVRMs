"""Compare Claude's retimed Blender source with the final rigid VRM, units mm."""
import json,sys,numpy as np
from pathlib import Path
from scipy.optimize import linprog
sys.path.insert(0,'.deps')
import fcl

def load(path):
    d=np.load(sys.argv[1] if path=='base' else 'actual.npz')
    keys=json.loads(str(d['links']))
    names=list(d['bones'])
    matrices={k:v for k,v in zip(names,d['motion'].swapaxes(0,1))}
    V={k:d['v'+k]*1000 for k in keys}
    F={k:d['f'+k] for k in keys}
    return d,keys,matrices,V,F

def shape(v,t):
    z=fcl.BVHModel()
    z.beginModel(len(t),len(v))
    z.addSubModel(np.ascontiguousarray(v,dtype=float),np.ascontiguousarray(t,dtype=np.int32))
    z.endModel()
    return z

def report(file):
    d,B,M,V,F=load(file)
    rails=[k for k in B if k.startswith('Carrier')]
    plates=[k for k in B if k.startswith('V2_back plate')]
    assert len(plates)==2
    count=len(next(iter(M.values())))
    step=204/(count-1)
    A={k:M[B[k]] for k in B}
    xyz={k:a[:,:3,3]*1000 for k,a in A.items()}
    for k in rails+plates:
        assert abs(A[k][:,:3,:3]-np.eye(3)).max()<.000002
    S={k:shape(V[k],F[k]) for k in B}
    def obj(k,t):
        return fcl.CollisionObject(S[k],fcl.Transform(np.ascontiguousarray(A[k][t,:3,:3]),xyz[k][t]))
    # AABB broad phase, simultaneous swept pairs of every carrier and every other part
    bounds={}
    for k in B:
        lo=V[k].min(0)
        hi=V[k].max(0)
        rot=A[k][:,:3,:3]
        c=rot@((lo+hi)/2)+xyz[k]
        r=abs(rot)@((hi-lo)/2)
        bounds[k]=c-r,c+r
    hits={}
    mins={}
    cert={}
    for i,k in enumerate(rails):
        l,h=bounds[k]
        for j in B:
            if j in rails[:i+1] or (file=='base' and j not in plates):continue
            a,b=bounds[j]
            possible=np.where(np.all((a<=h)&(b>=l),axis=1))[0]
            contact=[]
            for f in possible:
                if fcl.collide(obj(k,f),obj(j,f),fcl.CollisionRequest(),fcl.CollisionResult()):
                    contact.append(1+int(f)*step)
            pair=k+' / '+j
            if contact:hits[pair]=[len(contact),contact[0],contact[-1],88 in contact]
            if j not in plates or file=='base':continue
            rel=xyz[k]-xyz[j]
            # For each pair, bound the whole path by projecting the rail, the
            # relative translations and the plate onto a common separating axis.
            # Every in-between offset is a convex combination of successive keys.
            cons=[]
            for verts,signs in [(V[k],(1,0,0)),(rel,(0,1,0)),(-V[j],(0,0,1))]:
                cons.append(np.c_[-verts,np.tile(signs,(len(verts),1))])
            C=np.vstack(cons)
            result=linprog([0,0,0,-1,-1,-1],A_ub=C,b_ub=np.zeros(len(C)),bounds=[(-1,1)]*3+[(None,None)]*3)
            assert result.success
            u=result.x[:3]
            if np.linalg.norm(u)>1e-10:
                u=u/np.linalg.norm(u)
                sep=(V[k]@u).min()+(rel@u).min()-(V[j]@u).max()
                cert[pair]=[float(sep),u.tolist()]
            else:cert[pair]=[0,[]]
            # triangle distance for every distinct relative position
            dist=1e6
            for f in np.unique(rel,axis=0,return_index=True)[1]:
                gap=fcl.distance(obj(k,f),obj(j,f),fcl.DistanceRequest(),fcl.DistanceResult())
                if gap<dist:dist=gap;where=1+int(f)*step
            mins[pair]=[dist,where]
    print(file,'hits',len(hits),str(hits)[:600],flush=True)
    r={'samples':count,'carrier_parts':len(rails),'plate_parts':len(plates),'collisions_count_first_last_f88':hits}
    if file!='base':
        print('min sample',min((m,k) for k,m in mins.items()),'certificates',sorted((m[0],k) for k,m in cert.items())[:4])
        _,base,ref,P,G=load('base')
        assert all(k in ref for k in M if k.startswith('Arm181'))
        same=[k for k in M if k.startswith('Arm181')]
        delta=max(float(abs((ref[k]-ref['hips'])-(M[k][::4]-M['hips'][::4])).max()) for k in same)
        print('max matrix error',delta)
        r.update(sha256=str(d['vrm']),plate_arm_bones_relative_to_hips=len(same),max_matrix_delta=delta,
                 plate_distances_mm_and_frame=mins,separating_plane_mm_and_axis=cert)
    return r
results={f:report(f) for f in ['base','actual']}
Path('clearance14.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
r=results['actual']
assert not r['collisions_count_first_last_f88']

assert r['max_matrix_delta']<.00002
assert min(v[0] for v in r['separating_plane_mm_and_axis'].values())>.05

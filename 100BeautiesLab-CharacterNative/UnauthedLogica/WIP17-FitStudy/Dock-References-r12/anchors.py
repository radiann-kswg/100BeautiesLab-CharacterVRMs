"""Read-only mounting samples from r11 GLBs. Millimetres; no meshes are generated."""
from pathlib import Path
import sys,json,hashlib
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(W/'Dock-References-r11'))
from recheck import Model,matrix,np,read

def norm(v):
    return np.sqrt((v*v).sum(-1))

def phases(a,n):
    rot=np.array([matrix(q) for q in a.rot(n)[:103]])
    return rot,a.pos(n)[:103]

def angular(az,t):
    u,v=np.deg2rad([az,t])
    return np.array([np.cos(u)*np.sin(v),np.sin(u)*np.sin(v),np.cos(v)])

def faces(a,n):
    out=[]
    for p in a.g['meshes'][a.nodes[n]['mesh']]['primitives']:
        v=a.array(p['attributes']['POSITION'])*1000
        i=a.g['accessors'][p['indices']]
        buf=a.g['bufferViews'][i['bufferView']]
        idx=np.frombuffer(a.raw,{5123:'<u2',5125:'<u4'}[i['componentType']],i['count'],
            a.start+buf.get('byteOffset',0)+i.get('byteOffset',0))
        out.append(v[idx.reshape(-1,3)])
    return np.vstack(out)

def seats(a,n):
    # Nine samples on the actual back face; corners stay off the beveled border.
    t=faces(a,n)
    c=a.pos(n)[0]-[0,0,174.7]
    ix=np.flatnonzero((abs(norm(t+c)-173.7)<.001).all(1))
    t=t[ix]
    u=t.mean(1)
    az=np.rad2deg(np.arctan2(c[1],c[0]))
    theta=np.rad2deg(np.arccos(c[2]/norm(c)))
    if 'Crown' in n:
        targets=[angular(az,t) for t in (14,27) for az in range(0,360,45)]
    else:
        h,w=next(d for s,d in {'Scissor':(32,8),'Instep':(17,10),'Shoulder':(8,36),
                               'Contact':(15,11),'Fender':(25,11)}.items() if s in n)
        targets=[angular(az+i,theta+j) for i in (-w,0,w) for j in (-h,0,h)]
    selected=np.argmax((u+c)@np.array(targets).T,axis=0)
    p=u[selected]
    inward=np.cross(t[selected,1]-t[selected,0],t[selected,2]-t[selected,0])
    inward/=norm(inward)[:,None]
    assert ((inward*(p+c)).sum(1)<0).all()
    return p,inward,ix[selected]

def suffix(i):
    return ('.%03d'%i if i else '')

def sources(n):
    if 'Crown' in n:return ['Head__TS head','Head__TS head base','Head__TS handle']
    j=int(next(c for c in n if c.isdigit()))
    if 'Shoulder' in n:
        return [f'X{j}__{s}__upperEnd' for s in (-1,1)]+[f'X{j}__common']
    i=int(n[-1])
    if 'Scissor' in n:
        ix=suffix(j*2+int(i>1))
        return ['Original__TS pivot cap'+ix,'Original__TS hip cover'+ix,f'X{j}__common']
    if 'Instep' in n:
        return [f'X{j}__boot',f'X{j}__common']
    if 'Fender' in n:
        return [f'Wheel{j}__carrier',f'Wheel{j}__way7',f'Wheel{j}__way5']
    h=int(n.split('_')[-2])
    return ['Original__Leaf bed'+suffix(j+h*4),f'Leaf{h}-{j}__slide4',f'Lift{j}__{h*4}']

def host(a,n):
    # Actual triangle barycentres near the six main faces. Discard tiny triangles.
    tri=faces(a,n)
    p=tri.mean(1)
    axis=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    use=norm(axis)>1.
    axis=axis[use]/norm(axis[use])[:,None]
    p=p[use]
    directions=np.vstack([np.eye(3),-np.eye(3)])
    ix=np.unique((p@directions.T+5*axis@directions.T).argmax(0))
    return p[ix],axis[ix],np.flatnonzero(use)[ix]

def world(local,rot,pos):
    return np.einsum('tij,nj->tni',rot,local)+pos[:,None,:]

def scan(a,n,cache):
    p,u,panel_ix=seats(a,n)
    r,x=phases(a,n)
    world_p=world(p,r,x)
    inward=world(u,r,0*x)
    choices=[]
    for source in sources(n):
        if source not in cache:
            f,g,ix=host(a,source)
            m,y=phases(a,source)
            cache[source]=f,g,world(f,m,y),world(g,m,0*y),ix
        f,g,world_f,normal,host_ix=cache[source]
        vec=world_f[:,None]-world_p[:,:,None]
        d=norm(vec)
        direction=vec/np.maximum(d[:,:,:,None],.00001)
        # Cosines at fixed pivots, positive = exits into free side of the face.
        back=np.einsum('tpfi,tpi->tpf',direction,inward).min(0)
        outward=-np.einsum('tpfi,tfi->tpf',direction,normal).max(0)
        lo=d.min(0)
        hi=d.max(0)
        ratio=hi/np.maximum(.01,lo)
        score=ratio+.018*hi+40*np.maximum(0,.08-back)+24*np.maximum(0,.08-outward)+np.maximum(0,12-lo)
        i,j=np.unravel_index(score.argmin(),score.shape)
        lengths=d[:,i,j]
        choices.append((score[i,j],dict(host=source,panel_face=int(panel_ix[i]),host_face=int(host_ix[j]),panel_local=p[i].tolist(),panel_inward=u[i].tolist(),
            host_local=f[j].tolist(),host_normal=g[j].tolist(),min_mm=lo[i,j],max_mm=hi[i,j],
            fmin=int(lengths.argmin()),fmax=int(lengths.argmax()),ratio=ratio[i,j],
            panel_cos=back[i,j],host_cos=outward[i,j],
            f0_mm=lengths[0],f102_mm=lengths[102])))
    return min(choices,key=lambda it:it[0])[1]

def check(k):
    folder=W/'72TS-ArmorCore-r11'/k
    a=Model(folder/'CoreDeploy.glb')
    sha=hashlib.sha256(a.raw).hexdigest()
    assert sha==read(folder/'study.json')['sha256']
    a.audit(True)
    cache={}
    candidates={n:scan(a,n,cache) for n in a.nodes if n.startswith('Armor__')}
    offset={}
    start=0
    for n in a.g['nodes'][1:]:
        offset[n['name']]=start
        start+=sum(a.g['accessors'][x['indices']]['count']//3 for x in a.g['meshes'][n['mesh']]['primitives'])
    for n,row in candidates.items():
        row['plate_id']=offset[n]+row['panel_face']
        row['body_id']=offset[row['host']]+row['host_face']
        row['front_facing']=bool(min(row['host_cos'],row['panel_cos'])>.05)
    return dict(sha=sha,panels=candidates)

if __name__=='__main__':
    print(json.dumps({k:check(k) for k in ('4030','4052')},indent=2))

"""Independent check of the r12 working pivot tracks. No model changes."""
from anchors import W,Model,np,faces,phases,norm,read,hashlib,json
from pathlib import Path
import argparse

def assess(k,route):
    a=Model(W/'72TS-ArmorCore-r11'/k/'CoreDeploy.glb')
    a.audit(True)
    raw=route.read_bytes()
    rows=json.loads(raw)
    names=list(a.nodes)[1:]
    start=np.cumsum([0]+[sum(a.g['accessors'][x['indices']]['count']//3 for x in a.g['meshes'][n['mesh']]['primitives']) for n in a.g['nodes'][1:]])
    keys={n for n in names if n.startswith('Armor__')}
    connected={row['plate']:row['root'] for row in rows}
    assert len(connected)==len(rows) and set(connected)<=keys
    def chain(n):
        seen=[]
        while n in keys:
            if n in seen or n not in connected:return False
            seen.append(n)
            n=connected[n]
        return n in names
    def endpoint(index,n):
        i=np.searchsorted(start,index,'right')-1
        assert names[i]==n,(n,names[i])
        t=faces(a,n)[index-start[i]]
        r,x=phases(a,n)
        return r@t.mean(0)+x
    summaries={}
    for row in rows:
        n=row['plate']
        coords=np.array(row['points'])
        assert coords.shape[0]==103
        errors=[]
        for idx,name in [(0,n),(-1,row['root'])]:
            actual=endpoint(row['faces'][idx],name)
            errors.append(norm(coords[:,idx]-actual).max())
        vec=np.diff(coords,axis=1)
        length=norm(vec)
        u=vec/length[:,:,None]
        angle=np.rad2deg(np.arccos(np.clip((u[1:]*u[:-1]).sum(-1),-1,1)))
        f,i=np.unravel_index(angle.argmax(),angle.shape)
        r=row['radius']
        l=length.min(0)-6*r-.5
        count=1+np.ceil((np.ptp(length,axis=0)+.5)/(.83*l))
        overlap=l-(length.max(0)-6*r-l)/(count-1)
        summaries[n]=dict(parent=row['root'],body_chain=chain(n),pin_error=max(errors),
                          segments=length.shape[1],min_overlap_mm=overlap.min(),
                          peak_step_deg=angle[f,i],step_to=int(f+1),stage_count=count.tolist())
    return dict(route_sha=hashlib.sha256(raw).hexdigest(),linked=sum(int(r['body_chain']) for r in summaries.values()),
                missing=sorted(keys-set(connected)),max_error=max((r['pin_error'] for r in summaries.values()),default=None),
                max_angle=max((r['peak_step_deg'] for r in summaries.values()),default=None),plates=summaries)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--folder',type=Path,default=W/'72TS-ArmorCore-r12')
    args=parser.parse_args()
    print(json.dumps({k:assess(k,args.folder/k/'mounts.json') for k in ('4030','4052')},indent=2))

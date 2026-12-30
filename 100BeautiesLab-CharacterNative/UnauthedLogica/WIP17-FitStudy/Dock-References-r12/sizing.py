"""Fit fixed-length concentric hollow stages to parent-local triangle pairs.
A sizing study only. Does not change r11/r12 or test collisions.
"""
import sys,json,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
from anchors import W,Model,np,phases,norm,faces,read
HERE=Path(__file__).resolve().parent

def stages(k):
    a=Model(W/'72TS-ArmorCore-r11'/k/'CoreDeploy.glb')
    a.audit(True)
    source=read(HERE/'anchors.json')[k]
    assert hashlib.sha256(a.raw).hexdigest()==source['sha']
    names=list(a.nodes)[1:]
    start=np.cumsum([0]+[sum(a.g['accessors'][x['indices']]['count']//3 for x in a.g['meshes'][n['mesh']]['primitives'])
                         for n in a.g['nodes'][1:]])
    budget=300000-int(start[-1])
    cache={}
    def frame(index):
        i=int(np.searchsorted(start,index,'right')-1)
        n=names[i]
        if n not in cache:
            r,x=phases(a,n)
            cache[n]=(r,x,faces(a,n))
        r,x,t=cache[n]
        v=t[index-start[i]]
        p=r@v.mean(0)+x
        normal=np.cross(v[1]-v[0],v[2]-v[0])
        return n,p,r@(normal/norm(normal))
    result={}
    for n,entry in source['panels'].items():
        name,p,u=frame(entry['plate_id'])
        host,q,v=frame(entry['body_id'])
        assert n==name and host==entry['host']
        d=norm(q-p)
        assert abs(d.min()-entry['min_mm'])<1.e-6 and abs(d.max()-entry['max_mm'])<1.e-6
        direction=(q-p)/d[:,None]
        def tilt(r):
            t=(r*direction).sum(-1)
            return np.rad2deg(np.arccos(np.clip(t,-1,1))).max()
        L=d.min()-10.5
        if L<=0: raise ValueError(n)
        count=max(2,1+int(np.ceil(np.ptp(d)/(.8*L))))
        overlap=L-np.ptp(d)/(count-1)
        assert overlap>=.2*L-1.e-6
        result[n]=dict(host=host,panel_tilt_deg=tilt(u),host_tilt_deg=tilt(-v),
                       tube_length=L,count=count,min_overlap=overlap,
                       triangulated_8sided_tubes=64*count,
                       preliminary_gpu_angle_length_filter=bool(min(entry['panel_cos'],entry['host_cos'])>.335
                            and d.min()>=17 and d[0]<=180 and d[102]<=167))
    return dict(budget=budget,estimate_for_tubes=sum(e['triangulated_8sided_tubes'] for e in result.values()),
                preliminary_count=sum(e['preliminary_gpu_angle_length_filter'] for e in result.values()),panels=result)

if __name__=='__main__':
    print(json.dumps({k:stages(k) for k in ('4030','4052')},indent=2))

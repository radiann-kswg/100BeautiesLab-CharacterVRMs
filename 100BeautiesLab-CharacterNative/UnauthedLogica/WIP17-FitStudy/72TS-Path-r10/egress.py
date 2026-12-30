"""Refine the conservative ground projection for the 4052 aft ray."""
from path import HERE,Path,sys,json,scene,min_radius,sha


def check(src):
    report=json.loads((HERE/'path.json').read_bytes())
    g=report['4052']
    assert json.loads((src/'4052/h.json').read_bytes())['sha']==g['source']
    forward={}
    for n,t in scene(src/'4052',9).items():
        # Any part of a triangle behind the start is closest at the start,
        # already bounded by the descent cylinder. Ahead, project along Y.
        q=t[t[:,:,1].max(1)>=600]
        if len(q):
            forward[n]=min_radius(q[:,:,[0,2,1]],[0,174.7])
    r0=min(g['down_cylinder_radii'].values())
    a=report['4030']['ground_exit_projection']['+X']['r']
    b=min(r0,min(forward.values()))
    assert min(a,b)>175
    return dict(input_sha=sha(HERE/'path.json'),R175_gap_4030_X=a-175,
                R175_gap_4052_Y=b-175,behind_4052=r0,ahead_4052=forward)


if __name__=='__main__':
    info=check(Path(sys.argv[1]))
    data=(json.dumps(info,indent=2,allow_nan=False)+'\n').encode()
    dst=HERE/'egress.json'
    if not dst.exists():
        with dst.open('xb') as f:
            f.write(data)
    assert dst.read_bytes()==data

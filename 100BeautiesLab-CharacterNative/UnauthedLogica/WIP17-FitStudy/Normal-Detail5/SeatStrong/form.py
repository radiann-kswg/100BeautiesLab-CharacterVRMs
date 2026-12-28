"""Machine the outer free corner of each double lid. Coordinates are F1 mm."""
from seat import *
from adjust import replace

def lid(s,i):return f'Lid lid {s}{i}'
LIDS=[lid(s,i) for s in 'LR' for i in [0,1]]
def corner(a,k,depth=4.3,flat=15.,run=19.):
    # A cosine return avoids re-entrant corners at the end of the recess.
    sign=1 if ' L' in k else -1
    src=a.mesh(k)
    lo,hi=src.bounds
    w,h,l=hi-lo
    assert np.allclose([w,h,l],[22.,2.6,156.],atol=.0001)
    inner=lo[0] if sign==1 else -hi[0]
    t=np.r_[0,np.linspace(flat,flat+run,21),l]
    offset=depth*(1+np.cos(np.clip((t-flat)/run,0,1)*np.pi))/2
    line=np.array([[inner,lo[2]],[inner,hi[2]],*zip((inner+w-offset)[::-1],(lo[2]+t)[::-1])])
    v=np.vstack([np.c_[sign*line[:,0],np.full(len(line),y),line[:,1]] for y in (lo[1],hi[1])])
    n=len(line); faces=[]
    for j in range(1,n-1):
        faces += [[0,j+1,j],[n,n+j,n+j+1]]
    for j in range(n):
        b=(j+1)%n
        faces += [[j,b,n+b],[n+b,n+j,j]]
    m=tm.Trimesh(v,faces,process=False)
    if m.volume<0:m.invert()
    assert m.is_volume and m.body_count==1
    return m
def build(folder,parts):
    a=unit()
    dst=path('30',folder/'Models')
    f=File(VRM)
    for k,q in parts.items():replace(f,a,k,q)
    dst.parent.mkdir(parents=True,exist_ok=True)
    f.write(dst)
    h=sha(dst)
    for p in VRM.parent.glob('*.json'):
        d=read(p)
        if 'trial' in d:
            assert d['trial']==HASH
            d['trial']=h
            save(dst.parent/p.name,d)
        else:shutil.copyfile(p,dst.parent/p.name)
    log(folder/'30-fit.json',dict(source=HASH,sha=h,changes=list(parts)))
    return h
if __name__=='__main__':
    a=unit()
    print(build(WORK/'lids',{k:corner(a,k) for k in LIDS}))

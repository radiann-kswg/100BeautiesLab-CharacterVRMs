"""Paths in mm. Input from shell.py in 72TS-BodyDock-r10. +Y rear, +Z up."""
import sys
from pathlib import Path
import json, hashlib, struct
import numpy as np

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
W=HERE.parent
sys.path.insert(0,str(W/'72TS-Transfer-Check-r07'))
from check import rotation

R=179.
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ball(k):
    f=W/'72TS-ArmorCore-r10'/k/'ball.glb'
    raw=f.read_bytes()
    size=struct.unpack_from('<I',raw,12)[0]
    g=json.loads(raw[20:20+size])
    root=g['nodes'][0]
    assert sorted(root['children'])==list(range(1,len(g['nodes'])))
    radii={}
    bottoms={}
    for n in g['nodes'][1:]:
        assert not set(n).intersection(('matrix','scale','children','skin'))
        m=rotation(n.get('rotation',[0,0,0,1]))
        xyz=np.array(n.get('translation',[0.,0.,0.]))*1000-[0,0,174.7]
        points=[]
        for p in g['meshes'][n['mesh']]['primitives']:
            a=g['accessors'][p['attributes']['POSITION']]
            b=g['bufferViews'][a['bufferView']]
            assert a['componentType']==5126 and not b.get('byteStride') and 'sparse' not in a
            offset=size+28+a.get('byteOffset',0)+b.get('byteOffset',0)
            v=np.frombuffer(raw,'<f4',a['count']*3,offset).reshape(-1,3)
            points.append(v@m.T*1000+xyz)
        v=np.vstack(points)
        radii[n['name']]=np.linalg.norm(v,axis=1).max()
        bottoms[n['name']]=v[:,2].min()
    assert len(bottoms)==len(g['nodes'])-1
    assert max(radii.values())<=175 and abs(min(bottoms.values())+174.7)<.0001
    return dict(sha256=sha(f),parts=len(bottoms),radius=max(radii.values()),
                bottom=min(bottoms.values()),lowest=min(bottoms,key=bottoms.get),
                next_gap=sorted(bottoms.values())[1]+174.7)


def scene(d,i):
    with np.load(d/f'{i:02d}.npz',allow_pickle=False) as z:
        parts={}
        for key,t in z.items():
            assert np.isfinite(t).all()
            parts.setdefault(key.split('@')[0],[]).append(t)
    return {n:np.vstack(t).astype(float) for n,t in parts.items()}


def min_radius(t,xy):
    # Exact distance to projected triangles, including triangles over the axis.
    a=t[:,:,:2]-xy
    d=np.roll(a,-1,1)-a
    den=(d*d).sum(2)
    u=np.clip(-(a*d).sum(2)/np.where(den==0,1,den),0.,1.)
    dist=np.linalg.norm(a+u[:,:,None]*d,axis=2).min(1)
    side=a[:,:,0]*d[:,:,1]-a[:,:,1]*d[:,:,0]
    dist[(side.min(1)>0)|(side.max(1)<0)]=0.
    return float(dist.min())


def descend(parts,y,top):
    # Keep triangles even if only a corner enters the vertical span.
    out={}
    for n,t in parts.items():
        subset=t[(t[:,:,2].min(1)<=top+175)&(t[:,:,2].max(1)>=-.001)]
        if len(subset):out[n]=min_radius(subset,[0,y])
    return out


def box(parts,low,high):
    return {n:float(np.maximum(t.min(1)-high,low-t.max(1)).max(1).min()) for n,t in parts.items()}


def exit_lines(parts,y):
    # Extra test after retrieval of the support. Infinite ground rays along +/-X, +/-Y.
    out={}
    for label,axis,s in [('+Y',1,1),('-Y',1,-1),('+X',0,1),('-X',0,-1)]:
        radii={}
        for n,f in parts.items():
            t=f-[0,y,174.7]
            t=t[(t[:,:,axis]*s).max(1)>=-175]
            if len(t):radii[n]=min_radius(t[:,:,[1-axis,2,axis]],[0,0])
        out[label]=dict(closest=min(radii,key=radii.get),r=min(radii.values()))
    return out


def check(k,src):
    d=src/k
    meta=json.loads((d/'h.json').read_text(encoding='utf-8'))
    assert meta['sha']==sha(W/meta['source'])
    h=meta['height']
    closed=scene(d,7)
    opened=scene(d,8)
    ground=scene(d,9)
    assert opened.keys()==ground.keys() and all(np.array_equal(t,ground[n]) for n,t in opened.items())
    b=ball(k)
    top=h-(100 if k=='4030' else 0)
    y=0 if k=='4030' else 600
    start=box(closed,[-R,-R,h-175],[R,R,h+175])
    horizontal=box(opened,[-R,-R,top-175],[R,y+R,top+175])
    vertical=descend(opened,y,top)
    out=dict(source=meta['sha'],ball=b,triangles=sum(map(len,opened.values())),height=h,
             centre_07_08_09=[[0,0,h],[0,y,480 if k=='4030' else top],[0,y,174.7]],
             closed_box=start,feed_box=horizontal,down_cylinder_radii=vertical,
             down_gap=min(vertical.values())-R,down_stroke=top-174.7,
             ground_exit_projection=exit_lines(ground,y))
    print(k,'closed,feed,down',min(start.values()),min(horizontal.values()),min(vertical.values()),
          sorted(vertical.items(),key=lambda x:x[1])[:6],flush=True)
    if k=='4030':
        assert abs(closed['Hip_1'][:,:,0].max()+20.04)<.1
        out['belly_inradius']=float(185*np.cos(np.pi/144))
        out['belly_gap']=out['belly_inradius']-R
    else:
        for n,v in closed.items():
            if n in ('Blade_3','TS_leaf_2'):
                mask=np.ones(len(v),bool) if n=='Blade_3' else v[:,0,1]>v[:,0,0]
                assert mask.sum()==(104 if n=='Blade_3' else 10736)
                assert np.allclose(opened[n][mask],v[mask]@rotation([0,0,np.sin(np.pi/8),np.cos(np.pi/8)]).T,
                                   atol=.00015,rtol=0)
                assert np.array_equal(v[~mask],opened[n][~mask])
                w=v[mask]
                # Rotation does not change radius or height.
                near=w[(w[:,:,2].min(1)<h+175)&(w[:,:,2].max(1)>h-175)]
                if len(near):out[n+'_turn_radius']=min_radius(near,[0,0])
            else:
                assert np.array_equal(v,opened[n]),n
        out['hatch_inner_x']=224-224*np.cos(np.radians(88))-18*np.sin(np.radians(88))
    assert min(start.values())>0 and min(horizontal.values())>0 and out['down_gap']>0
    for key,value in out.items():
        if key.endswith('_turn_radius'): assert value>R
    return out


if __name__=='__main__':
    src=Path(sys.argv[1])
    # The shared shell preview changes while a worker is waiting for the GPU slot.
    if src.parent.name.lower()=='72ts-bodydock-r10' and src.name.startswith('shell-'):
        current=Path((src.parent/'source.txt').read_text(encoding='utf-8-sig').strip())
        assert current.parent.resolve()==src.parent.resolve() and current.name.startswith('shell-')
        src=current
    print('Shell input',src,flush=True)
    report={k:check(k,src) for k in ('4030','4052')}
    report['shell_sha256']=sha(W/'72TS-BodyDock-r10/shell.py')
    data=(json.dumps(report,indent=2,allow_nan=False)+'\n').encode()
    dst=HERE/'path.json'
    if not dst.exists():
        with dst.open('xb') as f:
            f.write(data)
    assert dst.read_bytes()==data

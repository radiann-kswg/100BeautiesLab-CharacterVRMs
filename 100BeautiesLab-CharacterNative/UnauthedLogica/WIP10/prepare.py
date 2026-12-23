"""Recover outer V2 surfaces with their original colors; separate armor at assembly.
Run with Python 3.12, numpy, manifold3d 4.0, shapely 2.2. All distances in mm.
"""
from readsource import *
sys.path.insert(0,str(Path(__file__).parent/'_lib'))
def skin(p):
    import manifold3d as m
    parts=source(p)
    bodies=[]
    for i,(n,(v,f,c)) in enumerate(parts.items()):
        s=m.Manifold(m.Mesh(v.astype('f'),f.astype('uint32'))).as_original(i+1)
        assert s.volume()>0,(n,s.volume())
        bodies.append(s)
    S=m.Manifold.batch_boolean(bodies,m.OpType.Add)
    assert S.status()==m.Error.NoError
    g=S.to_mesh64()
    a=g.vert_properties[g.tri_verts]
    original_id=np.repeat(np.array(g.run_original_id).astype('i'),np.diff(g.run_index).astype('i')//3)
    # The wheel skins become exposed as they slide apart. Recover areas hidden
    # by the hip block from a second union of the moving axle assembly.
    import re
    exposed={}
    if "181-" in p.name:
        for side in ['L','R']:
            ids=[i for i,n in enumerate(parts) if re.match(side+r" (tyre|wheel cap|carry ring|wheel disc|hub|bit lamp)",n)]
            wheel=m.Manifold.batch_boolean([bodies[i] for i in ids],m.OpType.Add).to_mesh64()
            w=wheel.vert_properties[wheel.tri_verts]
            mask=np.repeat(np.array(wheel.run_original_id).astype('i'),np.diff(wheel.run_index).astype('i')//3)
            for i in ids:exposed[i]=w[mask==i+1]
    out={}
    sub={}
    for i,n in enumerate(parts):
        tri=exposed.get(i,a[original_id==i+1])
        if not len(tri):continue
        # Divide broad and tall panels on a plane. Keep the 181 wheel assembly whole.
        v=tri.reshape(-1,3)
        r=np.linalg.norm(v-(v.min(0)+v.max(0))/2,axis=1).max()
        if (r>154 or (r>111 and n in ('core frame','pelvis','helmet','octagon helmet','back shell','skull'))) and not ('181-' in p.name and n[1:].startswith((' tyre',' wheel',' hub',' carry',' bit'))):
            axis=np.argmax(np.ptp(v,axis=0))
            mid=(v[:,axis].max()+v[:,axis].min())/2
            for sign in [-1,1]:
                cut=[]
                for face in tri:
                    poly=[]
                    for k,P in enumerate(face):
                        Q=face[k-1]
                        u=(P[axis]-mid)*sign-.12
                        w=(Q[axis]-mid)*sign-.12
                        if (u>0)!=(w>0):poly.append(P+u/(u-w)*(Q-P))
                        if u>0:poly.append(P)
                    for j in range(2,len(poly)):cut.append([poly[0],poly[j-1],poly[j]])
                if cut:
                    tag=n+(" A" if sign<0 else " B")
                    out[tag]=np.array(cut)
                    sub[tag]=n
        else:
            out[n]=tri
            sub[n]=n
    data=dict(source_parts=len(parts),union_l=S.volume()/1e6,surface_mm2=S.surface_area(),names=sub,embedded=[k for k in parts if k not in sub.values()])
    dest=Path('Skins')/p.stem.split('-')[0]
    dest.parent.mkdir(exist_ok=True)
    np.savez(dest.with_suffix('.npz'),**out)
    dest.with_suffix('.json').write_text(json.dumps(data,indent=2)+'\n')
    print(dest,len(out),data['embedded'],round(data['union_l'],3),flush=True)
if __name__=='__main__':
    for p in sorted(Path('Source').glob('*-normal-design-v2.glb')):skin(p)

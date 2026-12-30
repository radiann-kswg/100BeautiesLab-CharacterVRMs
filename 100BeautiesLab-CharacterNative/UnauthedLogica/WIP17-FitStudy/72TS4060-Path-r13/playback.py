"""Compare Unity's composite sequence directly against both input GLBs."""
from diagnose import *
import hashlib

def inspect(src,folder):
    report=h.read(HERE/'contacts.json')
    folder=Path(folder)
    meta=h.read(folder/'inputs.json')['items']
    assert [v['sha'] for v in meta]==[report['vrm'],VRM]
    dock=W/'72TS4060-BodyDock-Lite-r13/4060/dock.glb'
    assert h.sha(dock)==report['dock']
    raw=folder/'4060.csv'
    a=np.loadtxt(raw,delimiter=',',skiprows=1)
    f=np.arange(901)
    active=(f>=300)&(f<=600)
    k=np.where(active,300,np.where(f>600,f-300,f))
    body=np.clip(f-348,0,204)
    assert a.shape==(901,28) and np.isfinite(a).all()
    assert np.array_equal(a[:,:5],np.column_stack([f,k,body,active,249500-103518*active]))
    g,b=h.unpack(dock)
    clips=h.paths(g,b)
    pos=clips[CORE,'translation'][1].astype(float)*1000
    center=(pos+h.C@(1000*np.array(g['nodes'][0]['translation'])))*[-1,-1,1]
    unity=center[:,[0,2,1]]
    delta=lambda u,v:float(np.linalg.norm(u-v,axis=1).max())
    u=np.clip(np.minimum(f-300,600-f)/48,0,1)
    shift=np.outer(u*u*(3-2*u),[0,0,300])
    residual=dict(H=delta(a[:,9:12],shift),center=delta(a[:,12:15],unity[300]),
                  carrier=delta(a[:,16:19],unity[k]+shift),carrier_return=delta(a[:,16:19],a[::-1,16:19]))
    gl,buf=h.unpack(src)
    tracks=h.paths(gl,buf)
    normal_origin=unity[300]-[0,174.7,0]
    # X,Z,Y after Unity axis conversion and 180 degree yaw.
    for j,name in enumerate(['Landing__pad','Armor__Coil07','Arm__deck3__b0']):
        if (name,'translation') in tracks:
            t,p,m=tracks[name,'translation']
            assert m=='STEP'
            pts=p[np.searchsorted(t.astype(float),body/24,'right').clip(1)-1].astype(float)
        else:pts=np.tile(gl['nodes'][h.names(gl)[name]]['translation'],(901,1))
        residual[name]=delta(a[:,19+3*j:22+3*j],pts[:,[0,2,1]]*1000+normal_origin)
    print(residual)
    assert max(residual.values())<.002
    # Use actual logged offsets during visibility of the normal model.
    threshold=h.read(HERE/'hold.json')
    margin=threshold['projection_normal_min']-threshold['projection_body_max']
    limits=np.where((body>0)&(body<204),margin,-174.932-threshold['projection_body_max'])
    bound=(a[:,11]+limits-residual['center'])[active]
    assert bound.min()>15
    normalized=hashlib.sha256(raw.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    return dict(csv_lf=normalized,dock=report['dock'],normal=GLB,frames=len(a),residual_mm=residual,
                min_projected_mm=float(bound.min()),switch=[300,600],normal_frames=[348,552])

if __name__=='__main__':
    store('playback.json',inspect(source(),sys.argv[2] if len(sys.argv)>2 else W/'72TS4060-Unity-r14/join'))

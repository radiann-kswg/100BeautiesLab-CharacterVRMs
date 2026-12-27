"""Identify the two horizontal F88 edge samples, including prior trial stages."""
from common5 import *
import verify
verify.angles=[(162,0),(342,0)]
ctx=verify.gl.create_standalone_context()
report={}
for label,p in [('base',path('11',sf.SOURCE)),('ground',ground('11')),('surface',path('11',SURFACE/'Models')),('detail',path('11',MODELS))]:
    m=Rig(p)
    masks=np.unpackbits(np.stack(list(verify.masks(ctx,m,88))),axis=1).reshape(2,2048,2048)
    report[label]=dict(sha=m.sha,pixels=[])
    if label=='base':base=masks;original=m
    poses=original.pose(88); modified=m.pose(88)
    for i,y,x in np.argwhere(base!=masks):
        az=verify.angles[i][0]
        a=np.deg2rad(az)
        r=np.array([np.cos(a),0,-np.sin(a)])
        point=np.array([(x-1023.5)*.5,(y-1023.5)*.5+380])
        near=[]
        source,geometry=(m,modified) if masks[i,y,x] else (original,poses)
        for part,(v,_,_) in zip(source.parts,geometry):
            q=np.column_stack((v@r,v[:,1]))-point
            t=q[part['f']]
            f=t[(t.min(axis=1)<=.002).all(1)&(t.max(axis=1)>=-.002).all(1)]
            if not len(f):continue
            g=np.roll(f,1,axis=1)
            edge=g-f
            dist=(f[:,:,0]*g[:,:,1]-f[:,:,1]*g[:,:,0])/np.maximum(1e-10,np.linalg.norm(edge,axis=-1))
            if np.any((dist.min(1)>=-.002)|(dist.max(1)<=.002)):near.append(part['name'])
        report[label]['pixels'].append(dict(yaw=az,xyMm=point.tolist(),added=bool(masks[i,y,x]),surfaces=near))
    print(label,report[label]['pixels'])
save(OUT/'outline-11.json',report)

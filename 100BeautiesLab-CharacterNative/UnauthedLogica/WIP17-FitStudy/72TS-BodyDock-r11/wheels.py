"""4052: replay normal sole transforms on the points of the armed rigid payload."""
from model import *
from scipy.spatial import cKDTree,ConvexHull

def measure(v,u,pose,source):
    normal=source.with_name('CoreDeploy.glb')
    g,b=h.unpack(normal)
    nodes=h.names(g)
    j=h.names(v)['Transfer__Core']
    plates=[]
    for n in v['nodes']:
        if 'skin' not in n:continue
        skin=v['skins'][n['skin']]
        if j not in skin['joints']:continue
        bone=skin['joints'].index(j)
        inv=h.array(v,u,skin['inverseBindMatrices'])[bone].reshape(4,4).T
        for p,f,prim in h.mesh(v,u,n):
            mask=h.array(v,u,prim['attributes']['JOINTS_0'])[:,0]==bone
            if mask.any():plates.append(p[mask])
    M=pose(j)[300]@inv
    landed=(np.vstack(plates)@M[:3,:3].T+M[:3,3]-pose(j)[300,:3,3])@h.C.T*1000+[0,0,174.7]
    tree=cKDTree(landed)
    lift=pose(j)[300,1,3]*1000-174.7
    tracks=h.paths(g,b)
    times=np.unique(np.concatenate([row[0] for row in tracks.values()]))
    def channel(name,key,default):
        if (name,key) in tracks:
            t,arr,mode=tracks[name,key]
            assert mode=='STEP'
            return arr[np.maximum(0,np.searchsorted(t,times,side='right')-1)].astype(float)
        return np.tile(g['nodes'][nodes[name]].get(key,default),(len(times),1))
    results=[]
    for i in range(4):
        prefix=f'Wheel{i}__'
        hub=1000*channel(prefix+'tyre','translation',[0]*3)
        deployed=abs(hub[:,2]-69)<.0001
        assert deployed.any()
        gaps=np.full(deployed.sum(),np.inf)
        points=[]
        error=0.
        names=[x for x in nodes if x.startswith(prefix+'sole')]
        assert len(names)==64
        for name in names:
            n=g['nodes'][nodes[name]]
            verts=np.vstack([p for p,_,_ in h.mesh(g,b,n)]).astype('d')*1000
            p0=np.array(n.get('translation',[0]*3))*1000
            R0=Rot.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()
            distance,index=tree.query(verts@R0.T+p0,workers=1)
            error=max(error,float(distance.max()))
            local=(landed[index]-p0)@R0
            p=channel(name,'translation',[0]*3)[deployed]*1000
            R=Rot.from_quat(channel(name,'rotation',[0,0,0,1])[deployed]).as_matrix()
            pts=local@R.transpose(0,2,1)+p[:,None,:]
            gaps=np.minimum(gaps,pts[:,:,2].min(axis=1)+lift)
            points.append(pts[0]-hub[deployed][0])
        xz=(np.vstack(points)@Rot.from_euler('z',90*i,degrees=True).as_matrix())[:,[0,2]]
        minSupport=-ConvexHull(xz).equations[:,2].max()
        maxSupport=np.linalg.norm(xz,axis=1).max()
        limits=[float(69+lift-maxSupport),float(69+lift-minSupport)]
        results.append(dict(wheel=i,pads=len(names),vertices=len(xz),matchMaxMm=error,
            groundKeys=int(deployed.sum()),firstLastSeconds=times[deployed][[0,-1]].tolist(),
            staticGapMm=[float(gaps.min()),float(gaps.max())],fullTurnGapMm=limits))
        assert error<.001 and max(abs(gaps))<.001 and max(map(abs,limits))<.001,results[-1]
    return dict(motion=h.sha(normal),sourceKeys=len(times),heightOffsetMm=float(lift),wheels=results)

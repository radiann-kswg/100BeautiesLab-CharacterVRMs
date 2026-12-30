"""Contact of the four shoes with the actual low-poly faces. glTF metres -> mm."""
from fork import *
from collections import Counter

def cut(poly,axis,bound,sign):
    pts=[]
    for i,q in enumerate(poly):
        p=poly[i-1]
        u=(p[axis]-bound)*sign;v=(q[axis]-bound)*sign
        if (u<0)!=(v<0):pts.append(p+(q-p)*(u/(u-v)))
        if v>=0:pts.append(q)
    return pts

def support(skin,y0,y1,z=-90.):
    best=(-1e10,None,None)
    for name,t in skin.items():
        tri=t[(t[:,:,1].min(1)<=y1)&(t[:,:,1].max(1)>=y0)&(t[:,:,2].min(1)<=z)&(t[:,:,0].max(1)>140)]
        for face in tri:
            p=cut(cut(cut(face,1,y0,1),1,y1,-1),2,z,-1)
            for q in p:
                if q[0]>best[0]:best=(q[0],name,q)
    return best

def measure(k, path=None):
    if path is None:
        path=ROOT.parent/'72TS-ArmorCore-r10'/k/'ball.glb'
    g,b=h.unpack(path)
    world=h.world(g)
    assert len(g['nodes'][0]['children'])==len(g['nodes'])-1
    skin={};rad=[];parts=Counter()
    for i,m in enumerate(g['nodes'][1:],1):
        nm=m['name'];assert not nm.startswith(('Shell__','Rail__'))
        tris=[]
        for v,f,_ in h.mesh(g,b,m):
            p=(v@world[i,:3,:3].T+world[i,:3,3])*1000
            p=np.column_stack((p[:,0],-p[:,2],p[:,1]-174.7))
            rad.append(float(np.linalg.norm(p,axis=1).max()))
            if nm.startswith('Armor__'):tris.append(p[f])
        if tris:skin[nm]=np.vstack(tris)
    assert max(rad)<175 and len(skin)=={'4030':33,'4052':37}[k]
    contacts=[]
    for d in ['+X','+Y','-X','-Y']:
        hits=[]
        for q0,q1 in [(-7,7),(-6.4,-2.4),(2.4,6.4)]:
            x,name,at=support(skin,q0,q1)
            assert -90.001<at[2]<-89.999
            hits.append(dict(range_mm=[q0,q1],part=name,tip_xyz_mm=at.tolist(),inset_mm=A-x))
        contacts.append(dict(direction=d,surfaces=hits))
        skin={n:p[:,:,[1,0,2]]*[1,-1,1] for n,p in skin.items()}
    return dict(sha=h.sha(path),radius_mm=max(rad),plates=len(skin),contacts=contacts)

if __name__=='__main__':
    data={k:measure(k) for k in ['4030','4052']}
    for k,v in data.items():
        print(k,v['radius_mm'])
        for c in v['contacts']:print(c['direction'],[(s['part'],round(s['inset_mm'],4),round(s['tip_xyz_mm'][1],4))for s in c['surfaces']])
    save(ROOT/'fit.json',(json.dumps(data,indent=2)+'\n').encode())

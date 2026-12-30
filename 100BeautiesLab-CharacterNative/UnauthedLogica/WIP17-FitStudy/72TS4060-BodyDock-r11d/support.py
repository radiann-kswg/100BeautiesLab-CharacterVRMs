"""72TS4060 r11d. Fit two sprung runners to the saved r11c triangles in leaf space."""
import sys,csv,io
from pathlib import Path
this=Path(__file__).resolve().parent
sys.path.insert(0,str(this.parent/'72TS-BodyDock-r11'))
from parts import *
from verify import poses,verify

K='4060'
RC=W/'72TS4060-BodyDock-r11c'/K
SRC=RC/'dock.glb'
PIN='95f46e76977c7842e8970221f471be5e4d168765b3ab3784a8b7433832a8f29c'
CORE='Transfer__Core'
LEAF='Ramp__Leaf'
SIDES=(-1,1)
def support(s):return f'Support__{s}'

def clip_band(tris,lo,hi):
    # X is constant through the roll. Clip once and retain the polygon edges.
    subset=tris[(tris[:,:,0].min(1)<=hi)&(tris[:,:,0].max(1)>=lo)]
    polygons=[]
    for tri in subset:
        p=list(tri)
        for plane,sign in [(lo,1),(hi,-1)]:
            if not p:break
            q=[];a=p[-1]
            for b in p:
                if (a[0]-plane)*(b[0]-plane)<0:
                    q.append(a+(b-a)*((plane-a[0])/(b[0]-a[0])))
                if (b[0]-plane)*sign>=0:q.append(b)
                a=b
            p=q
        if p:polygons.extend(zip([p[-1]]+p[:-1],p))
    return np.array(polygons)

def height(edges,R,p,z0,z1):
    # Maximum leaf Y on the exact intersection of the ball triangles and
    # the contact rectangle's extrusion. A linear maximum is on an edge.
    y=edges@R[1]+p[1]
    z=edges@R[2]+p[2]
    mask=(z[:,0]>=z0)&(z[:,0]<=z1)
    high=y[mask,0].max(initial=-np.inf)
    for bound in (z0,z1):
        ix=(z[:,0]-bound)*(z[:,1]-bound)<0
        if ix.any():
            u=(bound-z[ix,0])/(z[ix,1]-z[ix,0])
            high=max(high,(y[ix,0]+u*(y[ix,1]-y[ix,0])).max())
    return high

def fit(g,b):
    ids=h.names(g);world=poses(g,b)
    local=np.linalg.inv(world(ids[LEAF]))@world(ids[CORE])
    assert abs(local[:,0,:3]-[-1,0,0]).max()<1e-6
    assert abs(local[:,0,3]).max()<1e-7
    def faces(n):
        return np.vstack([v[f] for v,f,m in h.mesh(g,b,g['nodes'][ids[n]])]).astype(float)*1000
    tri=faces(CORE)
    # Only the outer band can reach the contact plane (distance >174 mm).
    tri=tri[np.max(np.sum(tri*tri,axis=2),axis=1)>172**2]
    leaf=faces(LEAF)
    result={}
    for s in SIDES:
        # Exclude the narrower end cap of the guide rib.
        beam=leaf[(leaf[:,:,1].max(1)<-59.49)&((leaf[:,:,0]*s).min(1)>116.99)
                  &(np.abs(leaf[:,:,0]*s-126).max(1)>8.99)]
        assert len(beam)==12
        x0,y0,z0=beam.min((0,1));x1,y1,z1=beam.max((0,1))
        edges=clip_band(tri,-x1,-x0)
        extension=np.zeros(301)
        for f in range(151,266):
            extension[f]=y0-height(edges,local[f,:3,:3],local[f,:3,3]*1000,z0,z1)
        assert extension[151:266].min()>0 and extension.max()<.49,(s,extension.min(),extension.max())
        # Bring up the preload before handover, unload after touchdown.
        extension[146:151]=extension[151]*np.array([.04,.15,.32,.56,.79])
        extension[266:271]=extension[265]*np.array([.79,.56,.32,.15,.04])
        result[s]=extension[T]
        print('stroke mm',s,extension[151:266].min(),extension.max(),flush=True)
    return result

def assembly(g,b,strokes):
    S=Scene(K,SRC)
    assert S.g['materials']==g['materials']
    S.g['nodes']=deepcopy(g['nodes']);S.nodes=h.names(g)
    S.tracks={n:(v,mode) for n,(t,v,mode) in h.paths(g,b).items()}
    split={s:0 for s in SIDES}
    for i,n in enumerate(g['nodes']):
        if 'mesh' not in n:continue
        S.g['nodes'][i].pop('mesh')
        name=n['name']
        for p,f,pr in h.mesh(g,b,n):
            v=p.astype('d')*1000
            mat=pr['material']
            uv=pr['attributes'].get('TEXCOORD_0')
            if name==LEAF:
                assert uv is None
                if mat==S.ma[dark]:
                    mask=v[f,1].max(1)<-59.49
                    for s in SIDES:
                        take=mask&((v[f,0]*s).min(1)>116.99)
                        split[s]+=int(take.sum())
                        rail=S.node(support(s),LEAF,p=tr(y=-strokes[s]))
                        S.add(rail,mat,v[f[take]])
                    assert mask.sum()==24
                    f=f[~mask]
                if mat==S.ma[silver]:
                    # Move the top of each rib down 5 mm to house the guides.
                    mask=abs(v[:,1]+60)<.001
                    assert mask.sum()==36,mask.sum()
                    v[mask,1]=-55.
            if len(f):S.add(name,mat,v,f,None if uv is None else h.array(g,b,uv))
    assert set(split.values())=={12}
    for s in SIDES:
        pins=S.node(f'Pin__{s}',support(s))
        for z in (28,127,227,327):
            x=s*126
            # Hollow guide, retaining collar and sliding polished pin. The
            # moving shoulder is flush with the underside of the 3 mm tread.
            ring(S,LEAF,steel,(x,0,z),2.45,4.8,-58.2,-55,axis='y',N=24)
            ring(S,LEAF,gold,(x,0,z),2.45,5.25,-58.6,-58.2,axis='y',N=24)
            rod(S,pins,silver,(x,-59.5,z),(x,-55.55,z),2.25,24)
            rod(S,pins,dark,(x,-59.5,z),(x,-59.05,z),4.6,24)
    S.g['asset']['generator']='72TS4060 Body Dock r11d'
    return S


def check(out,strokes):
    folder=out/K
    g,b=h.unpack(folder/'dock.glb');v,u=h.unpack(folder/'72TS4060-Armored-WIP.vrm')
    old,raw=h.unpack(SRC)
    base=h.paths(old,raw);actual=h.paths(g,b)
    assert set(actual)-set(base)=={(support(s),'translation') for s in SIDES}
    for key,(t,a,mode) in base.items():
        T1,A1,M1=actual[key]
        assert mode==M1 and np.array_equal(t,T1) and np.array_equal(a,A1),key
    fwd=range(151,266)
    rows=[];record={}
    for doc,buf,label in [(g,b,'glb'),(v,u,'vrm')]:
        pose=poses(doc,buf);idx=h.names(doc)
        leafInv=np.linalg.inv(pose(idx[LEAF]))
        left=[]
        for s in SIDES:
            name=support(s)
            travel=leafInv@pose(idx[name])
            assert abs(travel[:,:3,:3]-np.eye(3)).max()<1e-6
            assert abs(travel[:,[0,2],3]).max()<1e-7
            measured=-travel[:,1,3]*1000
            assert abs(measured-strokes[s]).max()<.00001
            assert np.allclose(measured,measured[::-1],atol=.00001)
            assert abs(measured[:146]).max()<.00001
            left.append(measured)
            if label=='glb':
                data=np.vstack([p[f] for p,f,m in h.mesh(doc,buf,doc['nodes'][idx[name]])])
                assert len(data)==12
                assert np.allclose((data.max((0,1))-data.min((0,1)))*1000,[18,3,333],atol=.0001)
                record[name]=dict(minMm=float(min(measured[151:266])),maxMm=float(max(measured)),
                                  pinGuideOverlapMinMm=float(3.05-max(measured)))
        rows.extend((label,i,*[round(x[i],9)for x in left]) for i in range(601))
    csvfile=io.StringIO()
    writer=csv.writer(csvfile,lineterminator='\n');writer.writerow(['file','frame','negative_x_mm','positive_x_mm']);writer.writerows(rows)
    save(folder/'stroke.csv',csvfile.getvalue().encode())
    dump(folder/'supports.json',dict(base=PIN,glb=h.sha(folder/'dock.glb'),originalTracks=len(base),
         contact=[151,265,335,449],keysEachWay=len(fwd),sides=record))
    print(record,flush=True)

def main(out):
    assert h.sha(SRC)==PIN
    g,b=h.unpack(SRC)
    strokes=fit(g,b)
    S=assembly(g,b,strokes)
    folder=out/K;path=folder/'dock.glb'
    save(path,S.finish())
    name='72TS4060-Armored-WIP.vrm'
    tmp=out/'binding'/name
    info=vrm(K,path,tmp)
    v,u=h.unpack(tmp)
    v['asset']['generator']=S.g['asset']['generator']
    v['extensions']['VRMC_vrm']['meta']['version']='WIP-TS-BodyDock-r11d'
    save(folder/name,h.pack(v,bytearray(u)))
    for file in info['files']:save(folder/file,(tmp.parent/file).read_bytes())
    parent=h.read(RC/'build.json')
    assert parent['glb']==PIN
    info.update(vrm=h.sha(folder/name),glb=h.sha(path),inputs={**parent['inputs'],'r11c':PIN},stage='r11',
                closed=parent['closed'],ballSource=parent['ballSource'])
    dump(folder/'build.json',info)
    print(info['vrm'],info['glb'],flush=True)
    verify(K,out,out)
    check(out,strokes)
if __name__=='__main__':main(Path(sys.argv[1]))

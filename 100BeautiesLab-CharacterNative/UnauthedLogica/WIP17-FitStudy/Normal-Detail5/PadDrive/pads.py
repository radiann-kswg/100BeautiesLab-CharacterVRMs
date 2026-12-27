"""Cut the actual curved front triangles. Right-handed, millimetres relative to the closed centre."""
import sys, csv, shutil
from pathlib import Path
OUT=Path(__file__).resolve().parent
BASE=OUT.parent/'Contact5'
sys.path[:0]=[str(BASE),str(OUT.parents[1]/'Ground-5')]
from supports import V,np,R,save,read,SRC
sys.path.insert(0,str(OUT))
from collections import defaultdict

Z=np.array([0.,0.,1.])
def triangulate(poly):
    for i in range(2,len(poly)):
        a,b,c=poly[0],poly[i-1],poly[i]
        if np.linalg.norm(np.cross((b-a)[:3],(c-a)[:3]))>1e-8:
            yield [a,b,c]

def split(tris,box):
    # Clip only +Z faces, interpolating source normals through new edges.
    a,b,c,d=box
    lo=tris[:,:,:2].min(1);hi=tris[:,:,:2].max(1)
    face=np.cross(tris[:,1,:3]-tris[:,0,:3],tris[:,2,:3]-tris[:,0,:3])
    keep=(hi[:,0]>a)&(lo[:,0]<b)&(hi[:,1]>c)&(lo[:,1]<d)&(face[:,2]>1e-8)
    # Exclude rear webs projecting into the same rectangle on 273.
    keep &= tris[:,:,2].mean(1)>110
    outside=list(tris[~keep]);inside=[]
    for tri in tris[keep]:
        poly=list(tri)
        for ax,cut,sign in [(0,a,1),(0,b,-1),(1,c,1),(1,d,-1)]:
            if not poly:break
            yes=[];no=[]
            p=poly[-1]
            for q in poly:
                s=(p[ax]-cut)*sign;t=(q[ax]-cut)*sign
                if s*t<0:
                    v=p+(q-p)*(s/(s-t));v[ax]=cut
                    yes.append(v);no.append(v)
                if t>=0:yes.append(q)
                if t<=0:no.append(q)
                p=q
            outside.extend(triangulate(no))
            poly=yes
        inside.extend(triangulate(poly))
    assert inside,box
    return np.array(outside),np.array(inside)

def wall(front,depth):
    rim={}
    for tr in front:
        for i in range(3):
            p,q=tr[i-1,:3],tr[i,:3]
            k=tuple(sorted((tuple(p.round(5)),tuple(q.round(5)))))
            if k in rim: del rim[k]
            else:rim[k]=(p,q)
    tris=[]
    for p,q in rim.values():
        u=Z*depth
        normal=np.cross(q-p,Z)
        if np.linalg.norm(normal)<1e-8:continue
        normal/=np.linalg.norm(normal)
        for vs in [[q,p,p-u],[q,p-u,q-u]]:tris.append(np.c_[vs,[normal]*3])
    return np.array(tris)

def shift(t,amount):
    a=t.copy();a[:,:,:3]-=amount*Z
    return a
def flip(t):
    a=t[:,::-1].copy();a[:,:,3:]*=-1
    return a
def ease(t):
    u=np.clip(t,0,1);return u**3*(10+u*(-15+6*u))

def build(n):
    src=V.path(n,SRC/'Models')
    f=V.File(src);d=f.doc
    r=V.Rig(src)
    tr={k:x[:1] for k,x in r.raw.items()}
    sk=r.skin(tr);world=r.world(tr)
    ibms=list(f.get(f.skin['inverseBindMatrices']))
    byname={p['name']:(p,i) for p,i in zip(r.parts,[x['mesh'] for x in f.nodes if 'mesh'in x])}
    out=OUT/'Sources'/src.parent.name
    out.mkdir(parents=True,exist_ok=True)
    tag=src.parent.name
    motion=read(src.parent/(tag+'-motion.json'))
    timeline=np.minimum(np.arange(205),np.arange(204,-1,-1))
    travel=1-ease(timeline/5)
    pads=defaultdict(list);ledger=[]
    with (OUT/'pads.csv').open(encoding='utf8') as inp:
        for row in csv.DictReader(inp):
            if row['id']==n:pads[row['host']].append(row)
    def joint(j,name,mm,rot=None,pivot=None):
        idx=len(f.nodes);node=dict(name=name)
        f.nodes[j].setdefault('children',[]).append(idx)
        f.nodes.append(node)
        ibm=ibms[f.joints.index(j)].copy()
        W=world[j][0]
        xyz=mm@W[:3,:3]*.001
        if pivot is not None:
            origin=(pivot+V.C-W[:3,3])@W[:3,:3]*.001
            node['translation']=origin.tolist()
            ibm[12:15]-=origin
            xyz+=origin
        f.joints.append(idx);ibms.append(ibm)
        vals={'translation':xyz}
        if rot is not None:
            vals['rotation']=R.from_rotvec(rot@W[:3,:3]).as_quat()
        for prop,x in vals.items():
            unity=x*([-1,1,1] if prop=='translation' else [1,-1,-1,1])
            motion['tracks'].append(dict(bone=name,rotation=prop=='rotation',data=unity.ravel().round(10).tolist()))
            for clip in d['animations']:
                pose=x if clip['name']=='CoreDeploy' else x[:1]
                clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=idx,path=prop)))
                clip['samplers'].append(dict(input=f.put(np.arange(len(pose))/24,bounds=True),output=f.put(pose),interpolation='LINEAR'))
        return idx
    def assign(p,idx,tri,name=None):
        M=sk[p['bone']][0];u=tri.reshape(-1,6)
        coords=(u[:,:3]+V.C-M[:3,3])@M[:3,:3]*.001
        normal=u[:,3:]@M[:3,:3];normal/=np.linalg.norm(normal,axis=1)[:,None]
        vals,rev=np.unique(np.c_[coords,normal].astype('f4'),axis=0,return_inverse=True)
        attrs=dict(POSITION=f.put(vals[:,:3],bounds=True),NORMAL=f.put(vals[:,3:]),
           WEIGHTS_0=f.put(np.tile([1,0,0,0],(len(vals),1))),
           JOINTS_0=f.put(np.tile([f.joints.index(idx),0,0,0],(len(vals),1)),5123))
        prim=dict(attributes=attrs,material=p['mat'],indices=f.put(rev.ravel(),5125))
        if name:
            d['scenes'][0]['nodes'].append(len(f.nodes))
            f.nodes.append(dict(name=name,mesh=len(d['meshes']),skin=0))
            d['meshes'].append(dict(name=name,primitives=[prim]))
        else:
            d['meshes'][byname[p['name']][1]]['primitives']=[prim]
    for host,rows in pads.items():
        p,i=byname[host];j=p['bone'];M=sk[j][0]
        v=p['v']@M[:3,:3].T*1000+M[:3,3]-V.C
        tris=np.c_[v,p['n']@M[:3,:3].T][p['f']]
        floors=[]
        for row in rows:
            box=list(map(float,[row[k] for k in ('xmin','xmax','ymin','ymax')]))
            if row['group']=='lamp' and box[2]>60:box[2]-=.32;box[3]-=.32
            stroke=float(row['strokePlusZ'])
            code=f"Pad{n}_{len(ledger):02d}_{row['group']}"
            tris,face=split(tris,box)
            depth=.50 if n=='280' else stroke+1.50
            thick=.115 if n=='280' else depth-.12
            # The base is recessed, with the old surface now riding on a child joint.
            floors.extend([shift(face,depth),flip(wall(face,depth))])
            # 0.025 mm running clearance per side. Preserve the surface, including its curvature.
            a,b,c,h=box
            _,inset=split(face,[a+.025,b-.025,c+.025,h-.025])
            slide=np.concatenate([inset,flip(shift(inset,thick)),wall(inset,thick)])
            pos=joint(j,code,travel[:,None]*Z*stroke)
            assign(p,pos,slide,code+' shoe')
            ring=face[:,:,:3].reshape(-1,3)
            radius=float(np.linalg.norm(ring+stroke*Z,axis=1).max())
            ledger.append(dict(bone=code,host=host,stroke=stroke,depth=depth,radius=radius))
            if n=='280':links(j,p,code,face,stroke,travel,joint,assign,box)
        assign(p,j,np.concatenate([tris,*floors]))
    if n=='280':
        # All the display members ride the same guide, in chest-local coordinates.
        j=r.ids['Guide020']
        parent=r.world(r.raw)[r.parent[j]]
        F=timeline+1
        stroke=70*ease((F-7)/4)*ease((21-F)/6)
        xyz=r.raw[j,'translation']+parent[:,2,:3]*(.001*stroke[:,None])
        clip=next(a for a in d['animations'] if a['name']=='CoreDeploy')
        ch=next(c for c in clip['channels'] if c['target']==dict(node=j,path='translation'))
        clip['samplers'][ch['sampler']]['output']=f.put(xyz)
        track=next(t for t in motion['tracks'] if t['bone']=='Guide020' and not t['rotation'])
        track['data']=(xyz*[-1,1,1]).ravel().round(10).tolist()
        # Separate existing meshes as two mechanically linked banks. Pilot remains on its original parent.
        for key,distance in [('Cell',1.42),('Bus',1.07)]:
            parts=[(p,i) for name,(p,i) in byname.items() if name.startswith('280 '+key)]
            assert len(parts)==(9 if key=='Cell' else 2)
            j=parts[0][0]['bone']
            jj=joint(j,'Pad280_'+key,-(1-ease(timeline[:,None]/4))*Z*distance)
            for p,i in parts:
                assert p['bone']==j
                attr=d['meshes'][i]['primitives'][0]['attributes']
                attr['JOINTS_0']=f.put(np.tile([f.joints.index(jj),0,0,0],(len(p['v']),1)),5123)
    f.skin['inverseBindMatrices']=f.put(ibms)
    target=out/src.name;f.write(target)
    reread=V.Rig(target)
    assert len(reread.joints)==len(ibms)
    for k,x in r.raw.items():
        compare=[0,87,117,204] if n=='280' and k==(r.ids['Guide020'],'translation') else slice(None)
        assert np.array_equal(x[compare],reread.raw[k][compare])
    for ext in ['surface','balance','rest','motion']:
        data=motion if ext=='motion' else read(src.parent/(tag+'-'+ext+'.json'))
        if 'trial'in data:data['trial']=reread.sha
        save(out/(tag+'-'+ext+'.json'),data)
    save(OUT/(n+'-cuts.json'),dict(base=r.sha,pads=ledger))
    print(n,len(ledger),len(ibms),max(a['radius'] for a in ledger),flush=True)


def links(j,p,name,face,stroke,travel,joint,assign,box):
    # Two mirrored folding braces guided along the long side of the strip.
    # Pins are defined in F1. No sliding member passes through the display case.
    a,b,c,d=box
    along=int(d-c>b-a)
    tangent=np.eye(3)[along]
    start=np.array([(a+b)/2,(c+d)/2,0.])
    span=(d-c if along else b-a)
    def height(pt):
        for tri in face[:,:,:3]:
            A=(tri[1:,:2]-tri[0,:2]).T
            if abs(np.linalg.det(A))<1.e-10:continue
            u=np.linalg.solve(A,pt[:2]-tri[0,:2])
            if min(u)>=-1.e-6 and sum(u)<=1.000001:
                return tri[0,2]+u@(tri[1:,2]-tri[0,2])
        raise ValueError((name,pt))
    for side in [-1,1]:
        base=start+tangent*span*.24*side
        base[2]=height(base)-.465
        e=-side*tangent
        # Match the local slope when collapsed.
        L=(stroke+.34)*.57
        gradient=(height(base+e*L)-height(base))/L
        end=base-.31*gradient*e
        end[2]=height(end)-.147
        delta=end-base+travel[:,None]*stroke*Z
        t=delta@e;h=delta[:,2]
        offset=np.sqrt(L*L-(t*t+h*h)*.25)/np.hypot(t,h)
        elbow=base+delta*.5+offset[:,None]*(h[:,None]*e-t[:,None]*Z)
        cross=np.cross(e,Z)
        for level,(origin,tip) in enumerate([(np.tile(base,(205,1)),elbow),(elbow,base+delta)]):
            line=tip-origin
            assert np.max(abs(np.linalg.norm(line,axis=1)-L))<1e-6
            angle=np.arctan2(line[:,2],line@e)
            k=name+('_L' if side<0 else '_R')+str(level)
            # Cylinder pins are represented by the actual shared pivot, not separate markers.
            jj=joint(j,k,origin-origin[-21],(angle-angle[-21])[:,None]*cross,origin[-21])
            unit=line[-21]/L
            y=np.cross(cross,unit)
            verts=np.array([origin[-21]+s*line[-21]+sy*.042*y+sz*.17*cross
                            for s in (0,1) for sy in (-1,1) for sz in (-1,1)])
            tris=[]
            for quad in [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]:
                pts=verts[list(quad)]
                n=np.cross(pts[1]-pts[0],pts[2]-pts[0]);n/=np.linalg.norm(n)
                if n@(pts.mean(0)-verts.mean(0))<0:pts=pts[::-1];n=-n
                for ids in [[0,1,2],[0,2,3]]:tris.append(np.c_[pts[ids],[n]*3])
            assign(p,jj,np.array(tris),k+' link')

if __name__=='__main__':
    for n in sys.argv[1:] or ['11','273','280']:build(n)

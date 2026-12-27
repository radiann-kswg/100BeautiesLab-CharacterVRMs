"""Machine paired guides into the pelvis, preserving each unit's deployed outline."""
from surface_frame import *
import trimesh as tm
import manifold3d as md
import math

# (rail centre along roll direction, transverse offset, half length, half width)
POSITIONS={
    '11': [(-5,-8,25,2.6),(-15,5,15,2.5)],
    '273':[(3,-5,21,2.4),(-3,5,21,2.4)],
    '30':[(0,-3.4,5.35,2.6),(0,3.4,5.35,2.6)],
    '27':[(-25,5,7,2.25),(27,-3.4,9,2.1)],
    '280':[(-23,5,9,2.25),(24,-3.4,10,2.1)]}

# Offsets below the nominal 174.4 mm arc. Trade height for a shorter transfer.
SETBACK={'11':6.95,'273':5.85,'30':6.3,'27':5.75,'280':5.75}

def apron(i,a,file,side,mat,extra,home,key,bind,rise,depth):
    # Opposed rows slide inwards before the central guide rises.
    # Each adjacent pair engages by a 0.22 mm tongue and a matching slot.
    normal=1 if i else -1
    f=np.minimum(np.arange(205),np.arange(204,-1,-1))
    close=curve(f/5)
    ux=(a.ibm[home]@bind)[:3,0]
    uy=(a.ibm[home]@bind)[:3,1]
    for j in range(5):
        id0='Runner'+str(i)+' Leaf '+str(j)
        track=key
        if j:
            track='Runner'+str(i)+'Leaf'+str(j)
            delta=rise[:,None]*depth*uy-close[:,None]*normal*7.6*j*ux
            extend(file,home,track,(delta/1000).astype('<f4'),side)
            extra.append(mat[file.joints.index(home)])
        # Model the positive half, then rotate the other assembly by 180 degrees.
        u=j*7.6
        a0=u-5.1;a1=u+5.1
        z0=1.00+j*.98;z1=z0+.93
        v,g=arc(u,(z0+z1)/2,5.1,.465)
        v[::2,1]+=.55
        v[1::2,1]=6.82 if j==0 else 6.42
        blade=solid(v,g)
        if j<4:
            blade=blade+box([a0+.15,5.21,z1-.1],[a1-.15,5.73,z1+.27])
        if j:
            blade=blade-box([a0-1,5.15,z0-.1],[a1+1,5.79,z0+.28])
        t,b=triangles(blade)
        t[:,[0,2]]*=normal
        newpart(file,id0,track,'v2_steel' if j%2==0 else 'v2_joint',rigid(t,bind),b)

def solid(v,f):
    mesh=tm.Trimesh(v,f)
    if not mesh.is_watertight:
        # The deployed floating chassis has a single microscopic, triangular seam.
        open_idx=mesh.edges_unique_inverse
        edge=mesh.edges[np.bincount(open_idx)[open_idx]==1]
        assert len(edge)==3 and np.linalg.norm(np.ptp(mesh.vertices[edge.ravel()],axis=0))<.03
        a,b=edge[0]
        c=next(y for x,y in edge if x==b)
        mesh.faces=np.vstack([mesh.faces,[a,c,b]])
    assert mesh.is_volume
    return md.Manifold(md.Mesh(mesh.vertices.astype('f'),mesh.faces.astype('I')))

def box(lo,hi):
    return md.Manifold.cube(np.array(hi)-lo).translate(lo)

def triangles(s):
    assert not s.is_empty() and s.volume()>0
    z=s.to_mesh()
    return np.array(z.vert_properties[:,:3],float),np.array(z.tri_verts,int)

def flat(v,f):
    V=v[f];n=np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0])
    n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-14)
    return V.reshape(-1,3),np.repeat(n,3,axis=0),np.arange(f.size)

def newpart(file,name,key,mat,v,f):
    xyz,norm,idx=flat(v/1000,f)
    file.add(key,mat,xyz,norm,idx)
    file.nodes[-1]['name']=name
    file.doc['meshes'][-1]['name']=name

def change(file,part,v,f):
    node=next(node for node in file.nodes if node['name']==part['name'])
    pr,=file.doc['meshes'][node['mesh']]['primitives']
    xyz,norm,idx=flat(v/1000,f)
    k=part['bone']
    attrs=dict(POSITION=file.put(xyz,bounds=True),NORMAL=file.put(norm),
               JOINTS_0=file.put(np.tile([file.joints.index(k),0,0,0],(len(xyz),1)),5123),
               WEIGHTS_0=file.put(np.tile([1,0,0,0],(len(xyz),1))))
    pr.update(attributes=attrs,indices=file.put(idx,5125))

def extend(file,anchor,name,offsets,side):
    idx=len(file.nodes)
    file.nodes[anchor].setdefault('children',[]).append(idx)
    file.nodes.append(dict(name=name,translation=offsets[0].tolist()))
    file.lut[name]=idx
    file.joints.append(idx)
    for anim in file.doc['animations']:
        ch=anim['channels'];sam=anim['samplers']
        deploy=anim['name']=='CoreDeploy'
        one=next(s['input'] for s in sam if file.doc['accessors'][s['input']]['count']==(205 if deploy else 1))
        ch.append(dict(sampler=len(sam),target=dict(node=idx,path='translation')))
        sam.append(dict(input=one,output=file.put(offsets if deploy else offsets[:1]),interpolation='LINEAR'))
    side['tracks'].append(dict(bone=name,rotation=False,data=(offsets*[-1,1,1]).round(9).ravel().tolist()))

def arc(x,z,w,d):
    # Sample the contact face along the rolling direction at <= 2 mm spacing.
    xx=np.unique(np.r_[np.linspace(x-w,x+w,1+int(np.ceil(2*w/2))),np.arange(np.ceil(x-w),x+w,2)])
    if x-w<0<x+w:xx=np.unique(np.r_[xx,0])
    v=[];f=[]
    y=174.7-np.sqrt(RAD*RAD-xx*xx)
    for i,(u,h) in enumerate(zip(xx,y)):
        for v0 in (z-d,z+d):
            v.extend([[u,h,v0],[u,h+2.1,v0]])
        if i:
            for j,k in [(0,1),(1,3),(3,2),(2,0)]:
                a=4*(i-1)+j;b=4*(i-1)+k
                f.extend([[a,b,b+4],[a,b+4,a+4]])
    a=4*(len(xx)-1)
    f.extend([[0,3,1],[0,2,3],[a,a+1,a+3],[a,a+3,a+2]])
    m=tm.Trimesh(v,f)
    if m.volume<0:m.invert()
    assert m.is_volume
    return np.asarray(m.vertices),np.asarray(m.faces)

def assemble(n,a,panel,bind,file,side):
    home=panel['bone'];anchor=a.nodes[home]['name']
    base=rigid(panel['v']*1000,np.linalg.inv(bind))
    block=solid(base,panel['f'])
    # Seat the stacked leaves as well as the shoe above the waist opening.
    depth=base[:,1].min()+.32-SETBACK[n]+(6.15 if n=='30' else 0)
    mat=file.get(file.skin['inverseBindMatrices'])
    extra=[]
    # 30 needs a longer column between the two inboard knee assemblies.
    stages=math.ceil(depth/6.65)
    f=np.minimum(np.arange(205),np.arange(204,-1,-1))
    rise=curve(f/(14 if n in ('11','273') else 8))
    if n=='30':rise=curve((f-5)/8)
    spec=[]
    for i,(x,z,w,d) in enumerate(POSITIONS[n]):
        label='Runner'+str(i)
        v,faces=arc(x,z,w,d)
        v[:,1]+=SETBACK[n]
        mount=29 if n=='27' and i else x
        y0=174.7-math.sqrt(RAD*RAD-mount*mount)+2.1+SETBACK[n]
        h=y0+depth
        # Open a shallow seat and a straight through bore for the nested tubes.
        block=block-box([x-w-.24,-1,z-d-.18],[x+w+.24,v[:,1].max()+depth+.22,z+d+.18])
        centre=x
        x=mount
        outer=d-.1
        block=block-box([x-outer+.045,-1,z-outer+.045],[x+outer-.045,h+9.9,z+outer-.045])
        for k in range(stages+1):
            key=label+'Slide'+str(k)
            if k==stages:
                key=anchor
            else:
                delta=rise*depth*(1-k/stages)
                offsets=delta[:,None]*(a.ibm[home]@bind)[:3,1]/1000
                extend(file,home,key,offsets.astype('<f4'),side)
                extra.append(mat[file.joints.index(home)])
            if k==0:
                newpart(file,label+' Shoe',key,'v2_joint',rigid(v,bind),faces)
                if n=='30':apron(i,a,file,side,mat,extra,home,key,bind,rise,depth)
            # Thin bronze intermediate sleeves, with clearance between moving faces.
            r=outer-(stages-k)*.28
            y=y0+depth*k/stages+(.72 if k else -.14)
            tube=box([x-r,y,z-r],[x+r,y+8.2,z+r])
            if k:
                q=r-.19
                tube=tube-box([x-q,y-1,z-q],[x+q,y+9,z+q])
            if k==stages:
                block=block+tube
                continue
            t,g=triangles(tube)
            newpart(file,label+' Tube '+str(k),key,'v2_brass' if k%2 else 'v2_steel',rigid(t,bind),g)
        spec.append(dict(centre=centre,offset=z,halfLength=w,halfWidth=d,stages=stages,travel=depth,post=mount))
    file.skin['inverseBindMatrices']=file.put(np.vstack([mat]+extra))
    v,g=triangles(block)
    change(file,panel,rigid(v,bind),g)
    return spec

def create(n,paint=None,folder=OUT/'Models'):
    a,panel,bind=datum(n)
    file=File(a.src)
    dst=path(n,folder)
    dst.parent.mkdir(parents=True,exist_ok=True)
    def sidecar(key):
        return dst.parent/('7274IS'+n+'-'+key+'.json')
    def save(k,data):sidecar(k).write_text(json.dumps(data,separators=(',',':'))+'\n')
    motion=json.loads(next(a.src.parent.glob('*-motion.json')).read_bytes())
    parts=assemble(n,a,panel,bind,file,motion)
    notes=paint(a,n,file) if paint else {}
    file.write(dst)
    m=Rig(dst)
    # Settle into the original deployment clock without a second hop at F4-F10.
    clip=next(t for t in file.doc['animations'] if t['name']=='CoreDeploy')
    root=next(q for q in clip['channels'] if q['target']==dict(node=m.root,path='translation'))
    rs=clip['samplers'][root['sampler']]
    raw=file.get(rs['output'])
    f=np.arange(17)
    lo=m.floor(m.skin({k:v[:17] for k,v in m.raw.items()}))
    y=lo[0]
    target=y+(16-y)*curve(f/16) if n in ('27','280') else .025+(y-.025)*curve((15-f)/14)
    dy=target-lo
    dy[-1]=0
    if n not in ('27','280'):
        fine=m.floor(m.skin(m.interpolate(1+np.arange(16*64+1)/64)))
        lifted=fine+np.interp(np.arange(len(fine))/64,f,dy)
        fix=np.maximum(0,.002-lifted[:-1].reshape(16,64).min(1))
        dy[1:-1]+=np.maximum(fix[1:],fix[:-1])
    raw[1:16,1]+=dy[1:16]/1000
    raw[-16:-1]=raw[1:16][::-1]
    rs['output']=file.put(raw)
    tr=next(t for t in motion['tracks'] if t['bone']=='hips' and not t['rotation'])
    tr['data']=(raw*[-1,1,1]).round(9).ravel().tolist()
    offsets=-curve(np.arange(13)/12)*y
    rest=next(t for t in file.doc['animations'] if t['name']=='CoreRest')
    ch=next(q for q in rest['channels'] if q['target']==dict(node=m.root,path='translation'))
    s=rest['samplers'][ch['sampler']]
    x=file.get(s['output'])
    x[:,1]=x[0,1]+offsets/1000
    s['output']=file.put(x)
    file.write(dst)
    save('rest',dict(model='7274IS'+n,fps=24,offsetMm=offsets.round(7).tolist()))
    save('motion',motion)
    save('surface',dict(source=a.sha,trial=hashlib.sha256(dst.read_bytes()).hexdigest(),shoes=parts,trim=notes))
    print(n,'floor',round(y,4),'parts',len(m.parts),'joints',len(m.joints),'triangles',sum(len(p['f']) for p in m.parts),flush=True)
if __name__=='__main__':
    for n in sys.argv[1:] or IDS:create(n,folder=ROOT/'.cache/normal-surface/draft')

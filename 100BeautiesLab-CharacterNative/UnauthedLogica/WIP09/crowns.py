"""Flush branded facets. Split surfaces once in posed coordinates, preserving the donor rigid binding."""
import sys,hashlib,shutil,struct,json,re
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).parent/'_lib'))
import shapely as sh
from shapely import affinity
from source_parts import SourceParts
ROOT=Path(__file__).resolve().parent
MARK="LTI_"
maker=SourceParts('7274-brand-maker-logo.glb')
numerals=SourceParts('7274-brand-numerals-penchant.glb')
models=SourceParts('7274-brand-modelnumbers-penchant.glb')
def model_id(num,armed):
    name='Model'+('RU' if armed and num in ('181','182') else '')+num
    return next(j['mesh'] for j in models.doc['nodes'] if j['name']==name)
def shoulder(num,armed,variant):
    if armed:
        if num!='182':return None
        k,x,y,w='left mantle',293,982,94
    elif variant:k,x,y,w='Arm181.L.pauldron 0',166,-30.5,68
    else:
        k,x,y,w={
            '182':('pod',158,0,75),'181':('cap',142,0,66),'00':('petal0',164,0,62),
            '05':('cap',159,0,64),'06':('fin5',202,0,71),'07':('cap',177,0,70),
            '11':('facet cap',154,2,62),'14':('cap step',151,0,61),'20':('cap',166,0,64),
            '27':('cap',166,0,64),'30':('facet cap',157,2,62),'112':('facet cap',157,2,59),
            '273':('cap',174,0,68)}[num]
        k='V2_L '+k
    glyph=face(models,model_id(num,armed))
    l,b,r,t=glyph.bounds
    size=w/(r-l)
    g=affinity.affine_transform(glyph,[size,0,0,size,x-(l+r)/2*size,y-(b+t)/2*size])
    if not armed and not variant:g=affinity.rotate(g,90,origin=(x,y))
    return k,g
def face(src,idx):
    v,f=src.part(src.doc['meshes'][idx]['primitives'][0])
    t=v[f]*1000
    front=t[t[:,:,2].min(1)>t[:,:,2].max()-.01,:,:2]
    path=sh.union_all(sh.polygons(front))
    assert not path.is_empty
    return path
def badge(num):
    logo=face(maker,0)
    index=next(n['mesh'] for n in numerals.doc['nodes'] if n['name']=='Brand'+num)
    glyph=face(numerals,index)
    def place(g,x,y,h,maxw=None):
        l,b,r,t=g.bounds
        ratio=min(h/(t-b),maxw/(r-l) if maxw else 1000.)
        return affinity.affine_transform(g,[ratio,0.,0.,ratio,x-(l+r)/2*ratio,y-(t+b)/2*ratio])
    def row(x,y,h,w):
        a=place(logo,0,0,h);b=place(glyph,0,0,h*.78)
        wa=a.bounds[2]*2;wb=b.bounds[2]*2
        gap=h*.23
        scale=min(1,w/(wa+wb+gap))
        return sh.union_all([place(logo,x-(wb+gap)*scale/2,y,h*scale),place(glyph,x+(wa+gap)*scale/2,y,h*.78*scale)])
    # X right, positive Y away from the front. The large duplicate is projected on the CLOSED leaves.
    special=num=='181'
    core=sh.union_all([place(logo,0,55,108 if special else 120),place(glyph,0,-51,74 if special else 79,138 if special else 184)])
    if num=='181':head={'V2_helmet A':row(0,-36,33,95)}
    elif num=='182':head={'V2_brow':row(0,-61,34,98)}
    elif num=='14':head={'V2_helmet':row(0,5,32,77)}
    else:
        y=-17 if num=='05' else -8 if num in ('11','30') else 7
        prefix='V2_octagon helmet' if num=='30' else 'V2_helmet'
        head={prefix+' A':place(logo,-24,y,32 if num=='05' else 35),
              prefix+' B':place(glyph,25,y,25 if num=='05' else 28,40)}
    # External armor is outside LTI jurisdiction. Only the removable original core retains its own maker.
    if num=='182':armor={'Twin hood1':place(glyph,108,86,65,121)}
    elif num=='05':armor={'Top bar':place(glyph,0,0,35,155)}
    elif num in ('11','14','181','30'):armor={'Helmet':place(glyph,0,0,68,139)}
    else:armor={'Helmet':place(glyph,0,49,56,134)}
    return core,head,armor
D=np.array([[1.,0,0],[0,0,-1.],[0,1.,0]])
def open_model(path):
    s=SourceParts.__new__(SourceParts)
    s.raw=path.read_bytes()
    n=struct.unpack_from('<I',s.raw,12)[0]
    s.doc=json.loads(s.raw[20:20+n]);s.start=28+n
    s.nodes={j['name']:j for j in s.doc['nodes'] if 'mesh' in j}
    return s
def posed(src,frame):
    d=src.doc
    def get(i):
        a=d["accessors"][i];v=d["bufferViews"][a['bufferView']]
        assert 'byteStride' not in v
        return np.frombuffer(src.raw,{5121:'u1',5123:'<u2',5126:'<f4'}[a['componentType']],a["count"]*{'MAT4':16,'VEC3':3,'VEC4':4}[a['type']],src.start+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1)
    parents={child:i for i,n in enumerate(d['nodes']) for child in n.get('children',[])}
    motion={}
    anim=d['animations'][0]
    for ch in anim['channels']:
        target=ch['target']
        motion[target['node'],target['path']]=get(anim['samplers'][ch['sampler']]['output'])[frame-1]
    xf={}
    def pose(i):
        if i not in xf:
            n=d['nodes'][i]
            mat=np.eye(4)
            mat[:3,:3]=Rotation.from_quat(motion.get((i,'rotation'),n.get('rotation',[0,0,0,1]))).as_matrix()
            mat[:3,3]=motion.get((i,'translation'),n.get('translation',[0,0,0]))
            xf[i]=pose(parents[i])@mat if i in parents else mat
        return xf[i]
    skin=d['skins'][0]
    m=[pose(i)@a.reshape(4,4).T for i,a in zip(skin['joints'],get(skin['inverseBindMatrices']))]
    result={}
    for name,n in src.nodes.items():
        p=d['meshes'][n['mesh']]['primitives'][0]
        j,=np.unique(get(p['attributes']['JOINTS_0'])[:,0])
        result[name]=(int(j),m[j])
    return result
def vworld(p,m):return (p@m[:3,:3].T+m[:3,3])@D.T*1000
def packed(p,m):return ((p@D)*.001-m[:3,3])@np.linalg.inv(m[:3,:3]).T
def split(t,layout,mask):
    """Retriangulate only touched faces. Preserve original triangles, cut-outs and open panel gaps."""
    x=t[:,:,:2]
    a=x[:,1]-x[:,0];b=x[:,2]-x[:,0]
    det=a[:,0]*b[:,1]-a[:,1]*b[:,0]
    sel=np.where(mask & (det>.00001))[0]
    if len(sel)==0:return None
    polys=sh.polygons(x[sel])
    sh.prepare(layout)
    candidates=sh.intersects(layout,polys)
    ix=sel[candidates];polys=polys[candidates]
    if not len(ix):return None
    def tris(shapes):
        children,origin=sh.get_parts(shapes,return_index=True)
        pieces,which=sh.get_parts(sh.constrained_delaunay_triangles(children),return_index=True)
        if not len(pieces):return np.empty((0,3,3))
        good=sh.area(pieces)>1e-8
        tri=sh.get_coordinates(pieces[good]).reshape(-1,4,2)[:,:3]
        ids=ix[origin[which[good]]]
        p=t[ids]
        # Barycentric coordinates in the camera's orthographic top plane.
        uv=(tri-p[:,:1,:2])@np.linalg.inv(p[:,1:,:2]-p[:,:1,:2])
        out=p[:,:1]+uv@(p[:,1:]-p[:,:1])
        flip=sh.is_ccw(sh.get_exterior_ring(pieces[good]))
        out[~flip]=out[~flip,::-1,:]
        return out
    marked=tris(sh.intersection(polys,layout))
    if not len(marked):return None
    kept=tris(sh.difference(polys,layout))
    def area(p):return np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1).sum()/2
    error=area(kept)+area(marked)-area(t[ix])
    assert abs(error)<.003,(len(ix),error)
    return np.concatenate((np.delete(t,ix,0),kept)),marked
def data(src,k):
    n=src.nodes[k]
    return src.part(src.doc['meshes'][n['mesh']]['primitives'][0])
def process(folder,normal=None):
    num=folder.name.split('-')[0][6:]
    armored=normal is not None
    path=folder/(folder.name+'-WIP.vrm')
    src=open_model(path)
    core,head,armor=badge(num)
    p0=posed(src,1)
    p1=posed(src,88)
    out={}
    def include(k,parts,m):
        def rest(t):
            flat=packed(t.reshape(-1,3),m)
            return flat.reshape(-1,3,3)
        out[k]=tuple(rest(t) for t in parts)
    if armored:
        ref=normal[0];orig=normal[1]
        z=json.loads((folder/'audit.json').read_text(encoding='utf-8'))['center_mm'][2]-174.7
        for k,(kept,mark) in ref.items():
            key='Core_'+k
            m=p0[key][1]
            include(key,[vworld(t,orig[k][1])+[0,0,z] for t in (kept,mark)],m)
    areas={}
    for k in src.nodes:
        crown=k in (armor if armored else head)
        shutter=not armored and re.match(r'^(Lmantle|[LR]belt)[0-5]( pole| seam)?$',k)
        if not (crown or shutter):continue
        v,f=data(src,k)
        j,m=(p0 if shutter else p1)[k]
        w=vworld(v,m);t=w[f]
        cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        uz=cross[:,2]/np.maximum(np.linalg.norm(cross,axis=1),1e-18)
        if shutter:
            mark=core
            mask=(uz>.32)&(t[:,:,2].mean(1)>232)
        else:
            mark=(armor if armored else head)[k]
            mask=(uz>.52)&(t[:,:,2].mean(1)>w[:,2].max()-(32 if not armored and num=='14' else 14 if num=='182' else 2.5))
        result=split(t,mark,mask)
        if result is None:continue
        include(k,result,m)
        ink=result[1]
        areas[k]=round(float(np.cross(ink[:,1]-ink[:,0],ink[:,2]-ink[:,0])[:,2].sum()/2),2)
    sums=[]
    for plan in [armor] if armored else [head,{'core':core}]:
        actual=sum(val for k,val in areas.items() if (k in plan if 'core' not in plan else k not in head))
        sums.append(round(actual/sum(g.area for g in plan.values()),4))
    side=shoulder(num,armored,'ArmStudy' in folder.parts)
    if side:
        k,layout=side
        m=p1[k][1];v,f=data(src,k)
        t=vworld(v,m)[f]
        if armored:t=t[:,:,[0,2,1]]*[1,1,-1]
        u=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        nz=u[:,2]/np.maximum(1e-12,np.linalg.norm(u,axis=1))
        mask=(nz>.42)&(t[:,:,2].mean(1)>t[:,:,2].max()-(.01 if armored else 11 if k.startswith("Arm181.") else 37))
        result=split(t,layout,mask)
        assert result is not None,(num,k)
        ink=result[1]
        coverage=np.cross(ink[:,1]-ink[:,0],ink[:,2]-ink[:,0])[:,2].sum()/2/layout.area
        print('ID',folder.name,k,round(coverage,5),flush=True)
        assert .995<coverage<1.005,(num,k,coverage)
        if armored:result=[v[:,:,[0,2,1]]*[1,-1,1] for v in result]
        include(k,result,m)
    print(folder.name,sums,areas,flush=True)
    return out,p0,sums
if __name__=='__main__':
    for n in sys.argv[1:]:
        f=Path('series09')/('7274IS'+n)
        z=process(f)
        process(f.parent/'Armored'/(f.name+'-Armored'),z)

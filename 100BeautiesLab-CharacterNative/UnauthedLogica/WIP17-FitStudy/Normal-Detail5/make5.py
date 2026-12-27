"""Machined shoe, service panels and finish. The old configuration is read only."""
from common5 import *
import re
from inlay import Plate, seal, brass, steel, shadow, nickel, white, rim, N, scale, png, uv_accessor

old_arc=skids.arc
def grooved(x,z,w,d):
    v,f=old_arc(x,z,w,d)
    if d<1: return v,f   # 30's sliding tongues keep their working section.
    # Cut only the middle of the load face. Leave the two arcs at their old radii.
    # Ordered rim of the section, viewed along the length of the shoe.
    profile=np.array([[-d,0],[-.46*d,0],[-.29*d,.39],[.29*d,.39],[.46*d,0],[d,0],[d,2.1],[-d,2.1]])
    verts=[]; faces=[]
    for i,(u,h,_) in enumerate(v[::4]):
        for dz,dh in profile:verts.append((u,h+dh,z+dz))
        if i:
            for j in range(8):
                a=8*(i-1)+j;b=8*(i-1)+(j+1)%8
                faces.extend([(a,b,b+8),(a,b+8,a+8)])
    for a,b,c in [(0,1,7),(1,2,7),(2,3,7),(7,3,6),(3,4,6),(4,5,6)]:
        j=len(verts)-8
        faces.extend([(c,b,a),(j+a,j+b,j+c)])
    mesh=skids.tm.Trimesh(verts,faces,process=False)
    if mesh.volume<0:mesh.invert()
    assert mesh.is_volume and mesh.is_watertight
    return np.array(verts),np.array(mesh.faces)

def finish5(a,n,file):
    notes=inlay.paint(a,n,file)
    # Shin access covers. Pin, joint gap and rivets read from the same armature.
    tile=np.zeros((2*N,2*N,6),np.uint8)
    tile[:]=inlay.finish(white)
    p=Plate(tile[:N,:N])
    for w,h,c in [(35,100,nickel),(32,97,seal),(29,94,rim),(27,91,white)]:
        p.rect(0,0,w,h,8,c,.075)
    for y in (-38,38):
        p.bolt(.075*y,y)
    for r,c in [(10,seal),(8.8,steel),(7.2,shadow),(6.3,brass),(4.7,rim),(3,seal)]:
        p.disc(1.45,19,r,c,16 if r>5 else 6)
    p.rect(0,0,20,2.2,.6,nickel,.075)
    # Existing logical grouping is repeated only at the fixed service access.
    if n=='30':
        for j in range(8):
            x=7.7*np.cos(j*np.pi/4)-1.3;y=7.7*np.sin(j*np.pi/4)-17
            p.disc(x,y,1.7,steel,8)
        p.disc(-1.3,-17,3.3,seal);p.disc(-1.3,-17,1.65,brass)
    else:
        for i in range(4 if n=='273' else 3):
            count=2 if n=='273' else 3
            y=-9-i*(5.8 if n=='273' else 8)
            for k in range(count):
                x=.075*y+(k-(count-1)*.5)*18/count
                p.rect(x,y,16/count,3.6,.75,seal,.075)
                p.rect(x,y+.35,12/count,1.1,.3,brass if n=='280' and i==1 else rim,.075)
    # The centre groove is recessed metal, not a new light or a logo.
    p=Plate(tile[:N,N:],steel)
    p.rect(0,0,191,48,4,shadow)
    p.rect(0,0,188,40,3,seal)
    for s in [-1,1]:
        p.rect(0,s*31,194,14,3,nickel)
        p.rect(0,s*31,194,10,2,rim)
        p.rect(76*s,0,7,26,1.6,brass)
        for k in range(3):p.rect((54+k*5)*s,0,2.1,18-3*k,.5,steel)
        p.disc(32*s,0,5.5,steel,12);p.disc(32*s,0,3,shadow,6)
    # Existing atlas sampler and non-emissive PBR layout.
    doc=file.doc
    indexes=[]
    for label,buffer in [('Bearing paint',tile[:,:,:3]),('Bearing metal',tile[:,:,3:])]:
        blob=png(np.ascontiguousarray(buffer))
        file.bin.extend(bytes(-len(file.bin)%4))
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(file.bin),byteLength=len(blob)))
        file.bin.extend(blob)
        doc['images'].append(dict(name=label,mimeType='image/png',bufferView=len(doc['bufferViews'])-1))
        doc['textures'].append(dict(source=len(doc['images'])-1,sampler=len(doc['samplers'])-1))
        indexes.append(dict(index=len(doc['textures'])-1))
    mat=len(doc['materials'])
    doc['materials'].append(dict(name='Service and skid '+n,doubleSided=True,
        pbrMetallicRoughness=dict(baseColorTexture=indexes[0],metallicRoughnessTexture=indexes[1],
            metallicFactor=1.,roughnessFactor=1.)))
    def apply(node,uv,kind):
        pr,=doc['meshes'][node['mesh']]['primitives']
        assert len(uv)==doc['accessors'][pr['attributes']['POSITION']]['count']
        pr['attributes']['TEXCOORD_0']=uv_accessor(file,uv/(2*N))
        pr['material']=mat
        notes[node['name']]=kind
    nodes={v['name']:v for v in file.nodes if 'mesh' in v}
    # UV basis in the deployed pose. Keep the far side white and leave existing trim alone.
    for part,(v,_,_) in zip(a.parts,a.pose(88)):
        if not re.search(r' shin armour G\d+$',part['name']):continue
        assert a.d['materials'][part['mat']]['name']=='v2_ivory'
        lo=v.min(0);hi=v.max(0)
        center=(lo+hi)/2; q=v-center
        sign=1 if center[0]>=0 else -1
        # The foremost tripod leg gets a side access rather than a second frontal indicator.
        depth=sign*q[:,0]
        u=q[:,2]*sign
        angle=np.arctan2(u,depth)
        uv=np.c_[angle*47,-q[:,1]*129/(hi[1]-lo[1])]
        # Map both ends of the angular seam onto the same blank margin.
        uv[:,0]=np.where(abs(angle)>1.6,82,np.clip(uv[:,0],-82,82))
        # Do not interpolate across a wrap on a back-facing triangle.
        node=nodes[part['name']]
        pr,=doc['meshes'][node['mesh']]['primitives']
        mirror=depth<0
        uv[mirror,1]=88
        uv[mirror,0]=np.where(u[mirror]<0,-86,86)
        apply(node,np.clip(uv*scale+N*.5,12,N-12),'shin')
    anchor=next(p['bone'] for p in a.parts if p['name'].startswith('Armour pelvis G'))
    inv=a.skin({k:v[:1] for k,v in a.raw.items()})[anchor][0]
    direction=np.array([np.sin(ANGLES[n]),0,np.cos(ANGLES[n])])
    for i,(x,z,w,d) in enumerate(skids.POSITIONS[n]):
        node=nodes[f'Runner{i} Shoe']
        pr,=doc['meshes'][node['mesh']]['primitives']
        xyz=rigid(file.get(pr['attributes']['POSITION'])*1000,inv)
        u=(xyz@direction-x)/w
        h=(xyz@np.cross(direction,[0,1,0])-z)/d
        apply(node,np.c_[u*93,h*41]*scale+np.array([1.5*N,.5*N]),'skid')
    return notes

def make(n):
    if n=='280':hover()
    skids.datum=datum
    skids.arc=grooved
    skids.create(n,finish5,MODELS)
    m=Rig(path(n,MODELS))
    v=m.hull(m.skin({k:p[:1] for k,p in m.raw.items()}),0)-C
    np.save(BUILD/f'detail{n}.npy',v)
    print(n,'built',m.sha[:12],flush=True)
if __name__=='__main__':
    for n in sys.argv[1:] or IDS:make(n)

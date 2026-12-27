"""Build a procedural two-map PBR atlas in VRM space, without copying external artwork."""
from skids import *
import re,struct,zlib

# Linear RGB, roughness, metallic. The base finish follows the original coating.
white=(.815686,.776471,.670588,.55,.03)
shadow=(.034,.043,.058,.57,.27)
seal=(.076,.092,.12,.59,.18)
steel=(.27,.32,.385,.36,.56)
rim=(.48,.53,.57,.34,.4)
nickel=(.535,.525,.49,.48,.24)
brass=(.58,.305,.068,.4,.48)
scale=5
N=1024

def png(rgb):
    def chunk(tag,b):
        return struct.pack('>I',len(b))+tag+b+struct.pack('>I',zlib.crc32(tag+b))
    raw=b''.join(b'\0'+r.tobytes() for r in rgb)
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',2*N,2*N,8,2,0,0,0))+
            chunk(b'IDAT',zlib.compress(raw,5))+chunk(b'IEND',b''))

def finish(color):
    c=np.array(color)
    return np.rint(255*np.r_[1.055*c[:3]**(1/2.4)-.055,1.,c[3:]]).astype('u1')

class Plate:
    def __init__(self,pixels,base=white):
        self.data=pixels
        self.data[:]=finish(base)
    def shape(self,verts,color):
        v=np.asarray(verts)*[scale,-scale]+N/2
        lo=np.maximum(0,v.min(0).astype(int)-1)
        hi=np.minimum(N,v.max(0).astype(int)+2)
        y,x=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]]+.5
        edges=np.roll(v,-1,axis=0)-v
        gap=np.full_like(x,np.inf)
        sign=np.sign(sum(v[:,0]*edges[:,1]-v[:,1]*edges[:,0]))
        for (a,b),(u,w) in zip(v,edges):
            gap=np.minimum(gap,sign*((y-b)*u-(x-a)*w)/np.hypot(u,w))
        target=self.data[lo[1]:hi[1],lo[0]:hi[0]]
        alpha=np.clip(gap+.5,0,1)[...,None]
        target[:]=np.rint(alpha*finish(color)+(1-alpha)*target)
    def rect(self,x,y,w,h,b,col,lean=0):
        b=min(b,w*.49,h*.49)
        a=w/2; c=h/2
        self.shape([(x+i+j*lean,y+j) for i,j in [(-a,-c+b),(-a+b,-c),(a-b,-c),(a,-c+b),
                                                   (a,c-b),(a-b,c),(-a+b,c),(-a,c-b)]],col)
    def disc(self,x,y,r,color,k=16):
        t=(np.arange(k)+.5)*2*np.pi/k
        self.shape(np.c_[x+r*np.cos(t),y+r*np.sin(t)],color)
    def bolt(self,x,y):
        self.disc(x,y,2.15,seal,8)
        self.disc(x,y,1.45,rim,8)
        self.disc(x,y,.86,shadow,6)

def atlas(n):
    data=np.empty((N*2,N*2,6),np.uint8)
    # Front is positive u. Mirror the side panel on the other shoulder.
    a=Plate(data[:N,:N])
    cut={'11':.23,'273':0.,'30':.38,'27':-.24,'280':.14}[n]
    for w,h,b,col in [(83,39,8,nickel),(81,37,7,seal),(78,34,6,rim),(76,32,5,white)]:
        a.rect(1,0,w,h,b,col,cut)
    for x in (-34,36):
        a.bolt(x,0)
    a.rect(1,0,60,24,4,steel,cut)
    a.rect(1,.6,58.4,22.5,3.5,shadow,cut)
    if n=='280':
        for x in (-17,1,19):
            for y in (-6,0,6):
                a.rect(x+y*cut,y,14,3.5,1,brass if y==0 else rim,cut)
    elif n in ('11','27'):
        for x in (-17,1,19):
            for k in (-1,0,1):
                a.rect(x+4.6*k,0,2.75,16-abs(k)*3,1,brass if k==0 else rim,cut)
            if n=='27':
                a.shape([(x-6,-7.5),(x,-10),(x+5,-7.5)],brass)
    else:
        for i in range(8):
            x=1+(i-3.5)*6.5+(-1 if i<4 else 1)
            h=9+2.4*min(i,7-i) if n=='30' else 15
            a.rect(x,0,3.6,h,.85,rim,cut)
            a.rect(x+cut*(h/2-1.5),h/2-1.5,3.6,3,.75,brass,cut)
    # Forearm inset. Leave the light bars and the input legend alone.
    b=Plate(data[:N,N:])
    for width,h,col in [(49,19,nickel),(47,17,seal),(44,14,rim),(43,12,steel)]:
        b.rect(0,0,width,h,4,col,-.32)
    for j in (-1,0,1):
        b.rect(-11+5*j,0,2.2,8,.5,shadow,-.32)
    b.rect(9,0,16,4,1,shadow,-.32)
    b.rect(10,.2,12,2,.4,brass,-.32)
    # The two helmet panels flank the original brand and number.
    c=Plate(data[N:,:N])
    for w,h,col in [(15.2,91,nickel),(13.6,89,seal),(11.2,86,white)]:
        c.rect(0,0,w,h,5,col,.045)
    c.rect(-1,-11,6.4,53,2.4,steel,.045)
    c.rect(-.8,-11,3.6,49,1.4,seal,.045)
    for v in [21,27,33]:
        c.rect(1.4,v,7,3.2,.7,brass if v==21 else steel)
    # Keyed elbow journal end, contained inside the original 25 mm disc.
    d=Plate(data[N:,N:],steel)
    for radius,color,sides in [(11.35,seal,32),(10.6,rim,32),(9.45,shadow,32),(8.15,brass,16),
                               (7.0,steel,16),(5.1,rim,6),(3.7,seal,6),(2.5,steel,6)]:
        d.disc(0,0,radius,color,sides)
    d.rect(0,8,1.8,4.5,.4,shadow)
    return [png(np.ascontiguousarray(rgb)) for rgb in (data[:,:,:3],data[:,:,3:])]

def uv_accessor(file,uv):
    # packet.File handles scalar, VEC3, VEC4 and matrix arrays.
    i=file.put(uv.ravel())
    file.doc['accessors'][i].update(type='VEC2',count=len(uv))
    return i

def paint(a,n,file):
    doc=file.doc
    maps=[]
    sam=doc.setdefault('samplers',[])
    sam.append(dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071))
    for name,rgb in zip(('Surface finish','Surface metal'),atlas(n)):
        file.bin.extend(bytes(-len(file.bin)%4))
        views=doc['bufferViews']
        views.append(dict(buffer=0,byteOffset=len(file.bin),byteLength=len(rgb)))
        file.bin.extend(rgb)
        img=doc.setdefault('images',[])
        img.append(dict(name=name,mimeType='image/png',bufferView=len(views)-1))
        tex=doc.setdefault('textures',[])
        tex.append(dict(source=len(img)-1,sampler=len(sam)-1))
        maps.append(dict(index=len(tex)-1))
    index=len(doc['materials'])
    doc['materials'].append(dict(name='Inset metal '+n,doubleSided=True,
        pbrMetallicRoughness=dict(baseColorTexture=maps[0],metallicRoughnessTexture=maps[1],
                                  metallicFactor=1.,roughnessFactor=1.)))
    nodes={m['name']:m for m in file.nodes if 'mesh' in m}
    notes={}
    for p,(v,_,_) in zip(a.parts,a.pose(1)):
        x,y,z=v.T
        name=p['name']
        if re.fullmatch(r'Armour [LR] (facet )?cap G[0-9]+',name):
            tile=0;u=z;h=y-219
        elif re.fullmatch(r'Armour [LR] forearm G[0-9]+',name):
            tile=1;u=z-11;h=y-130
        elif re.fullmatch(r'V2_(octagon )?helmet [AB]',name):
            tile=2;h=z+1
            u=np.rad2deg(np.arctan2(abs(x),y-174.7))*2.95-67.0
        elif re.fullmatch(r'V2_[LR] elbow cap',name):
            tile=3
            u=z-(z.min()+z.max())*.5;h=y-(y.min()+y.max())*.5
        else:continue
        uv=np.clip(np.c_[u,-h]*scale+N/2,12,N-12)
        uv=(uv+np.array([tile%2,tile//2])*N)/(2*N)
        pr,=doc['meshes'][nodes[name]['mesh']]['primitives']
        assert len(uv)==doc['accessors'][pr['attributes']['POSITION']]['count']
        pr['attributes']['TEXCOORD_0']=uv_accessor(file,uv)
        pr['material']=index
        notes[name]=tile
    assert sorted(notes.values())==[0,0,1,1,2,2,3,3],notes
    return notes

if __name__=='__main__':
    for n in sys.argv[1:] or IDS:create(n,paint)

"""Fine time samples of the four cleared pairs and GPU sections in the lid frames."""
from seat import *
from form import LIDS
import struct,zlib
import fcl

def track(u,k,times):
    bar=rod(k.split()[-1][0],490)
    sk=u.r.skin(u.r.interpolate(times))
    def frame(key):
        m=sk[u.bone(key)]
        q=m@np.linalg.inv(m[0])
        q[:,:3,3]+=q[:,:3,:3]@C-C
        return q
    transform=np.linalg.inv(frame(k))@frame(bar)
    x,y=[fcl.CollisionObject(tm.collision.mesh_to_BVH(u.mesh(j))) for j in [bar,k]]
    dist=[]
    for M in transform:
        x.setTransform(fcl.Transform(M[:3,:3],M[:3,3]))
        dist.append(fcl.distance(x,y,fcl.DistanceRequest(),fcl.DistanceResult()))
    return dict(hits=int(np.count_nonzero(np.array(dist)<=0)),gap_mm=max(0.,min(dist)),frame=times[np.argmin(dist)])

# One pixel per 0.0625 mm. Parity of intersections along Y, at the actual mid-plane.
CS="""#version 430
layout(local_size_x=8,local_size_y=8) in;
layout(std430,binding=0) readonly buffer Triangles {vec4 a[];};
layout(rgba8,binding=0) writeonly uniform image2D outImage;
uniform int first,endFace;
uniform ivec2 offset;
uniform float plane;
bool insidePart(vec2 p,int lo,int hi){
    int hits=0;
    for(int i=lo;i<hi;i++){
        dvec3 c=dvec3(a[3*i].xyz), u=dvec3(a[3*i+1].xyz)-c,v=dvec3(a[3*i+2].xyz)-c;
        double det=u.x*v.z-u.z*v.x;
        if(abs(det)<1.e-9)continue;
        dvec2 q=dvec2(p)-c.xz;
        double b=(q.x*v.z-q.y*v.x)/det;
        double d=(u.x*q.y-u.z*q.x)/det;
        if(b>=0. && d>=0. && b+d<=1. && c.y+b*u.y+d*v.y>plane)hits++;
    }
    return hits%2==1;
}
void main(){
    ivec2 id=ivec2(gl_GlobalInvocationID.xy);
    vec2 p=(vec2(id)+vec2(.5))/16.+vec2(99.,-83.);
    bool lid=insidePart(p,0,first),bar=insidePart(p,first,endFace);
    vec3 c=lid?(bar?vec3(246,57,64):vec3(36,105,134)):(bar?vec3(252,184,64):vec3(242,246,248));
    if(min(mod(p.x,5.),mod(p.y,5.))<.0625)c*=.89;
    if(id.x<2||id.y<2||id.x>=526||id.y>=670)c=vec3(250,250,250);
    imageStore(outImage,id+offset,vec4(c/255.,1.));
}"""
def sections(a,b):
    ctx=gpu()
    pr=ctx.compute_shader(CS)
    tex=ctx.texture((1056,1344),4,dtype='f1')
    tex.bind_to_image(0,read=False,write=True)
    for col,u in enumerate([a,b]):
        for row,(k,t) in enumerate([('Lid lid L0',10),('Lid lid L1',10.75)]):
            r=rod('L',490)
            M=u.relative(r,k)[np.searchsorted(T,t)]
            g=u.mesh(k)
            tri=np.concatenate([g.triangles,u.mesh(r).triangles@M[:3,:3].T+M[:3,3]])
            buf=ctx.buffer(np.c_[tri.reshape(-1,3),np.ones(3*len(tri))].astype('f4').tobytes())
            buf.bind_to_storage_buffer(0)
            pr['first'].value=len(g.faces);pr['endFace'].value=len(tri)
            pr['offset'].value=(col*528,row*672)
            pr['plane'].value=float(g.bounds[:,1].mean())
            pr.run(66,84);ctx.memory_barrier()
            buf.release()
    def chunk(tag,payload):
        return struct.pack('>I',len(payload))+tag+payload+struct.pack('>I',zlib.crc32(tag+payload))
    w,h=tex.size
    pixels=tex.read()
    rows=b''.join(b'\0'+pixels[i*w*4:(i+1)*w*4] for i in range(h))
    (OUT/'sections.png').write_bytes(b'\x89PNG\r\n\x1a\n'+
        chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b''))
    tex.release();pr.release();ctx.release()
if __name__=='__main__':
    a,b=unit(),unit(OUT)
    sections(a,b)
    times=np.arange(1.,205.01,1/32)
    assert len(times)==6529
    result={}
    for k in LIDS:
        result[k]=[track(u,k,times) for u in [a,b]]
        print(k,result[k],flush=True)
        assert result[k][0]['hits']>0 and result[k][1]['hits']==0
    log(OUT/'fine.json',dict(prior=HASH,sha=b.r.sha,samples=len(times),pairs=result))

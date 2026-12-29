"""Bake the existing plaque's ink to a flush shell material with a GPU target."""
import sys,ctypes
from pathlib import Path
sys.dont_write_bytecode=True
if sys.platform=='win32':
    assert ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
D=Path(__file__).resolve().parent
P4=D.parent/'Normal-72TS-Roundtrip-r04'
sys.path[:0]=[str(D),str(P4)]
import numpy as np, gpu, zlib, struct, json, hashlib
from gpu_extras.batch import batch_for_shader
import geometry as G
from mathutils import Matrix
# 148 mm square, +Y up. UV projection onto the cap in its closed position.
EXTENT=74
def png(p):
    def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data))
    h,w,c=p.shape
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+
        chunk(b'IDAT',zlib.compress(b''.join(b'\0'+row.tobytes() for row in p),1))+chunk(b'IEND',b''))
def stamp(k,shader,target,size):
    m=G.Model(k);m.pose(0);i=m.head_ids.index(m.p.mark[0])
    v,f,n=G.mesh(m,i);ink=v[f[-n:]][:,:,[0,2]]
    logo=ink[ink[:,:,0].max(1)<-28].copy()
    number=ink[(ink[:,:,0].min(1)>-28)&(ink[:,:,1].min(1)<0)].copy()
    assert len(logo)==672 and len(number)>100
    assert np.max(np.abs(logo[:,:,1]))<=19.0001
    logo=(logo+[48.,0.])*(54/38)+[0,11]
    number=number+[-18.,-24.]
    pts=np.concatenate((logo,number)).reshape(-1,2)
    assert np.linalg.norm(pts,axis=1).max()<62
    pos=np.column_stack((pts/EXTENT,np.zeros(len(pts)))).astype('f')
    batch=batch_for_shader(shader,'TRIS',{'pos':pos})
    with target.bind():
        fb=gpu.state.active_framebuffer_get()
        gpu.state.depth_test_set('NONE');gpu.state.blend_set('NONE')
        fb.clear(color=(1.,1.,1.,1.))
        with gpu.matrix.push_pop(),gpu.matrix.push_pop_projection():
            gpu.matrix.load_identity();gpu.matrix.load_projection_matrix(Matrix.Identity(4))
            shader.bind();shader.uniform_float('color',(.105,.153,.188,1.))
            batch.draw(shader)
        buf=fb.read_color(0,0,size,size,4,0,'UBYTE')
        arr=np.asarray(buf,dtype='uint8').reshape(size,size,4)
        rgb=np.ascontiguousarray(arr[::-1,:,:3])
    for a,b,dark in [(0,0,True),(0,.42,True),(0,.2,False),(0,-.2,False),(.173,.1,False),(-.173,.1,False),(.173,-.1,False),(-.173,-.1,False)]:
        row,col=((np.array([-(11+b*54),a*54])/EXTENT+1)*size/2).astype(int)
        assert (rgb[row,col,0]<128)==dark,(a,b,rgb[row,col])
    data=png(rgb)
    (cache/(k+'-stamp.png')).write_bytes(data)
    print(k,len(logo),len(number),size,len(data),hashlib.sha256(data).hexdigest()[:16],flush=True)
if __name__=='__main__':
    cache=Path(sys.argv[sys.argv.index('--')+1])
    gpu.init()
    print(gpu.platform.renderer_get(),flush=True)
    assert 'NVIDIA' in gpu.platform.renderer_get()
    size=1536
    shader=gpu.shader.from_builtin('UNIFORM_COLOR')
    target=gpu.types.GPUOffScreen(size,size)
    try:
        for k in G.TAGS:stamp(k,shader,target,size)
    finally:target.free()

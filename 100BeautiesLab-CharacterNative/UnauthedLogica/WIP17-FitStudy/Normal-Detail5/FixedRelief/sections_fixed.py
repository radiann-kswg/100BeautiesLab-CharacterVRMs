"""GPU sections of the exact tested solids in the struck part's F1 coordinates."""
from fixed import *
from routes import sweep,shoe
from detail import CS
import struct,zlib

def render(n):
    a=source(n);raw,_=reference(a)
    final=path(n,HERE/'Models').exists()
    if n=='11':
        k='Rail door post L';r='Shoe hinge arm L 383'
        new,_=sweep(a,r,k)
        axis=0
    else:
        label='caps' if n=='30' else read(HERE/(n+'-stress.json')).get('label','shoes')
        b=Source(n,HERE if final else CACHE/n/label)
        if n=='30':
            changes=read((HERE if final else CACHE/n/'caps')/'30-fit.json')['changes']
            k=next((key for key in changes if 'Cheek' in key),changes[0])
            s='L' if ' L' in k else 'R'
            r=rod(s,490);axis=1
        else:
            k=read((HERE if final else CACHE/n/label)/f'{n}-fit.json')['changes'][0]
            s=k[-2];r=rod(s,473);axis=2
        new=b.mesh(k)
    old=a.mesh(k)
    times=np.array(raw[r+' / '+k])
    options=[]
    for t in times[np.linspace(0,len(times)//2-1,9).astype(int)]:
        M=a.relative(r,k)[np.searchsorted(T,t)]
        bar=a.mesh(r).copy().apply_transform(M)
        contact=tm.boolean.intersection([bar,old])
        if contact.volume>0:options.append((contact.volume,t,contact.center_mass,bar))
    vol,t,origin,bar=max(options,key=lambda q:q[0])
    basis=np.eye(3)[[2,0,1] if axis==0 else ([0,1,2] if axis==1 else [0,2,1])]
    if origin[0]<0 and axis!=0:basis[0]*=-1
    basis[2]*=-1
    ctx=gpu()
    prog=ctx.compute_shader(CS.replace('99.,-83.','-16.5,-21.'))
    tex=ctx.texture((1056,672),4,dtype='f1')
    tex.bind_to_image(0,read=False,write=True)
    for i,m in enumerate([old,new]):
        tri=(np.concatenate([m.triangles,bar.triangles])-origin)@basis.T
        buf=ctx.buffer(np.c_[tri.reshape(-1,3),np.ones(3*len(tri))].astype('f4').tobytes())
        buf.bind_to_storage_buffer(0)
        prog['first'].value=len(m.faces);prog['endFace'].value=len(tri)
        prog['offset'].value=(528*i,0);prog['plane'].value=0.
        prog.run(66,84);ctx.memory_barrier()
        buf.release()
    w,h=tex.size;pixels=tex.read()
    def chunk(tag,v):return struct.pack('>I',len(v))+tag+v+struct.pack('>I',zlib.crc32(tag+v))
    lines=b''.join(b'\0'+pixels[i*w*4:(i+1)*w*4] for i in range(h))
    (HERE/f'{n}-section.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(lines))+chunk(b'IEND',b''))
    im=np.frombuffer(pixels,'u1').reshape(h,w,4)
    red=(im[:,:,0]>210)&(im[:,:,1]<90)
    record=dict(blue=k,yellow=r,frame=t,plane='XYZ'[axis],center_mm=origin.tolist(),trial_only=not final,
        intersection_px=[int(red[:,:528].sum()),int(red[:,528:].sum())],pixel_mm=.0625,device=ctx.info['GL_RENDERER'])
    log(HERE/f'{n}-section.json',record)
    print(record)
    tex.release();prog.release();ctx.release()
if __name__=='__main__':render(sys.argv[1])

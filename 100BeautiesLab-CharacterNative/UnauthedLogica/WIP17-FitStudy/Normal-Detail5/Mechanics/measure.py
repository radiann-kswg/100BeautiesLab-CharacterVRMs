"""Probe distinct rigid skins in glTF mm. Only F1..88 is required for mirrored trials."""
from pathlib import Path
import sys,os,time
WORK=Path(__file__).resolve().parent
sys.path.insert(0,str(WORK.parent))
from common5 import Rig,ROOT,MODELS,IDS,R,np,path,read,digest,curve,File,C
import json,fcl,moderngl
from collections import defaultdict,Counter
TMP=ROOT/'.cache/motion5'
def dump(file,o):
    file.parent.mkdir(exist_ok=True,parents=True)
    file.write_bytes((json.dumps(o,ensure_ascii=False,separators=(',',':'))+'\n').encode())
def spans(seq,hz):
    t=np.array(sorted(set(seq)))
    return [] if not len(t) else [[float(g[0]),float(g[-1])] for g in np.split(t,np.where(np.diff(t)>1.01/hz)[0]+1)]

class Parts:
    def __init__(self,m):
        self.m=m
        self.bones=np.array([p['bone'] for p in m.parts])
        self.names=[p['name'] for p in m.parts]
        self.bn=[m.nodes[j]['name'] for j in self.bones]
        lo,hi=(np.array([func(p['v'],axis=0)*1000 for p in m.parts]) for func in [np.min,np.max])
        self.mid=(lo+hi)/2;self.ext=(hi-lo)/2
        self.cache={}
        self.req=fcl.CollisionRequest(num_max_contacts=1,enable_contact=False)
    def object(self,i):
        if i not in self.cache:
            p=self.m.parts[i];v=p['v']*1000;f=p['f'].astype(np.int32)
            model=fcl.BVHModel();model.beginModel(len(f),len(v));model.addSubModel(v,f);model.endModel()
            self.cache[i]=fcl.CollisionObject(model)
        return self.cache[i]
    def pose(self,F):
        skin=self.m.skin(self.m.interpolate(F))
        mat=np.stack([skin[k] for k in sorted(skin)],axis=1)
        ix=np.searchsorted(sorted(skin),self.bones)
        t=mat[:,ix,:3]
        a=t[:,:,:3,:3]
        mid=(a@self.mid[None,:,:,None])[...,0]+t[:,:,:,3]
        ext=(np.abs(a)@self.ext[None,:,:,None])[...,0]
        return mat,ix,mid-ext,mid+ext
    def group(self,node):
        ids={node}
        for _ in range(len(self.m.joints)):
            new=ids|{i for i,v in self.m.parent.items() if v in ids}
            if new==ids:break
            ids=new
        return np.flatnonzero(np.isin(self.bones,list(ids)))
    def at(self,i,m):
        o=self.object(i);o.setTransform(fcl.Transform(m[:3,:3],m[:3,3]))
        return o

def survey(n,folder,dst,res=4,only=None,end=88):
    now=time.time()
    a=Rig(path(n,folder));p=Parts(a)
    ctx=moderngl.create_standalone_context(require=430)
    kernel=ctx.compute_shader("""#version 430
    layout(local_size_x=128) in;
    layout(std430,binding=0) readonly buffer Bounds { vec4 bounds[]; };
    layout(std430,binding=1) readonly buffer Pairs { ivec2 pairs[]; };
    layout(std430,binding=2) writeonly buffer Masks { uint mask[]; };
    uniform int count,parts,frames;
    void main(){
        int id=int(gl_GlobalInvocationID.x);
        if(id>=count) return;
        ivec2 p=pairs[id]; uint hit=0u;
        for(int f=0;f<frames;f++){
            int a=2*(f*parts+p.x),b=2*(f*parts+p.y);
            if(all(lessThanEqual(bounds[a].xyz,bounds[b+1].xyz)) &&
               all(lessThanEqual(bounds[b].xyz,bounds[a+1].xyz))) hit|=1u<<uint(f);
        }
        mask[id]=hit;
    }""")
    pairs=np.stack(np.nonzero(np.triu(p.bones[:,None]!=p.bones[None,:],1)),1).astype('i4')
    if only is not None:
        groups=np.zeros(len(p.bones),int)
        for group,name in enumerate(only,1):
            groups[p.group(a.ids[name])]=group
        pairs=pairs[groups[pairs[:,0]]!=groups[pairs[:,1]]]
    count=len(pairs);nn=len(p.bones)
    buffers=[ctx.buffer(reserve=32*nn*32),ctx.buffer(pairs.tobytes()),ctx.buffer(reserve=4*count)]
    for i,b in enumerate(buffers):b.bind_to_storage_buffer(i)
    kernel['parts']=nn; kernel['count']=count
    hits=defaultdict(list);checks=0
    F=1+np.arange((end-1)*res+1)/res
    fallback=0
    for k in range(0,len(F),32):
        t=F[k:k+32]
        if k%256==0:batch,ix,lower,upper=p.pose(F[k:k+256])
        sl=slice(k%256,k%256+len(t))
        mat,lo,hi=batch[sl],lower[sl],upper[sl]
        bounds=np.zeros((len(t),nn,2,4),'f4')
        bounds[:,:,0,:3]=lo-.001;bounds[:,:,1,:3]=hi+.001
        try:
            buffers[0].write(bounds.tobytes());kernel['frames']=len(t)
            kernel.run((count+127)//128);ctx.memory_barrier();ctx.finish()
            bits=np.frombuffer(buffers[2].read(),'<u4')
        except moderngl.Error:
            fallback+=len(t)
            bits=np.zeros(count,dtype='u4')
            for ti,x in enumerate(bounds[:,:,:,:3]):
                l,r=pairs.T
                ok=((x[l,0]<=x[r,1]) & (x[r,0]<=x[l,1])).all(1)
                bits[ok]|=1<<ti
        for j,f in enumerate(t):
            touched={}
            for slot in np.flatnonzero(bits&(1<<j)):
                i,l=pairs[slot]
                for z in (i,l):
                    if z not in touched:touched[z]=p.at(z,mat[j,ix[z]])
                checks+=1
                if fcl.collide(touched[i],touched[l],p.req,fcl.CollisionResult()):
                    hits[int(i),int(l)].append(f)
    for b in buffers:b.release()
    kernel.release()
    transient={key:v for key,v in hits.items() if v[0]>1 and v[-1]<end}
    data=dict(id=n,sha=a.sha,cpuFallbackFrames=fallback,device=ctx.info['GL_RENDERER'],pairs=count,checks=checks,steps=len(F),sub=res,
              transient=len(transient),detections=sum(map(len,transient.values())),names=p.names,bones=p.bn,
              hits=[[i,j,spans(v,res)] for (i,j),v in sorted(hits.items())])
    dump(dst/(n+'.json'),data)
    print(n,len(hits),len(transient),data['detections'],round(time.time()-now,1),flush=True)
    ctx.release()
if __name__=='__main__':
    for n in sys.argv[1:] or IDS:survey(n,MODELS,WORK/'Baseline')

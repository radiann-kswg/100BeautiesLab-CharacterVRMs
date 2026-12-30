"""72TS r07 transfer geometry on Blender OpenGL.

These kernels and dispatch helpers come from Core350-H-r01:
sweep.py (distances), assembly.py (positions), transfer.py (translation).
They only require the r07 reader, NumPy and Blender's gpu module.
"""
import numpy as np
import gpu

gpu.init()
dev=gpu.platform.renderer_get()
assert 'NVIDIA' in dev,dev
print('GPU',dev,flush=True)
def shader(code,items,size=64):
    s=gpu.types.GPUShaderCreateInfo()
    s.local_group_size(size)
    s.push_constant('INT','total')
    for i,(name,kind,wr) in enumerate(items):
        s.storage_buf(i,kind,name+'[]',qualifiers={'READ','WRITE'} if wr else {'READ'})
    s.compute_source(code)
    return gpu.shader.create_from_info(s)
def up(arr,kind='FLOAT'):
    a=np.ascontiguousarray(arr,{'UINT':np.uint32,'FLOAT':np.float32,'INT':np.int32}[kind]).ravel()
    return gpu.types.GPUStorageBuf(gpu.types.Buffer(kind,a.size,a))
def run(sh,t,**kw):
    sh.bind()
    for k,b in kw.items():sh.storage_block(k,b)
    sh.uniform_int('total',int(t))
    rows=(int(t)+32767)//32768
    gpu.compute.dispatch(sh,(int(t)+rows-1)//rows,rows,1)
def raw(x):return np.asarray(x.read(),dtype=np.uint8).ravel().copy()
distcode=r"""
float sq(vec3 v){return dot(v,v);}
float pointSeg(vec3 p, vec3 a, vec3 b){
    vec3 e=b-a;
    return sq(p-a-e*clamp(dot(p-a,e)/max(1e-22,sq(e)),0.,1.));
}
float edge(vec3 p,vec3 q,vec3 a,vec3 b) {
    vec3 u=q-p,v=b-a,w=p-a,z=cross(u,v);
    float l=sq(z);
    float r=min(min(pointSeg(p,a,b),pointSeg(q,a,b)),min(pointSeg(a,p,q),pointSeg(b,p,q)));
    if(l>1e-18){
        float s=dot(cross(v,w),z)/l;
        float t=dot(cross(u,w),z)/l;
        if(s>=0.&&s<=1.&&t>=0.&&t<=1.)r=min(r,sq(w+u*s-v*t));
    }
    return r;
}
bool inside(vec3 p,vec3 a,vec3 b,vec3 c,vec3 n) {
    return dot(cross(b-a,p-a),n)>=0. && dot(cross(c-b,p-b),n)>=0. && dot(cross(a-c,p-c),n)>=0.;
}
float segTri(vec3 p,vec3 q,vec3 a,vec3 b,vec3 c){
    vec3 n=cross(b-a,c-a);
    float r=min(edge(p,q,a,b),min(edge(p,q,b,c),edge(p,q,c,a)));
    if(sq(n)<1e-22)return r;
    float s=dot(p-a,n),t=dot(q-a,n);
    if(inside(p,a,b,c,n))r=min(r,s*s/sq(n));
    if(inside(q,a,b,c,n))r=min(r,t*t/sq(n));
    if(s*t<0.&&inside(mix(p,q,s/(s-t)),a,b,c,n))return 0.;
    return r;
}
"""
scan=shader(distcode+r"""
void main(){
    uint job=gl_WorkGroupID.x+gl_NumWorkGroups.x*gl_WorkGroupID.y;
    if(job>=uint(total))return;
    uvec4 desc=jobs[job];
    uint i=desc.x+gl_LocalInvocationID.x;
    if(i>=desc.y)return;
    vec3 p=path[2u*desc.z].xyz,q=path[2u*desc.z+1u].xyz;
    vec3 a=tris[i*3u].xyz,b=tris[i*3u+1u].xyz,c=tris[i*3u+2u].xyz;
    vec3 lo=min(a,min(b,c)),hi=max(a,max(b,c));
    vec3 gap=max(vec3(0.),max(lo-max(p,q),min(p,q)-hi));
    if(dot(gap,gap)>90000.)return;
    float r=sqrt(segTri(p,q,a,b,c));
    atomicMin(hits[desc.z],floatBitsToUint(r));
    atomicMin(limits[i],floatBitsToUint(r));
}
""",[('tris','vec4',False),('jobs','uvec4',False),('path','vec4',False),('hits','uint',True),('limits','uint',True)])


def vec4(arr):
    out=np.zeros((len(arr),4),'f');out[:,:3]=arr;return out
def distance_interval(parts,paths,bounds):
    records=[];tri=[];queries=[];at=iq=0;counts=[];jobs=[]
    for key,t in parts.items():
        x=paths[key]
        seq=np.hstack([x[:-1],x[1:]])
        v,ii,inv=np.unique(seq.astype('f'),axis=0,return_index=True,return_inverse=True)
        tri.append(t)
        queries.append(v)
        n=(len(t)+63)//64
        block=np.zeros((len(ii),n,4),'I')
        block[:,:,0]=at+64*np.arange(n)
        block[:,:,1]=at+len(t)
        block[:,:,2]=iq+np.arange(len(ii))[:,None]
        jobs.append(block.reshape(-1,4))
        records.append((key,at,len(t),iq+inv.ravel(),bounds[key]))
        at+=len(t);iq+=len(ii)
    tr=up(vec4(np.vstack(tri).reshape(-1,3)))
    qs=up(vec4(np.vstack(queries).reshape(-1,3)))
    hit=up(np.full((iq+3)//4*4,1.e8,'f'));lim=up(np.full((at+3)//4*4,1.e8,'f'))
    work=np.vstack(jobs)
    for group in range(0,len(work),120000):
        b=work[group:group+120000]
        run(scan,len(b),tris=tr,path=qs,jobs=up(b,'UINT'),hits=hit,limits=lim)
    measured=raw(hit).view('f')
    faces=raw(lim).view('f')
    assert np.isfinite(measured).all()
    stats={};near={}
    for key,offset,num,idx,pad in records:
        dl=measured[idx]-pad
        t=int(dl.argmin())
        near[key]=faces[offset:offset+num]
        stats[key]=dict(d=float(dl[t]),chord=float(measured[idx[t]]),error=float(pad[t]),first=t+1,
                        triangle=int(near[key].argmin()),max_error=float(max(pad)),samples=len(idx)+1)
    return stats,near


xf=shader(r"""
void main(){
 uint j=gl_WorkGroupID.x+gl_NumWorkGroups.x*gl_WorkGroupID.y;
 if(j>=uint(total))return;
 uvec4 d=jobs[j];
 uint i=d.x+gl_LocalInvocationID.x;
 if(i>=d.y)return;
 uint p=d.z*4u;
 vec3 v=mat3(world[p+1u].xyz,world[p+2u].xyz,world[p+3u].xyz)*verts[i].xyz+world[p].xyz;
 if(d.w==1u)positions[i]=vec4(v,1.);
 float val[7]=float[7](-v.x,-v.y,-v.z,v.x,v.y,v.z,length(v));
 for(uint l=0u;l<7u;l++) atomicMax(outmax[d.z*8u+l],floatBitsToUint(2048.+val[l]));
}
""",[('jobs','uvec4',False),('verts','vec4',False),('world','vec4',False),('positions','vec4',True),('outmax','uint',True)])
def transform(parts,poses,copy=False):
    # poses (time, part, translation + 3 rotation columns, xyz)
    nq,n=poses.shape[:2];assert n==len(parts)
    offsets=np.cumsum([0]+[len(pair[0]) for pair in parts.values()])
    b=(np.diff(offsets)+63)//64
    indices=np.repeat(np.arange(n),b)
    j=np.zeros((nq,len(indices),4),'I')
    j[:,:,0]=offsets[indices]+64*(np.arange(len(indices))-np.repeat(np.cumsum(b)-b,b))
    j[:,:,1]=offsets[indices+1]
    j[:,:,2]=n*np.arange(nq)[:,None]+indices
    if copy:j[-1,:,3]=1
    verts=up(vec4(np.vstack([v for v,f in parts.values()])))
    tf=up(vec4(poses.reshape(-1,3)))
    points=up(np.zeros((int(offsets[-1]) if copy else 1,4),'f'))
    out=up(np.zeros(nq*n*8,'I'),'UINT')
    jobs=j.reshape(-1,4)
    for a in range(0,len(jobs),80000):
        g=jobs[a:a+80000]
        run(xf,len(g),jobs=up(g,'UINT'),verts=verts,world=tf,positions=points,outmax=out)
    stats=raw(out).view('f').reshape(nq,n,8)[:,:,:7].astype(float)-2048
    assert np.isfinite(stats).all() and (stats[:,:,6]>=0).all()
    stats[:,:,:3]*=-1
    tri={}
    if copy:
        v=raw(points).view('f').reshape(-1,4)[:,:3].copy()
        for i,(name,(_,f)) in enumerate(parts.items()):tri[name]=v[offsets[i]:offsets[i+1]][f]
    return stats,tri


cast=shader(r"""
bool clipAxis(vec3 n,vec3 u,vec3 v,vec3 x,vec3 y,vec3 z,vec3 move,inout float L,inout float H){
 float s=dot(n,n);
 if(s<1.e-17)return true;
 n*=inversesqrt(s);
 float a=dot(n,u),b=dot(n,v),c=dot(n,x),d=dot(n,y),e=dot(n,z);
 float lo=min(c,min(d,e))-max(0.,max(a,b));
 float hi=max(c,max(d,e))-min(0.,min(a,b));
 float k=dot(n,move);
 if(abs(k)<1.e-7)return lo<=0.0002&&hi>=-0.0002;
 float p=lo/k,q=hi/k;
 L=max(L,min(p,q));H=min(H,max(p,q));
 return L<=H;
}
void main(){
 uint j=gl_WorkGroupID.x+gl_NumWorkGroups.x*gl_WorkGroupID.y;
 if(j>=uint(total))return;
 uvec4 d=jobs[j];uint i=d.x+gl_LocalInvocationID.x;
 if(i>=d.y)return;
 vec3 a=mv[4u*i].xyz,b=mv[4u*i+1u].xyz,c=mv[4u*i+2u].xyz,t=mv[4u*i+3u].xyz;
 vec3 s=min(min(a,b),c)+min(vec3(0.),t)-.0002;
 vec3 h=max(max(a,b),c)+max(vec3(0.),t)+.0002;
 vec3 u=b-a,v=c-a,na=cross(u,v);
 vec3 U[3]=vec3[3](u,v-u,-v);
 for(uint q=d.z;q<d.w;q++){
    vec3 e=st[3u*q].xyz,f=st[3u*q+1u].xyz,g=st[3u*q+2u].xyz;
    if(any(greaterThan(min(min(e,f),g),h))||any(lessThan(max(max(e,f),g),s)))continue;
    vec3 x=e-a,y=f-a,z=g-a;
    vec3 V[3]=vec3[3](f-e,g-f,e-g);vec3 nb=cross(V[0],V[1]);
    float low=0.,high=1.;
    bool ok=clipAxis(na,u,v,x,y,z,t,low,high)&&clipAxis(nb,u,v,x,y,z,t,low,high);
    for(int r=0;r<3&&ok;r++){
        ok=clipAxis(cross(na,U[r]),u,v,x,y,z,t,low,high)&&clipAxis(cross(nb,V[r]),u,v,x,y,z,t,low,high);
        for(int k=0;k<3&&ok;k++)ok=clipAxis(cross(U[r],V[k]),u,v,x,y,z,t,low,high);
    }
    if(ok){
        uint slot=atomicAdd(counter[0],1u);
        if(slot<262144u) pairs[slot]=uvec4(i,q,floatBitsToUint(low),floatBitsToUint(high));
    }
 }
}
""",[('mv','vec4',False),('st','vec4',False),('jobs','uvec4',False),('counter','uint',True),('pairs','uvec4',True)])
def crossing(moving,obs,offset,shifts):
    mv=[];mn=[];mi=[];st=[];sn=[];si=[]
    for n,x in moving.items():
        step=shifts[n] if isinstance(shifts,dict) else shifts
        p=np.empty((len(x),4,3),'f')
        p[:,:3]=x+np.asarray(offset);p[:,3]=step
        mv.append(p);mn.extend([n]*len(x));mi.extend(range(len(x)))
    mv=np.vstack(mv)
    lo=mv[:,:3].min(1)+np.minimum(mv[:,3],0)
    hi=mv[:,:3].max(1)+np.maximum(mv[:,3],0)
    a=lo.min(0)-.001;b=hi.max(0)+.001
    for n,x in obs.items():
        keep=np.where(((x.min(1)<b)&(x.max(1)>a)).all(1))[0]
        if len(keep):st.append(x[keep]);sn.extend([n]*len(keep));si.extend(keep.tolist())
    if not st:return dict(pairs=0,events=[])
    st=np.vstack(st)
    low=st.min(1).min(0)-.001;high=st.max(1).max(0)+.001
    index=np.where(((lo<high)&(hi>low)).all(1))[0]
    if not len(index):return dict(pairs=0,events=[])
    movingbuf=up(vec4(mv[index].reshape(-1,3)));staticbuf=up(vec4(st.reshape(-1,3)))
    jobs=np.zeros(((len(index)+63)//64,(len(st)+127)//128,4),'I')
    jobs[:,:,0]=64*np.arange(len(jobs))[:,None]
    jobs[:,:,1]=len(index);jobs[:,:,2]=128*np.arange(jobs.shape[1]);jobs[:,:,3]=np.minimum(len(st),jobs[:,:,2]+128)
    counter=up(np.zeros(4,'I'),'UINT');pairs=up(np.zeros((262144,4),'I'),'UINT')
    job=jobs.reshape(-1,4)
    for p in range(0,len(job),18000):
        work=job[p:p+18000]
        run(cast,len(work),mv=movingbuf,st=staticbuf,jobs=up(work,'UINT'),counter=counter,pairs=pairs)
    total=int(raw(counter).view('I')[0])
    assert total<262144,total
    byname={}
    if total:
        data=raw(pairs).view('I').reshape(-1,4)[:total]
        ident=lambda rows:np.fromiter(map({v:i for i,v in enumerate(dict.fromkeys(rows))}.__getitem__,rows),dtype=np.int32)
        group=ident(mn)[index[data[:,0]]]*len(obs)+ident(sn)[data[:,1]]
        sort=np.lexsort((data[:,1],data[:,0],data[:,2].copy().view('f'),group))
        for j,q,lb,hb in data[sort[np.r_[True,np.diff(group[sort])!=0]]]:
            L=float(lb.view('f'));H=float(hb.view('f'));i=index[j]
            key=(mn[i],sn[q])
            if key not in byname or L<byname[key]['first']:
                byname[key]=dict(part=mn[i],obstacle=sn[q],first=L,end_of_pair=H,
                    face=[mi[i],si[q]],speed=mv[i,3].tolist(),triangles=[mv[i,:3].tolist(),st[q].tolist()])
    return dict(pairs=total,events=sorted(byname.values(),key=lambda e:e['first']))

"""GPU swept box against real ball triangles at stored times and between keys."""
import csv,sys,json,io
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'72TS-Path-r11'))
from dock_read import Dock,h,CORE,W
from measure import gpu

LEAF='Ramp__Leaf'
BASE=W/'72TS4060-BodyDock-r11d/4060/dock.glb'
PRIOR=W/'72TS-Path-r11d/4060-f2469e5f.csv'
SH=gpu.shader(r"""
bool axisOK(vec3 n, vec3 a, vec3 b, vec3 c, inout float lo, inout float hi) {
    float norm2=dot(n,n);
    if(norm2<1.e-18)return true;
    float w=dot(abs(n),vec3(9.,1.5,166.5));
    float x=dot(a,n),y=dot(b,n),z=dot(c,n);
    float l=min(x,min(y,z))-w, r=max(x,max(y,z))+w;
    if(abs(n.y)<1.e-10*sqrt(norm2))return l<=0. && r>=0.;
    float t=-l/n.y, u=-r/n.y;
    lo=max(lo,min(t,u));hi=min(hi,max(t,u));
    return lo<=hi;
}
void main(){
    uint j=gl_WorkGroupID.x+gl_NumWorkGroups.x*gl_WorkGroupID.y;
    if(j>=uint(total))return;
    uvec4 task=jobs[j];
    uint i=task.x+gl_LocalInvocationID.x;
    if(i>=task.y)return;
    vec4 y=poses[2*task.z],z=poses[2*task.z+1];
    vec3 p[3];
    for(uint k=0;k<3;k++){
        vec4 v=tri[3*i+k];
        p[k]=vec3(v.x,dot(y,v),dot(z,v));
    }
    vec3 a=p[0],b=p[1],c=p[2];
    float lo=max(0.,-1.5-max(a.y,max(b.y,c.y)));
    float hi=min(1.,1.5-min(a.y,min(b.y,c.y)));
    if(lo>hi || min(a.z,min(b.z,c.z))>166.5 || max(a.z,max(b.z,c.z))< -166.5)return;
    if(!axisOK(cross(b-a,c-a),a,b,c,lo,hi))return;
    for(int k=0;k<3;k++){
        vec3 e=p[(k+1)%3]-p[k];
        if(!axisOK(vec3(0.,e.z,-e.y),a,b,c,lo,hi))return;
        if(!axisOK(vec3(-e.z,0.,e.x),a,b,c,lo,hi))return;
        if(!axisOK(vec3(e.y,-e.x,0.),a,b,c,lo,hi))return;
    }
    atomicMin(hits[task.z],floatBitsToUint(max(lo,0.)));
}
""",[('tri','vec4',False),('poses','vec4',False),('jobs','uvec4',False),('hits','uint',True)])


def sweep(d,side,fraction):
    r=d.R[CORE]
    a=np.unwrap(np.arctan2(-r[:,1,2],r[:,2,2]))
    assert abs(r[:,0]-[-1,0,0]).max()<1.e-6
    assert abs(d.xyz[:,0]).max()<.0001
    # Shortest arc, unwrapped about the fixed X axis.
    t=np.interp(fraction,np.arange(601),a)
    j=np.floor(fraction).astype(int)
    center=d.xyz[j]+(d.xyz[j+1]-d.xyz[j])*(fraction-j)[:,None]
    m=np.zeros((len(t),3,4))
    m[:,0,0]=-1
    m[:,1,1]=-np.cos(t)
    m[:,1,2]=-np.sin(t)
    m[:,2,1]=-np.sin(t)
    m[:,2,2]=np.cos(t)
    m[:,:,3]=center-d.p[LEAF][151]
    pose=(d.R[LEAF][151].T@m)[:,1:,:]
    pose[:,:,3]-=[-61.,177.5]
    body=d.tri[CORE]
    x=-body[:,:,0]-126*side
    use=(x.max(1)>=-9)&(x.min(1)<=9)&(np.linalg.norm(body,axis=2).max(1)>173.)
    part=body[use].copy()
    part[:,:,0]=x[use]
    vertices=np.column_stack([part.reshape(-1,3),np.ones(3*len(part))])
    data=gpu.up(vertices)
    matrices=gpu.up(pose)
    hits=gpu.up(np.full(4*((len(t)+3)//4),2.,'f'))
    groups=(len(part)+63)//64
    for i in range(0,len(t),512):
        count=min(512,len(t)-i)
        jobs=np.zeros((count,groups,4),'I')
        jobs[:,:,0]=64*np.arange(groups)
        jobs[:,:,1]=len(part)
        jobs[:,:,2]=i+np.arange(count)[:,None]
        gpu.run(SH,count*groups,tri=data,poses=matrices,jobs=gpu.up(jobs,'UINT'),hits=hits)
    return gpu.raw(hits).view('f')[:len(t)].astype(float)


def check(src):
    d=Dock(BASE)
    assert d.sha.startswith('f2469e5f')
    old,raw=h.unpack(BASE)
    g,b=h.unpack(src)
    names=h.names(g)
    paths=h.paths(g,b)
    orig=h.paths(old,raw)
    assert names==h.names(old) and paths.keys()==orig.keys()
    assert g['nodes']==old['nodes']
    # Confirm that the only moving tracks different from d are pad translations.
    for key,(times,values,mode) in paths.items():
        if key[0].startswith('Support__') and key[1]=='translation':
            assert mode=='LINEAR'
            continue
        assert mode==orig[key][2] and np.array_equal(times,orig[key][0]) and np.array_equal(values,orig[key][1]),key
    for n,tri in d.tri.items():
        obj=g['nodes'][names[n]]
        t=np.vstack([v[f] for v,f,p in h.mesh(g,b,obj)]).astype(float)*1000.
        assert np.array_equal(t,tri),n
    result=dict(sha=h.sha(src),base=d.sha,device=gpu.dev,models=len(names),sides={})
    previous=list(csv.DictReader(PRIOR.open()))
    output=io.StringIO()
    writer=csv.writer(output,lineterminator='\n')
    writer.writerow(['side','frame','actual_stroke_mm','first_touch_mm','gap_mm'])
    for s in (-1,1):
        n=f'Support__{s}'
        times,y,_=paths[n,'translation']
        ts=times.astype(float)*24
        assert np.max(abs(y[:,[0,2]]))<1.e-8
        start=-y[:,1].astype(float)*1000
        ref=orig[n,'translation']
        assert np.array_equal(y[np.searchsorted(times,ref[0])],ref[1])
        baseline=-ref[1][:,1].astype(float)*1000
        # Include every stored key, 256 subdivisions of each 24 fps frame,
        # plus actual midpoints of all intervals within the handover.
        times2=np.r_[ts,(ts[1:]+ts[:-1])/2]
        grid=np.arange(150*256,266*256+1)/256.
        select=lambda q:((q>=150)&(q<=266))|((q>=334)&(q<=450))
        f=np.unique(np.r_[grid,600-grid,times2[select(times2)]])
        core_times=paths[CORE,'translation'][0].astype(float)*24
        assert np.array_equal(core_times,paths[CORE,'rotation'][0].astype(float)*24)
        fraction=np.interp(f,core_times,np.arange(601))
        contact=sweep(d,s,fraction)
        actual=np.interp(f,ts,start)
        gap=contact-actual
        active=((fraction>=150.99995)&(fraction<=265.00005))|((fraction>=334.99995)&(fraction<=449.00005))
        assert (contact[active]<1.).all()
        check0=[x for x in previous if int(x['side'])==s and 151<=float(x['frame'])<=265]
        error=max(abs(float(row['first_touch'])-contact[np.searchsorted(f,float(row['frame']))]) for row in check0)
        assert error<.001,error
        def stats(mask,delta):
            loc=np.flatnonzero(mask)
            lo=loc[delta[loc].argmin()]
            hi=loc[delta[loc].argmax()]
            return dict(count=len(loc),low=[f[lo],delta[lo]],high=[f[hi],delta[hi]],
                        outside_001=int((abs(delta[loc])>.001).sum()))
        fine=active&np.isin(f,np.r_[grid,600-grid])
        keyed=active&np.isin(f,ts)
        integer=active&(f==np.rint(f))
        prev=np.interp(f,ref[0].astype(float)*24,baseline)
        side=dict(keys=len(ts),reference_error=error,all_points=stats(active,gap),stored=stats(keyed,gap),
                  frames=stats(integer,gap),grid=stats(fine,gap),previous_grid=stats(fine,contact-prev),
                  ends_min=float(gap[~active].min()),max_stroke=float(start.max()))
        result['sides'][str(s)]=side
        print(n,side,flush=True)
        for i in np.flatnonzero(active&(((f*4)%1==0)|(abs(gap)>.001))):
            writer.writerow([s,f[i],f'{actual[i]:.8f}',f'{contact[i]:.8f}',f'{gap[i]:.8f}'])
    return result,output.getvalue()


if __name__=='__main__':
    assert '5060 Ti' in gpu.dev
    root=Path(sys.argv[sys.argv.index('--')+1])
    result,csv_text=check(root/'4060/dock.glb')
    for ext,data in [('csv',csv_text),('json',json.dumps(result,indent=2,allow_nan=False)+'\n')]:
        dest=HERE/('4060-'+result['sha'][:8]+'.'+ext)
        if not dest.exists():
            with dest.open('xb') as f:f.write(data.encode())
        assert dest.read_bytes()==data.encode()

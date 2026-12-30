"""4060. First +Z roller contact at actual LINEAR and SLERP channel times."""
from pathlib import Path
import sys,csv,io,json
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
W=HERE.parent.parent
sys.path[:0]=[str(W/'72TS-Path-r11'),str(W/'72TS-Path-r11e')]
from dock_read import h,CORE,Dock
from measure import gpu,query
from dense import sweep,BASE

# Each closed triangle is clipped to the roller's X span before projection.
# For a convex projected patch the lowest difference from one line of
# the polygonal tread is attained along a projected boundary segment.
SH=gpu.shader(r"""
void main(){
 uint j=gl_WorkGroupID.x+gl_NumWorkGroups.x*gl_WorkGroupID.y;
 if(j>=uint(total))return;
 uvec4 item=jobs[j];
 uint i=item.x+gl_LocalInvocationID.x;
 if(i>=item.y)return;
 vec4 a=edges[i],r=pose[item.z];
 vec2 p=vec2(dot(a.xy,r.xy),dot(a.xy,vec2(r.y,-r.x)))+r.zw;
 vec2 q=vec2(dot(a.zw,r.xy),dot(a.zw,vec2(r.y,-r.x)))+r.zw;
 if(p.x>q.x){vec2 tmp=q;q=p;p=tmp;}
 if(q.x<rim[0].x||p.x>rim[10].x||min(p.y,q.y)>-164.)return;
 float best=2.;
 for(int k=0;k<10;k++){
    vec2 u=rim[k].xy,v=rim[k+1].xy;
    float l=max(u.x,p.x),h=min(v.x,q.x);
    if(l>h)continue;
    float slope=(v.y-u.y)/(v.x-u.x);
    if(q.x-p.x<1.e-6)best=min(best,min(p.y,q.y)-u.y-(l-u.x)*slope);
    else{
       float k0=(q.y-p.y)/(q.x-p.x);
       float x=k0<slope?h:l;
       best=min(best,p.y-u.y+(x-p.x)*k0-(x-u.x)*slope);
    }
 }
 atomicMin(hits[item.z],floatBitsToUint(max(0.,best+2.)));
}
""",[('edges','vec4',False),('pose','vec4',False),('rim','vec4',False),
     ('jobs','uvec4',False),('hits','uint',True)])


def segments(ball,left,right):
    x=-ball[:,:,0]
    # The closest point on the unshifted roller is >175 mm from the centre.
    # Keep a 2 mm band for the translation probe and rounding.
    use=(x.min(1)<=right)&(x.max(1)>=left)&(np.linalg.norm(ball,axis=2).max(1)>173.)
    def clip(poly,bound,sign):
        out=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            if (-a[0]-bound)*sign>=0:out.append(a)
            if (a[0]+bound)*(b[0]+bound)<0:
                out.append(a+(b-a)*((-bound-a[0])/(b[0]-a[0])))
        return out
    group=[]
    for tri in ball[use]:
        poly=clip(clip(list(tri),left,1),right,-1)
        for a,b in zip(poly,poly[1:]+poly[:1]):
            group.append([a[1],a[2],b[1],b[2]])
    return np.unique(np.array(group),axis=0)


def probe(d,full,track,tread,ts):
    # -X fixed, the other two rows are [-cos,-sin],[-sin,cos].
    q=d.R[CORE]
    assert abs(q[:,0]-[-1,0,0]).max()<1.e-6
    assert abs(d.xyz[:,0]).max()<.00001
    angle=np.unwrap(np.arctan2(-q[:,1,2],q[:,2,2]))
    assert abs(q[:,1,1]+np.cos(angle)).max()<1.e-6
    t=np.interp(ts,full,angle)
    a=d.xyz-d.p[track]
    assert np.ptp(a[:,0])<.00001
    assert abs(d.R[track]-np.eye(3)).max()<1.e-6
    m=np.stack([-np.cos(t),-np.sin(t),*[np.interp(ts,full,v) for v in a[:,1:].T]],axis=1)
    # Repeated rest poses can share a single set of computations.
    m,back=np.unique(m,axis=0,return_inverse=True)
    x=tread[:,:,0]
    assert abs(x.max()-7)<.001 and abs(x.min()+7)<.001
    edges=segments(d.tri[CORE],x.min()-a[0,0],x.max()-a[0,0])
    yz=tread[:,:,1:].reshape(-1,2)
    rim=np.unique(yz[(yz[:,1]>=-174.141)&(np.linalg.norm(yz+[0,174.14],axis=1)>7.99)],axis=0)
    assert len(rim)==11 and np.all(np.diff(rim[:,0])>0)
    data=gpu.up(edges)
    poses=gpu.up(m)
    border=gpu.up(np.column_stack([rim,np.zeros_like(rim)]))
    hits=gpu.up(np.full(4*((len(m)+3)//4),4.,'f'))
    n=(len(edges)+63)//64
    for i in range(0,len(m),256):
        count=min(256,len(m)-i)
        jobs=np.zeros((count,n,4),'I')
        jobs[:,:,0]=64*np.arange(n)
        jobs[:,:,1]=len(edges)
        jobs[:,:,2]=i+np.arange(count)[:,None]
        gpu.run(SH,count*n,edges=data,pose=poses,rim=border,jobs=gpu.up(jobs,'UINT'),hits=hits)
    return gpu.raw(hits).view('f')[:len(m)].astype(float)[back.ravel()]-2.


def check(root):
    path=root/'4060/dock.glb'
    prior=W/'72TS4060-BodyDock-r11e/4060/dock.glb'
    vrm=path.with_name('72TS4060-Armored-WIP.vrm')
    assert h.sha(prior)=='52e41a2165a59dec3d31638b63bfe5d81e46ce0e6b8af01331d25dbaf95071dd'
    d=Dock(BASE)
    old,b0=h.unpack(prior)
    g,b=h.unpack(path)
    v,raw=h.unpack(vrm)
    ids=h.names(g)
    orig=h.paths(old,b0)
    clips=h.paths(g,b)
    vc=h.paths(dict(v,animations=v['animations'][:1]),raw)
    assert clips.keys()-orig.keys()=={(f'Follower__{s}','translation') for s in [-1,1]}
    for key,row in orig.items():
        assert all(np.array_equal(a,b) for a,b in zip(row,clips[key])),key
    orig_d,body=h.unpack(BASE)
    for key,row in h.paths(orig_d,body).items():
        if not key[0].startswith('Support__'):
            assert all(np.array_equal(a,b) for a,b in zip(row,clips[key])),key
    for n in [CORE,'Ramp__Leaf','Support__-1','Support__1']:
        t=np.vstack([x[f] for x,f,p in h.mesh(g,b,g['nodes'][ids[n]])]).astype(float)*1000
        assert np.array_equal(t,d.tri[n]),n
    full=clips[CORE,'translation'][0].astype(float)*24
    assert np.array_equal(full,clips[CORE,'rotation'][0].astype(float)*24)
    rec=dict(glb=h.sha(path),vrm=h.sha(vrm),parent=h.sha(prior),gpu=gpu.dev,sides={})
    table=io.StringIO()
    w=csv.writer(table,lineterminator='\n')
    w.writerow(['side','frame','stroke','first_touch','gap','rail_gap'])
    ref=h.read(W/'72TS-Path-r11/4060-95f46e76-stroke.json')['tests']
    for s in [-1,1]:
        n=f'Follower__{s}'
        track=f'Feed__{s}_3'
        support=f'Support__{s}'
        node=g['nodes'][ids[n]]
        assert ids[n] in g['nodes'][ids[track]]['children']
        assert not {'rotation','scale','matrix'}.intersection(node)
        def gold(doc,buf,k):
            return np.vstack([x[f] for x,f,p in h.mesh(doc,buf,doc['nodes'][h.names(doc)[k]])
                if doc['materials'][p['material']]['name']=='IS TS Gold bright']).astype(float)*1000
        tread=gold(g,b,n)
        assert np.array_equal(tread,gold(old,b0,track))
        for key in [(n,'translation'),(track,'translation'),(support,'translation'),(CORE,'translation'),(CORE,'rotation')]:
            assert all(np.array_equal(a,b) for a,b in zip(clips[key],vc[key])),key
        stamps,x,mode=clips[n,'translation']
        assert mode=='LINEAR' and abs(x[:,:2]).max()<1.e-8
        times=stamps.astype(float)*24
        mask=lambda a:(a<=153.0001)|(a>=446.9999)
        aux=np.r_[times,(times[1:]+times[:-1])/2]
        grid=np.arange(153*256+1)/256
        ts=np.unique(np.r_[grid,600-grid,aux[mask(aux)],full[mask(full)]])
        frac=np.interp(ts,full,np.arange(601))
        stroke=np.interp(ts,times,x[:,2].astype(float)*1000)
        goal=probe(d,full,track,tread,ts)
        gap=goal-stroke
        act=(frac<=151.00005)|(frac>=448.99995)
        assert (goal[act]<1.).all()
        reference=np.array([row[1] for row in ref[track]['contacts']])
        diff=float(abs(reference-goal[np.searchsorted(ts,full[:152])]).max())
        assert diff<.001,diff
        rail=np.full(len(ts),np.nan)
        near=(frac>=149.99995)&(frac<=450.00005)
        rt,pad,_=clips[support,'translation']
        rail[near]=sweep(d,s,frac[near])+np.interp(ts[near],rt.astype(float)*24,pad[:,1].astype(float)*1000)
        def limits(active,errors):
            idx=np.flatnonzero(active)
            a=idx[errors[idx].argmin()]
            b=idx[errors[idx].argmax()]
            return dict(count=len(idx),min=float(errors[a]),max=float(errors[b]),low_frame=float(frac[a]),high_frame=float(frac[b]),
                        over=int((abs(errors[idx])>.001).sum()))
        lock=near&(frac>=150.99995)&(frac<=449.00005)
        hand=np.isin(ts,full[[151,449]])
        loose=near&~lock
        info=dict(keys=len(stamps),vs_swept_triangles=diff,feed=limits(act,gap),
            hand_feed=limits(hand,gap),hand_rail=limits(hand,rail),rail=limits(lock,rail),
            feed_release_min=float(gap[~act].min()),rail_approach_min=float(rail[loose].min()),
            lost_support=int((near&(np.minimum(gap,rail)>.001)).sum()))
        print(s,info,flush=True)
        # Other metal must stay outside the ball envelope. A chord query
        # applies on each relative translation interval. Subtract the
        # maximum lift where the head has additional translation keys.
        margins={}
        for part in [f'Feed__{s}_{j}' for j in range(4)]+[f'Cradle__{s}',n]:
            item=g['nodes'][ids[part]]
            assert not {'rotation','scale','matrix'}.intersection(item)
            t=np.vstack([y[f] for y,f,m in h.mesh(g,b,item)
                if part!=n or g['materials'][m['material']]['name']!='IS TS Gold bright']).astype(float)*1000
            if part.startswith('Cradle'):
                assert ids[part] in g['nodes'][h.names(g)['Dock__Body']]['children']
                q=d.xyz-d.p['Dock__Body']-1000*np.asarray(item['translation'])
            else:q=d.xyz-d.p[track if part==n else part]
            reserve=abs(x[:,2]).max()*1000 if part==n else 0.
            margins[part]=float(query(t,np.stack([q[:-1],q[1:]],1)).min()-reserve-d.radius)
        q=d.xyz-d.p[track]
        assert abs(x[(times>152.0001)&(times<447.9999),2]).max()<1.e-9
        margins['wheel_after_release']=float(query(tread,np.stack([q[153:447],q[154:448]],1)).min()-d.radius)
        info['other_radial_bounds']=margins
        print('other',margins,flush=True)
        rec['sides'][str(s)]=info
        invalid=(act&(abs(gap)>.001))|(gap<-.001)|(lock&(abs(rail)>.001))|(rail<-.001)
        for i in np.flatnonzero(((ts*4)%1==0)|invalid|hand):
            w.writerow([s,ts[i],stroke[i],goal[i],gap[i],rail[i] if near[i] else ''])
    for ext,data in [('json',json.dumps(rec,indent=2,allow_nan=False)+'\n'),('csv',table.getvalue())]:
        out=HERE/('4060-'+rec['glb'][:8]+'.'+ext)
        if not out.exists():
            with out.open('xb') as f:f.write(data.encode())
        assert out.read_bytes()==data.encode()


if __name__=='__main__':
    assert '5060 Ti' in gpu.dev
    check(Path(sys.argv[sys.argv.index('--')+1]))


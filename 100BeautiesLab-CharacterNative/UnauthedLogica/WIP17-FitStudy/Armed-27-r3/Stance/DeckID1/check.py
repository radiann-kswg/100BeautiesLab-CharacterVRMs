"""Conservative separation for every key, plus a GPU occlusion test per station."""
from draw import *

def motion(pick):
    fixed=[q for q in model(pick) if q[6]]
    low=np.array([q[3].min(0) for q in fixed])
    high=np.array([q[3].max(0) for q in fixed])
    report={}
    for name,x in clips.items():
        closest=np.inf
        active=[]
        for j,bone in enumerate(bones):
            if np.max(abs(x[:,j]-np.eye(4)))<.0001:continue
            active.append(bone)
            pts=np.vstack([p[3] for p in model(pick) if p[1]==j]).astype('f8')
            # Evaluate every distinct transform, keeping full float precision.
            distinct=np.unique(x[:,j].reshape(-1,16),axis=0)
            for mat in distinct.reshape(-1,4,4):
                a=pts@mat[:3,:3].T+mat[:3,3]*1000
                gap=np.maximum(low-a.max(0),a.min(0)-high).max(1)
                if gap.min()<=0:raise AssertionError((bone,fixed[gap.argmin()][0],gap.min()))
                closest=min(closest,gap.min())
        report[name]=dict(frames=len(x),movingBones=active,minimumAxisGapMM=round(float(closest),4))
    return report

shader_id=ctx.program(vertex_shader="""#version 430
uniform mat4 camera;
layout(std430,binding=0) readonly buffer Bones {mat4 pose[];};
in vec4 jpos;
in float id;
flat out float station;
void main(){
   vec4 p=pose[int(jpos.w)]*vec4(jpos.xyz,1);
   gl_Position=camera*p;
   station=id;
}""",fragment_shader="""#version 430
flat in float station;
out vec4 pixel;
void main(){pixel=vec4(station/255.,0.,0.,1.);}
""")
def exposure(pick):
    x=clips['TurretCycle']
    first=bones.index('Rocker0')
    peaks=[np.argmax(abs(x[:,first+i,2,1])) for i in range(10)]
    assert (np.abs(np.degrees(np.arccos(x[peaks,np.arange(first,first+10),1,1]))-74)<.001).all()
    dims=(1120,720)
    target=ctx.simple_framebuffer(dims,components=4)
    target.use();ctx.enable_only(gl.DEPTH_TEST)
    poses_buf=ctx.buffer(reserve=x.shape[1]*64);poses_buf.bind_to_storage_buffer(0)
    vv=[];ff=[[],[]];start=0
    for n,j,c,v,nor,t,k in model(pick):
        vv.append(np.c_[v*.001,np.full(len(v),j),np.full(len(v),j-first+1 if j>=first else 20)])
        ff[materials[c].get('alphaMode')=='BLEND'].append(t+start);start+=len(v)
    vb=ctx.buffer(np.vstack(vv).astype('f4'))
    ib=ctx.buffer(np.vstack(ff[0]+ff[1]).astype('u4'))
    vao=ctx.vertex_array(shader_id,[(vb,'4f 1f','jpos','id')],ib)
    report={'frames':(np.array(peaks)+1).tolist()}
    for az,el,opaque in [(15,20,True),(90,0,True),(90,0,False)]:
        mat=np.eye(4)
        mat[:3,:3]=np.diag([2*430/1.6/dims[0],2*430/1.6/dims[1],-.25])@basis(az,el)
        mat[:3,3]=-mat[:3,:3]@np.array([0,.755,.12])
        shader_id['camera'].write(mat.T.astype('f4').tobytes())
        values=[]
        for i,f in enumerate(peaks):
            poses_buf.write(x[f].transpose(0,2,1).astype('f4').tobytes())
            target.clear()
            vao.render(vertices=-1 if opaque else sum(t.size for t in ff[0]))
            ids=np.frombuffer(target.read(components=1),'u1').reshape(dims[::-1])
            assert not ids[[0,-1]].any() and not ids[:,[0,-1]].any()
            values.append(int((ids==i+1).sum()))
        if az==15:assert min(values)>0
        report[str(az)+'_'+str(el)+('_opaque' if opaque else '_no_blend')]=values
    for q in (vao,ib,vb,poses_buf,target):q.release()
    return report

def fixed_cache(pick):
    folder=Path('.cache/stance-id1')
    folder.mkdir(parents=True,exist_ok=True)
    # Separately check whether any newly built component has no contact to the body.
    data={};base=[]
    for i,(n,j,c,v,nor,t,k) in enumerate(model(pick)):
        if j!=bones.index('chest'): continue
        if k and ' ' not in n:data[n]=v[t]
        else:base.append(v[t])
    data['base']=np.vstack(base)
    np.savez(folder/(pick+'.npz'),**data)

def timing():
    # The display leads the mechanics. Compare the first full-on and peak
    # frames within each transition, not the state of the outgoing station.
    motion=clips['TurretCycle']
    ids=[bones.index('Rocker'+str(i)) for i in range(10)]
    deg=np.degrees(np.arccos(np.clip(motion[:,ids,1,1],-1,1)))
    w=np.array(lights['weights'])
    assert w.shape==deg.shape==(480,10)
    assert lights['expressions']==['digit'+str(i) for i in range(10)]
    assert np.array_equal(w[0],w[-1]) and np.array_equal(motion[0],motion[-1])
    on=w.max(1)==1
    up=deg.max(1)>73.99
    starts=np.where(on & ~np.roll(on,1))[0]
    peaks=np.where(up & ~np.roll(up,1))[0]
    assert len(starts)==len(peaks)==20 and (peaks-starts==11).all()
    assert np.array_equal(w[starts].argmax(1),deg[peaks].argmax(1))
    return dict(fps=lights['fps'],litFrames=int((w.max(1)>0).sum()),
                leadingFrames=11,loopMatches=True,
                transitions=[[int(w[i].argmax()),int(i+1),int(k+1)] for i,k in zip(starts,peaks)],
                samples={str(f):dict(light=w[f-1].tolist(),angles=deg[f-1].round(2).tolist())
                         for f in (1,8,19,187,480)})

if __name__=='__main__':
    result=dict(gpu=ctx.info['GL_RENDERER'],sha256=sha,timing=timing(),checks={})
    for p in ('r3','A','B'):
        if p!='r3':fixed_cache(p)
        result['checks'][p]={'clearance':motion(p) if p!='r3' else {},'stationPixels':exposure(p)}
        print(p,result['checks'][p])
    (here/'ID1-check.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')

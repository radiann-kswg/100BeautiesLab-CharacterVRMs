"""Solid checks in posed mm. Check opposite surfaces and independent joint sections."""
from build_fit import *
import shapely as sh
from shapely.ops import polygonize
# Ray from each facet centroid along its inward normal. Return only the
# first exit, excluding oblique corner chords. Float64 CPU recheck of witnesses.
GLSL="""#version 430
layout(local_size_x=64) in;
layout(std430,binding=0) readonly buffer Faces { vec4 v[]; };
layout(std430,binding=1) writeonly buffer Out { vec2 outp[]; };
uniform int N;
void main(){
    int i=int(gl_GlobalInvocationID.x);
    if(i>=N)return;
    vec3 d=-v[4*i+3].xyz, pt=v[4*i].xyz+(v[4*i+1].xyz+v[4*i+2].xyz)/3.;
    float best=1e6; int hit=-1;
    for(int j=0;j<N;j++){
        if(i==j || dot(v[4*j+3].xyz,d)<1.e-6)continue;
        vec3 u=v[4*j+1].xyz, w=v[4*j+2].xyz, p=cross(d,w);
        float det=dot(u,p);
        if(abs(det)<1.e-10)continue;
        vec3 s=pt-v[4*j].xyz;
        float a=dot(s,p)/det;
        if(a<-.00001||a>1.00001)continue;
        vec3 q=cross(s,u);
        float b=dot(d,q)/det;
        if(b<-.00001||a+b>1.00001)continue;
        float t=dot(w,q)/det;
        if(t>0.00005 && t<best){best=t;hit=j;}
    }
    outp[i]=vec2(best,float(hit));
}"""
def thickness(ctx,gl,m):
    tri=m.triangles
    n=len(tri)
    data=np.zeros((n,4,4),'f4')
    data[:,0,:3]=tri[:,0]
    data[:,1:3,:3]=tri[:,1:]-tri[:,:1]
    data[:,3,:3]=m.face_normals
    ib=ctx.buffer(data.tobytes());ob=ctx.buffer(reserve=n*8)
    ib.bind_to_storage_buffer(0);ob.bind_to_storage_buffer(1)
    gl['N']=n;gl.run((n+63)//64);ctx.memory_barrier();ctx.finish()
    res=np.frombuffer(ob.read(),np.float32).reshape(-1,2)
    ib.release();ob.release()
    j=res[:,1].astype(int)
    ok=(j>=0)&(np.sum(m.face_normals*m.face_normals[j],axis=1)<-.8)
    ids=np.where(ok)[0]
    i=int(ids[res[ids,0].argmin()])
    a=m.triangles_center[i];b=m.triangles_center[j[i]]
    d=-m.face_normals[i]; normal=m.face_normals[j[i]]
    t=float((b-a)@normal/(d@normal))
    assert t>0 and abs(t-res[i,0])<.001
    q=m.triangles_center[ids]
    band=ids[(q[:,2]<-70)&(np.abs(q[:,1])<75)&(m.area_faces[ids]>.25)]
    return dict(minWall=round(t,6),opposedRays=len(ids),rays=n,witness=[a.round(5).tolist(),(a+t*d).round(5).tolist()],
                sourceFaceMm2=round(float(m.area_faces[i]),8),
                rearBandPoint=q[np.isin(ids,band)][res[band,0].argmin()].round(5).tolist() if len(band) else None,
                rearBandMin=round(float(res[band,0].min()),6) if len(band) else None)
def section(m,axis,level):
    # All rings are projected in real mm. Even/odd fill preserves voids.
    u=np.eye(3)[axis]
    ls=trimesh.intersections.mesh_plane(m,u,u*level)
    lines=[sh.LineString(np.delete(s,axis,axis=1).round(5)) for s in ls]
    pp=list(polygonize(lines))
    if not pp:return sh.Polygon()
    return sh.union_all([p for p in pp if sum(sh.Polygon(t.exterior).contains(p.representative_point()) for t in pp)%2])
def joint(a,b,axis):
    # Inspect both bodies at the same section. Record width as inscribed diameter.
    x=trimesh.boolean.intersection([a,b],engine='manifold')
    if x.is_empty or x.volume<.00001:return dict(width=0,area=0,overlapVolume=0)
    results=[]
    for body in x.split(only_watertight=False):
        if body.volume<.00001:continue
        mid=float(body.bounds[:,axis].mean())
        face=section(a,axis,mid).intersection(section(b,axis,mid))
        polys=[p for p in sh.get_parts(face) if p.area>.0001]
        if not polys:continue
        face=max(polys,key=lambda p:p.area)
        width=2*sh.maximum_inscribed_circle(face,tolerance=.001).length
        results.append(dict(axis='XYZ'[axis],at=round(mid,4),width=round(width,4),area=round(face.area,4)))
    return dict(overlapVolume=round(float(x.volume),5),**max(results,key=lambda z:z['area'],default=dict(width=0,area=0)))
def measure_one(n,ctx,gl):
    r=V.Rig(edited(n));o=V.Rig(original(n))
    names=[p['name'] for p in r.parts]
    changes=read(FIT/(n+'-fit.json'))['changes']
    todo=set(read(SD/(n+'-route.json'))['channels'])|set(changes)
    sk=r.skin(r.interpolate(np.array([1.,88.])))
    memo={}
    def solid(k,m=r,f=0):
        key=(k,m.sha,f)
        if key not in memo:
            p=m.parts[names.index(k)]
            if f:
                b=sk[p['bone']]
                mat=b[f]@np.linalg.inv(b[0])
                mat[:3,3]+=mat[:3,:3]@V.C-V.C
                memo[key]=solid(k,m).copy().apply_transform(mat)
            else:
                # Merge only exactly duplicated surface positions (GLB normal seams).
                v,ix=np.unique(p['v'],axis=0,return_inverse=True)
                M=sk[p['bone']][0]
                memo[key]=trimesh.Trimesh(v@M[:3,:3].T*1000+M[:3,3]-V.C,ix.ravel()[p['f']],process=False)
        return memo[key]
    def getjoint(k):
        s='L' if solid(k).bounds.mean(0)[0]>0 else 'R'
        tag=s+' '+k[-3:]
        if 'side shell' in k:return 'Rail door post '+s,1
        if 'door sleeve' in k:return 'Shoe rod sleeve '+tag,0
        if 'rod sleeve' in k:return 'Shoe door sleeve '+tag,0
        if 'rail shoe' in k:return 'Rail rail cross rod '+s+'R',0
        if 'core frame' in k:return 'Rail door post '+s,0
        if 'door post' in k:return next(a for a in names if a.startswith('Armour core frame '+('B' if s=='L' else 'A')+' G')),0
        if 'EdgeRod' in k:return 'Rail door rod '+s+' '+k.split()[0][-3:],2
        if 'door rod' in k:return ('EdgeRod'+s+k[-3:]+' plate' if n=='30' else 'Shoe hinge arm '+tag),2
        raise ValueError(k)
    kg={'11':18,'27':18,'30':19,'280':17}[n]
    force=kg*9.80665/4
    rows={}
    for k in sorted(todo):
        h,axis=getjoint(k)
        rigid=r.parts[names.index(k)]['bone']==r.parts[names.index(h)]['bone']
        rec={'mate':h,'sameBone':rigid}
        for m,label in [(o,'before'),(r,'after')]:
            if label=='after' and k not in changes and h not in changes and not k.startswith('Shoe rod sleeve'):
                rec[label]=rec['before'];continue
            a=solid(k,m);b=solid(h,m)
            assert a.is_volume and b.is_volume,k
            joints=[joint(t,b,axis) for t in a.split(only_watertight=False)]
            stats=dict(bodies=a.body_count,volume=round(float(a.volume),4),joints=joints,**thickness(ctx,gl,a))
            if not rigid:stats['sliding88']=joint(solid(k,m,1),solid(h,m,1),axis)
            if k.startswith('Shoe rod sleeve') and b.is_volume:
                stats['withBothJaws']=thickness(ctx,gl,add(a,b))
            if k.startswith('Shoe rod sleeve'):
                rod=solid('Rail door rod '+k[-5:],m)
                x,y,_=rod.bounds.mean(0)
                z=solid('Shoe door sleeve '+k[-5:],m).bounds.mean(0)[2]
                stats['axialOverlapF1']=round(float(min(rod.bounds[1,2],a.bounds[1,2])-max(rod.bounds[0,2],a.bounds[0,2])),4)
                stats['originalBoreOverlapF1']=round(float(min(rod.bounds[1,2],z+7)-max(rod.bounds[0,2],z-7)),4)
                stats['lateralSectionArea']=round(section(a,1,y).area,4)
            if 'fork' in changes.get(k,{}).get('reason',''):
                ret={}
                for lv in (['383','473'] if n=='11' else ['383']):
                    s='L' if a.bounds.mean(0)[0]>0 else 'R'
                    cy=solid('Shoe door sleeve '+s+' '+lv).bounds.mean(0)[1]+1.1
                    A=section(a,1,cy)
                    ret[lv]=dict(area=round(A.area,4),averageMPa=round(force/A.area,4) if A.area else None)
                stats['armPassage']=ret
            rec[label]=stats
        rows[k]=rec
        print(n,k,rec['before']['minWall'],rec['after']['minWall'],[j['width'] for j in rec['after']['joints']],rec['after'].get('armPassage',''))
    save(FIT/(n+'-sections.json'),dict(sha=r.sha,prior=o.sha,kg=kg,newtonsEach=force,parts=rows))
if __name__=='__main__':
    ctx=moderngl.create_standalone_context(require=430)
    gl=ctx.compute_shader(GLSL)
    for n in sys.argv[1:] or UNITS:measure_one(n,ctx,gl)
    gl.release();ctx.release()

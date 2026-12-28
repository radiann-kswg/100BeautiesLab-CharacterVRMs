"""GPU raster of the mesh surface at the 61 reference angles. Compare external masks."""
from seat import *
from scipy.ndimage import binary_fill_holes
from form import LIDS
from verify_fit import xyz
import fcl
def compare(a,tests,frames,outfile,checker=None):
    ctx=gpu()
    size=2048
    target=ctx.simple_framebuffer((size,size),components=1,dtype='f1')
    prog=ctx.program(vertex_shader="""#version 430
in vec3 pos;
uniform mat3 axes;
void main(){gl_Position=vec4(axes*pos/512.,1.);}""",fragment_shader="""#version 430
out float covered;void main(){covered=1.;}""")
    target.use()
    if checker:stats,close=checker(ctx,size)
    report=dict(device=ctx.info['GL_RENDERER'],prior=a.r.sha,pixel_mm=.5,variants={})
    for frame in frames:
        arrays={}
        def mesh(k,r):
            if r not in arrays:
                sk=r.r.skin({j:v[frame-1:frame] for j,v in r.r.raw.items()})
                arrays[r]={p['name']:fitlib.base(p,sk)[:,:3][p['f'].ravel()] for p in r.r.parts}
            return arrays[r][k]
        def setup(r,keys):
            pos=np.vstack([mesh(k,r if k in keys else a) for k in a.p])
            pos[:,1]+=C[1]-(175 if frame==1 else 380)
            buf=ctx.buffer(pos.astype('f4').tobytes())
            return buf,ctx.vertex_array(prog,[(buf,'3f','pos')])
        def view(obj):
            target.clear();obj.render()
            m=np.frombuffer(target.read(components=1,alignment=1),np.uint8).reshape(size,size)>0
            assert not any(e.any() for e in [m[0],m[-1],m[:,0],m[:,-1]])
            return m
        base=setup(a,[])
        variants={k:setup(*v) for k,v in tests.items()}
        for key,(u,keys) in tests.items():
            report['variants'].setdefault(key,dict(sha=u.r.sha,parts=keys,poses={} ))['poses'][str(frame)]=[]
        for yaw,tilt in [(j,k) for j in range(0,360,18) for k in (-25,0,25)]+[(0,90)]:
            h,t=np.radians([yaw,tilt]);right=np.array([np.cos(h),0,-np.sin(h)])
            normal=np.array([np.sin(h)*np.cos(t),np.sin(t),np.cos(h)*np.cos(t)])
            mat=np.stack([right,np.cross(normal,right),normal])
            prog['axes'].write(mat.T.astype('f4').tobytes())
            p=view(base[1]);filled=None
            for key,(_,obj) in variants.items():
                q=view(obj)
                if checker:
                    diff,outer=stats(p,q)
                else:
                    diff=int(np.count_nonzero(p!=q))
                    if diff:
                        if filled is None:filled=binary_fill_holes(p)
                        outer=int(np.count_nonzero(filled!=binary_fill_holes(q)))
                    else:outer=0
                report['variants'][key]['poses'][str(frame)].append(dict(yaw=yaw,tilt=tilt,maskPx=diff,outerPx=outer))
        for key,d in report['variants'].items():
            rows=d['poses'][str(frame)]
            print(frame,key,max(x['maskPx'] for x in rows),max(x['outerPx'] for x in rows),flush=True)
        for buf,obj in [base,*variants.values()]:obj.release();buf.release()
        log(outfile,report)
    if checker:close()
    target.release();prog.release();ctx.release()
    return report
if __name__=='__main__':
    a=unit()
    g=unit(D/'GuideBrake')
    variants={'window':(g,[win(s) for s in 'LR']),'top':(g,['V2_rail top B','V2_rail top A']),
              'lid':(unit(WORK/'lids'),LIDS)}
    compare(a,variants,[88,1],OUT/'screen-views.json')

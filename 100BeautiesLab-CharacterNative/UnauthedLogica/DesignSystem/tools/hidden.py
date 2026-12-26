# 外から一度も見えない三角形を GPU で数える。blender -b --factory-startup -P hidden.py -- <出力.json> <vrm>...
# 正射影 2600px・26方向＋、書き出し済みの各クリップから8姿勢。画素より小さい三角形は「見えない」に混ざるので、候補の上限として読む。
import sys,json,struct,time,numpy as np,gpu
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix
gpu.init()
S=2600
info=gpu.types.GPUShaderCreateInfo(); info.push_constant('MAT4','mvp'); info.vertex_in(0,'VEC3','pos'); info.fragment_out(0,'VEC4','col')
i=gpu.types.GPUStageInterfaceInfo('v'); i.flat('VEC3','c'); info.vertex_in(1,'VEC3','idc'); info.vertex_out(i)
info.vertex_source('void main(){gl_Position=mvp*vec4(pos,1.0);c=idc;}'); info.fragment_source('void main(){col=vec4(c,1.0);}')
sh=gpu.shader.create_from_info(info); off=gpu.types.GPUOffScreen(S,S,format='RGBA8')
import os
K=int(os.environ.get('DIRS',80));g=(1+5**.5)/2  # 球面にほぼ等間隔の向き
D=[np.array([np.cos(2*np.pi*k/g)*np.sqrt(1-z*z),z,np.sin(2*np.pi*k/g)*np.sqrt(1-z*z)]) for k in range(K) for z in[1-(2*k+1)/K]]
def quat(q):
    x,y,z,w=q/np.linalg.norm(q);return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def run(path):
    t0=time.time(); raw=open(path,'rb').read();n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);o0=28+n
    def get(k):
        a=d['accessors'][k];v=d['bufferViews'][a['bufferView']];dt=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]);w={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        st=v.get('byteStride',dt.itemsize*w);b=np.frombuffer(raw,'u1',st*(a['count']-1)+dt.itemsize*w,o0+v.get('byteOffset',0)+a.get('byteOffset',0))
        return np.lib.stride_tricks.as_strided(b,(a['count'],dt.itemsize*w),(st,1)).copy().view(dt).reshape(a['count'],w)
    N=d['nodes'];par={c:i for i,x in enumerate(N) for c in x.get('children',[])};sk=d['skins'][0];ib=get(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    V=[];J=[];own=[];names=[]
    for x in N:
        if 'mesh' not in x:continue
        for p in d['meshes'][x['mesh']]['primitives']:
            I=get(p['indices'])[:,0];V.append(get(p['attributes']['POSITION'])[I]);J.append(get(p['attributes']['JOINTS_0'])[I,0].astype(int));own.append(np.full(len(I)//3,len(names)));names.append(x.get('name','?')+' | '+d['materials'][p['material']]['name'])
    V=np.vstack(V).astype(float);J=np.concatenate(J);own=np.concatenate(own);T=len(own)
    ids=np.repeat(np.arange(1,T+1),3);C=(np.stack([ids&255,ids>>8&255,ids>>16&255],1)/255).astype('f')
    seen=np.zeros(T+1,bool);clips=[None]+d.get('animations',[]);log={}
    def world(tr,f):
        W={}
        def g(i):
            if i not in W:
                m=np.eye(4);k=lambda c,z:tr[i,c][min(f,len(tr[i,c])-1)] if (i,c) in tr else np.array(N[i].get(c,z),float)
                m[:3,:3]=quat(k('rotation',[0,0,0,1]));m[:3,3]=k('translation',[0,0,0]);W[i]=g(par[i])@m if i in par else m
            return W[i]
        return np.stack([g(j)@b for j,b in zip(sk['joints'],ib)])
    for c in clips:
        tr={} if c is None else {(h['target']['node'],h['target']['path']):get(c['samplers'][h['sampler']]['output']) for h in c['channels']}
        L=1 if c is None else max(len(v) for v in tr.values())
        for f in sorted({round(x) for x in np.linspace(0,L-1,1 if c is None else 8)}):
            M=world(tr,f)[J];P=(np.einsum('nij,nj->ni',M[:,:3,:3],V)+M[:,:3,3]).astype('f');cen=(P.min(0)+P.max(0))/2;r=np.linalg.norm(P-cen,axis=1).max()*1.001
            b=batch_for_shader(sh,'TRIS',{'pos':P,'idc':C})
            with off.bind():
                fb=gpu.state.active_framebuffer_get();gpu.state.depth_test_set('LESS_EQUAL');gpu.state.depth_mask_set(True);gpu.state.blend_set('NONE');gpu.state.face_culling_set('NONE');sh.bind()
                for a in D:
                    a=a/np.linalg.norm(a);up=np.array([0,0,1.]) if abs(a[1])>.9 else np.array([0,1.,0]);x=np.cross(up,a);x/=np.linalg.norm(x);y=np.cross(a,x)
                    m=np.eye(4);m[:3,:3]=np.stack([x,y,-a])/r;m[:3,3]=-m[:3,:3]@cen;m[2]=m[2]*.5;m[2,3]+=0
                    fb.clear(color=(0,0,0,1),depth=1.0);sh.uniform_float('mvp',Matrix(m.tolist()));b.draw(sh)
                    q=np.asarray(fb.read_color(0,0,S,S,4,0,'UBYTE'),dtype='u1').reshape(-1,4)
                    k=q.view('<u4')[:,0]&0xffffff;h=np.bincount(k[k>0],minlength=T+1);seen[:len(h)]|=h[:T+1]>0
    s=seen[1:];A=V.reshape(-1,3,3);area=np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1)*5e5
    parts=[(names[k],int(((own==k)&~s).sum()),int((own==k).sum())) for k in range(len(names))]
    return dict(file=path.split('/')[-1],triangles=T,hidden=int((~s).sum()),hidden_over_1mm2=int((~s&(area>1)).sum()),hidden_over_4mm2=int((~s&(area>4)).sum()),wholly_hidden_parts=[dict(part=a,triangles=c) for a,h,c in sorted(parts,key=lambda z:-z[2]) if h==c],top=[dict(part=a,hidden=h,of=c) for a,h,c in sorted(parts,key=lambda z:-z[1])[:25]],seconds=round(time.time()-t0,1))
a=sys.argv[sys.argv.index('--')+1:];R=[]
for p in a[1:]:
    r=run(p.replace('\\','/'));R.append(r);print('HID',r['file'],r['triangles'],r['hidden'],r['hidden_over_1mm2'],r['hidden_over_4mm2'],'全部見えない部品',len(r['wholly_hidden_parts']),sum(x['triangles'] for x in r['wholly_hidden_parts']),r['seconds'],'s',flush=True)
    json.dump(R,open(a[0],'w',encoding='utf8'),ensure_ascii=False,indent=1)

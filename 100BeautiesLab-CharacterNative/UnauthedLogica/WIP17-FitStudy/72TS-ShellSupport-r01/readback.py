"""Compare GLB buffers and every sampled transform to audited mesh and motion inputs."""
from assemble import *
def check(k,cache):
    path=HERE/('72TS'+k+'-ShellSupport.glb')
    buf=path.read_bytes()
    magic,ver,size,jlen,kind=struct.unpack_from('<4s4I',buf)
    assert magic==b'glTF' and size==len(buf) and kind==0x4e4f534a and ver==2
    doc=json.loads(buf[20:20+jlen])
    def view(i):
        b=doc['bufferViews'][i];p=b['byteOffset']+jlen+28
        return memoryview(buf)[p:p+b['byteLength']]
    def data(i):
        a=doc['accessors'][i]
        return np.frombuffer(view(a['bufferView']),{5125:'<u4',5126:'<f4'}[a['componentType']]).reshape(a['count'],-1)
    assert view(doc['images'][0]['bufferView'])==(cache/(k+'-stamp.png')).read_bytes()
    nodes=doc['nodes']
    assert np.allclose(Rotation.from_quat(nodes[0]['rotation']).as_matrix(),[[1,0,0],[0,0,1],[0,-1,0]])
    traces={}
    clip=doc['animations'][0]
    for c in clip['channels']:
        s=clip['samplers'][c['sampler']]
        assert s['interpolation']=='STEP'
        time=np.rint(data(s['input']).ravel()*96).astype(int)
        assert np.array_equal(time,np.r_[0:349,468:817])
        i=c['target']['node'];name=c['target']['path']
        assert name in ('weights','translation','rotation')
        traces[i,name]=data(s['output']).reshape(len(time),-1)
        assert np.max(np.abs(nodes[i][name]-traces[i,name][0]))<.00001
        assert np.array_equal(traces[i,name],traces[i,name][::-1])
    m=G.Model(k);m.pose(0)
    pose=np.load(cache/(k+'.npz'))['rows'].astype(float)
    # Every inner kinematic state on the 1/4 frame grid arises exactly once
    # on this branch. The other branch has identical data in reverse.
    assert len(nodes)==len(m.parts)+41+2*int(bool(m.track))
    tri=0;vert=0.;pos=0.;ang=0.;ribbon=0.;slide=0.
    directions=np.array([S.phase(118+i/4)[1] for i in range(349)])
    for i,node in enumerate(nodes[1:],1):
        n=node['name']
        assert 'scale' not in node
        def get(name,fallback):
            return np.array(traces[i,name][349:] if (i,name) in traces else [node.get(name,fallback)],float)
        p=get('translation',[0,0,0])*1000
        R=Rotation.from_quat(get('rotation',[0,0,0,1])).as_matrix()
        mesh=doc['meshes'][node['mesh']]['primitives']
        assert len({a['attributes']['POSITION'] for a in mesh})==1
        v=data(mesh[0]['attributes']['POSITION']).astype(float)*1000
        f=np.concatenate([data(a['indices']).reshape(-1,3) for a in mesh])
        tri+=len(f)
        j=i-1
        if j<len(m.parts):
            assert m.keys[j]==n
            pts,faces,ink=G.mesh(m,j)
            assert np.array_equal(faces,f)
            if ink:assert len(data(mesh[1]['indices']))==ink*3
            x=pose[:,j]
            u=np.minimum(np.arange(349),272)
            pos=max(pos,np.max(abs(p-x[u,0,:3])))
            ang=max(ang,np.max(abs(R-x[u,1:,:3].transpose(0,2,1))))
        elif n.startswith('Shell/'):
            sign=int(n.split('/')[1]);A=S.frame(k,sign)
            pv,faces,g=S.half_mesh();pts=pv@A.T
            assert np.array_equal(faces[np.lexsort(faces.T)],f[np.lexsort(f.T)])
            uv=data(mesh[-1]['attributes']['TEXCOORD_0'])
            assert np.max(abs(uv-(.5+pts[:,:2]*[1/148,-1/148])))<1.e-6
            slide=max(slide,np.max(abs(p-S.THROW[k]*directions[:,None]*A[:,0])))
        elif n.startswith('ShellRail/'):
            s,ix=map(int,n.split('/')[1:])
            A=S.frame(k,s);d,c=S.plates(ix);pts,faces=G.primitive('box',tuple(d))
            pts=pts@A.T
            assert np.array_equal(faces,f)
            slide=max(slide,np.max(abs(p-c@A.T-S.THROW[k]*directions[:,None]*ix/S.N*A[:,0])))
        else:
            assert n.startswith('Ribbon/')
            sign=int(n.split('/')[1])
            m.pose(0);pts,faces=G.ribbon(m.track,sign)
            assert np.array_equal(faces,f)
            w=get('weights',[])
            assert np.all(w>=0) and np.all(w<=1)
            d=[data(a['POSITION']).astype(float)*1000 for a in mesh[0]['targets']]
            goal=np.load(cache/(k+'.npz'))['ribbon'].copy()
            # Left and right ribbons retain the same vertex order across
            # their 34 mm width. Only the centreline changes side.
            if sign<0:
                goal=goal.astype(float)
                goal[:,:,0]-=goal[:,:,0].min(1,keepdims=True)+goal[:,:,0].max(1,keepdims=True)
                for q in (0,1,36,77,93,143,265,272):
                    m.pose(q*87/272)
                    assert np.max(abs(goal[q]-G.ribbon(m.track,-1)[0]))<.00005
            for q in range(273):
                ribbon=max(ribbon,np.max(abs(v+d[0]*w[q,0]+d[1]*w[q,1]-goal[q])))
            assert np.all(w[273:]==1)
        vert=max(vert,np.max(abs(pts-v)))
    assert max(vert,pos,ribbon,slide)<.0001 and ang<.000001,(vert,pos,ribbon,slide,ang)
    result=dict(key=k,glb_sha256=hashlib.sha256(buf).hexdigest(),meshes=len(nodes)-1,triangles=tri,channels=len(traces),
           samples=817,palindromic=True,max_vertex_delta_mm=vert,max_translation_delta_mm=pos,max_rotation_matrix_delta=ang,
           max_belt_delta_mm=ribbon,max_slide_delta_mm=slide)
    print(k,tri,vert,pos,ang,ribbon,slide,flush=True)
    return result
if __name__=='__main__':
    (HERE/'readback.json').write_text(json.dumps([check(k,Path(sys.argv[1])) for k in S.THROW],indent=2)+'\n','utf8')

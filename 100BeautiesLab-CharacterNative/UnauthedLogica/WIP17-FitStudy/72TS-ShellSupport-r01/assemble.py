"""Compose the real head and r04 mechanism, guide plates and two shells.
Output units are metres. Every rigid mesh has one transform and no scale track.
Belt centreline and local bends come from geometry.ribbon (r04).
"""
import sys, json, struct, hashlib, math, os
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'Normal-72TS-Roundtrip-r04')]
import shell as S
import geometry as G
def build(k,cache):
    report=json.loads((HERE/(k+'-audit.json')).read_text('utf8'))
    def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    for f in (HERE/'shell.py',G.D/'motion.py',G.D/'geometry.py',HERE/'audit.py'):
        assert report['sources'][f.name]==hashfile(f)
    data=np.load(cache/(k+'.npz'))
    assert str(data['source'])==report['sources']['motion.py']
    X=data['rows']
    assert X.shape[0]==273
    m=G.Model(k);m.pose(0)
    # At the start and end there are 76 quarter-frame intervals for the shell.
    # Keys from the normal hold are condensed to its endpoints.
    u=np.r_[np.arange(348,-1,-1),np.arange(349)]
    times=np.r_[np.arange(349),np.arange(468,817)]/96.
    body=np.minimum(u,272)
    opened=np.array([S.phase(1.+i/4.)[1] for i in range(817) if i<=348 or i>=468])
    assert len(opened)==len(u) and len(u)==len(times)
    buf=bytearray();views=[];acc=[];nodes=[];meshes=[];samplers=[];channels=[]
    def put(data,idx=False):
        data=np.ascontiguousarray(data,'<u4' if idx else '<f4')
        assert np.isfinite(data).all()
        kind='SCALAR' if data.ndim==1 else 'VEC'+str(data.shape[1])
        a=dict(bufferView=len(views),componentType=5125 if idx else 5126,count=len(data),type=kind,
            min=np.atleast_1d(data.min(0)).tolist(),max=np.atleast_1d(data.max(0)).tolist())
        views.append(dict(buffer=0,byteOffset=len(buf),byteLength=data.nbytes))
        buf.extend(data.tobytes());acc.append(a)
        return len(acc)-1
    mats=[];colors=dict(G.COLORS,pearl='#eef1ef',lining='#445563',trim='#2d4655',band='#dd9a70',shoe='#9a6545',ShohBai='#eef1ef')
    for n,s in colors.items():
        color=[int(s[j:j+2],16)/255 for j in (1,3,5)]
        mats.append(dict(name=n,doubleSided=True,pbrMetallicRoughness=dict(
             baseColorFactor=[c**2.2 for c in color]+[1.],metallicFactor=.35 if n in ('trim','gold','steel','band','lining','mist') else .08,roughnessFactor=.38)))
    mats[-1]['pbrMetallicRoughness']['baseColorTexture']={'index':0}
    nodes.append(dict(name='72TS'+k+' ShellSupport r01',rotation=Rotation.from_euler('x',-90,degrees=True).as_quat().tolist()))
    t=put(times);names=list(colors)
    def add(name,v,f,groups,P,Q=None,delta=None):
        pi=put(v*.001);prims=[]
        for mat,ids in groups:
            prim=dict(attributes=dict(POSITION=pi),material=names.index(mat),indices=put(f[ids].reshape(-1),True))
            if mat=='ShohBai':
                prim['attributes']['TEXCOORD_0']=put(.5+v[:,:2]*[1/148,-1/148])
            if delta is not None:prim['targets']=[dict(POSITION=put(a*.001)) for a in delta[0]]
            prims.append(prim)
        mesh=dict(name=name,primitives=prims)
        node=dict(name=name,mesh=len(meshes))
        def path(n,T):
            node[n]=T[0].tolist()
            if np.max(abs(T-T[0]))<1e-9:return
            channels.append(dict(sampler=len(samplers),target=dict(node=len(nodes),path=n)))
            samplers.append(dict(input=t,output=put(T.ravel() if n=='weights' else T),interpolation='STEP'))
        if P is not None:path('translation',P*.001)
        if Q is not None:path('rotation',Q)
        if delta is not None:
            mesh['weights']=[0.,0.]
            path('weights',delta[1][body])
        nodes.append(node);meshes.append(mesh)
    assert len(m.parts)==X.shape[1]
    for i,(n,d,c,R,mat,g) in enumerate(m.parts):
        p,f,ink=G.mesh(m,i)
        layers=[(G.paint(n,mat),slice(None,len(f)-ink))]
        if ink:layers.append(('ink',slice(-ink,None)))
        q=Rotation.from_matrix(X[:,i,1:,:3].transpose(0,2,1)).as_quat()
        add(n,p,f,layers,X[body,i,0,:3],q[body])
    if m.track:
        w=np.array([[G.smooth(x,7,21),G.smooth(x,21,42)] for x in np.linspace(0,87,len(X))])
        for sign in (1,-1):
            m.pose(0);v,f=G.ribbon(m.track,sign)
            m.pose(21);a,_=G.ribbon(m.track,sign)
            m.pose(42);b,_=G.ribbon(m.track,sign)
            if sign==1:
                err=np.max(np.abs(v+w[:,0,None,None]*(a-v)+w[:,1,None,None]*(b-a)-data['ribbon']))
                assert err<.0001,err
            add('Ribbon/'+str(sign),v,f,[('graphite',slice(None))],None,delta=([a-v,b-a],w))
    for i,(name,d,c,A,mat,g) in enumerate(S.runners(k)):
        v,f=G.primitive('box',tuple(d));ix=i%(S.N+1)
        P=c+opened[:,None]*S.THROW[k]*ix/S.N*A[:,0]
        add(name,v@A.T,f,[(mat,slice(None))],P)
    v,f,g=S.half_mesh()
    cap=(v[f,2].min(1)>315.) & (np.linalg.norm(v[f]-S.ORIGIN,axis=2).min(1)>S.R_OUT-1.e-7)
    # The boundary lies outside both the ink and the seam. No offset layer.
    assert cap.any() and np.all(np.isin(g[cap],[0,2,3]))
    g[cap]=5
    for sign in (-1,1):
        A=S.frame(k,sign);P=opened[:,None]*S.THROW[k]*A[:,0]
        add('Shell/'+str(sign),v@A.T,f,[(mat,g==j) for j,mat in enumerate(('pearl','lining','trim','band','shoe','ShohBai'))],P)
    nodes[0]['children']=list(range(1,len(nodes)))
    assert not any('scale' in n for n in nodes)
    img=(cache/(k+'-stamp.png')).read_bytes()
    assert img.startswith(b'\x89PNG') and len(buf)%4==0
    views.append(dict(buffer=0,byteOffset=len(buf),byteLength=len(img)))
    buf.extend(img);buf.extend(b'\0'*(-len(img)%4))
    gltf=dict(images=[dict(bufferView=len(views)-1,mimeType='image/png',name='ShohBai '+k)],
        textures=[dict(sampler=0,source=0)],samplers=[dict(wrapS=33071,wrapT=33071,magFilter=9729,minFilter=9987)],
        asset=dict(version='2.0',generator='72TS ShellSupport r01'),scene=0,scenes=[dict(nodes=[0])],
        nodes=nodes,meshes=meshes,materials=mats,accessors=acc,bufferViews=views,
        buffers=[dict(byteLength=len(buf))],animations=[dict(name='Core_Normal_Core_24fps',channels=channels,samplers=samplers)])
    j=json.dumps(gltf,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
    file=HERE/('72TS'+k+'-ShellSupport.glb')
    file.write_bytes(struct.pack('<4sIIII',b'glTF',2,len(j)+len(buf)+28,len(j),0x4e4f534a)+j+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
    print(k,len(meshes),len(channels),len(buf),hashfile(file)[:12],flush=True)
if __name__=='__main__':
    for k in S.THROW:build(k,Path(sys.argv[1]))

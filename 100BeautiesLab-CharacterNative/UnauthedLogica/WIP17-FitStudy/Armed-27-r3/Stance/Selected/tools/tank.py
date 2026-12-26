"""Build the approved ID1 B deck, rigid running gear and independent travel loop."""
from pathlib import Path
import sys, json
from collections import defaultdict
import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'TankID1'))
from tracks import model, hardware, profile, lengths, pitch, links, at
from parts import File, path, sha, bones, m as original
from packet import digest
from scipy.spatial.transform import Rotation
dest=root/'755IU-ID1'
prefix='755IU-ID1-Armored-'
steps=links*4
# All track joints are siblings. No deformed belt, constraints or scale animation.
def travel():
    # Interpolating the unit normals avoids changing direction in abrupt steps
    # where the straight portion meets an end wheel.
    d=np.arange(steps)*pitch/4
    a=np.vstack([at(s) for s in d])
    v=np.vstack([np.interp(d,lengths,np.r_[c,c[0]]) for c in profile[:,2:].T])
    angle=np.arctan2(v[0],v[1])
    # On entry to the contact patch the toe of the raised pad reaches
    # the floor before the middle. Roll around this edge, without scaling.
    rise=26*(-np.cos(angle))+20*np.abs(np.sin(angle))
    rise+=np.where(np.abs(np.sin(angle))>1e-6,.09,0)
    a[:,1]=np.maximum(a[:,1],rise)
    assert np.min(abs(np.diff(np.unwrap(angle))))<1e-8
    mounts={}
    for side,sign in [('Port',1),('Starboard',-1)]:
        for k in range(links):
            j=(np.arange(steps+1)+4*k)%steps
            zy=a[j]
            xyz=np.c_[np.full(len(j),770*sign),zy[:,1],zy[:,0]]
            q=np.unwrap(angle[j]);q-=q[0]
            mounts[side+'Shoe%02d'%k]=(xyz,q)
        # Closing on full turns prevents a discontinuity when looping the clip.
        # These rates are for in-place preview, not a drivetrain simulation.
        for part,centres,h,turns in [('Roller',np.linspace(-870,990,7),149,8),
                                    ('End',[-1130,1250],254,7),('Guide',[-655,60,775],337,18)]:
            for k,z in enumerate(centres):
                mounts[side+part+'%02d'%k]=(np.array([[770*sign,h,z]]),np.linspace(0,turns*2*np.pi,steps+1))
    return mounts

def emit(m,rig):
    # The bind matrices and two original clips precede the socket PNG. Keep all
    # material numbers, expression references and the original humanoid tree.
    assert m.joints==list(range(40)) and len(m.doc['images'])==1
    image=m.doc['images'][0]['bufferView']
    assert image==17 and m.doc['accessors'][17]['bufferView']==18
    d=m.doc
    old_ib=m.get(m.skin['inverseBindMatrices'])
    pivots=np.vstack([xyz[0] for xyz,q in rig.values()])*.001
    hips=-old_ib[0,12:15]
    inv=np.tile(np.eye(4).reshape(1,16),(len(rig),1))
    inv[:,12:15]=-pivots
    imageEnd=d['bufferViews'][image]['byteOffset']+d['bufferViews'][image]['byteLength']
    del m.nodes[len(m.joints):]
    d['meshes']=[]
    d['scenes'][0]['nodes']=[0]
    m.bin=m.bin[:imageEnd]
    del d['accessors'][image:]
    del d['bufferViews'][image+1:]
    # Grow only the first view, no stale geometry/accessors in the result.
    extra=inv.astype('<f4').tobytes()
    length=d['bufferViews'][0]['byteLength']
    m.bin[length:length]=extra
    d['bufferViews'][0]['byteLength']+=len(extra)
    for view in d['bufferViews'][1:]:view['byteOffset']+=len(extra)
    d['accessors'][0]['count']+=len(rig)
    assert np.allclose(m.get(0)[:40],old_ib)
    anim=dict(name='TrackDrive',channels=[],samplers=[])
    d['animations'].append(anim)
    time=m.put((np.arange(steps+1)/24).reshape(-1,1),bounds=True)
    sidecar=dict(model=prefix[:-1],frames=steps+1,fps=24,tracks=[])
    for i,(key,(xyz,angle)) in enumerate(rig.items()):
        ix=len(m.nodes)
        m.nodes[0]['children'].append(ix)
        m.nodes.append(dict(name=key,translation=(pivots[i]-hips).tolist()))
        m.joints.append(ix)
        m.lut[key]=ix
        def channel(kind,data,conversion):
            rot=kind=='rotation'
            anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=ix,path=kind)))
            anim['samplers'].append(dict(input=time,output=m.put(data),interpolation='LINEAR'))
            arr=(data*conversion).round(8).reshape(-1).tolist()
            sidecar['tracks'].append(dict(bone=key,rotation=rot,data=arr))
        if len(xyz)>1:channel('translation',xyz*.001-hips,[-1,1,1])
        q=np.zeros((len(angle),4))
        q[:,0]=np.sin(angle*.5);q[:,3]=np.cos(angle*.5)
        assert np.min(np.sum(q[1:]*q[:-1],1))>.95
        channel('rotation',q,[1,-1,-1,1])
    return sidecar

def surfaces(m):
    pieces=model('Track')
    split=len(pieces)-len(list(hardware()))
    names=set()
    uv_sources={mesh['name']:mesh['primitives'][0] for mesh in original.doc['meshes']
                if 'TEXCOORD_0' in mesh['primitives'][0]['attributes']}
    for i,(key,j,mat,xyz,n,tri,custom) in enumerate(pieces):
        if key in names:key=key+' '+str(i)
        names.add(key)
        weights=np.full((len(xyz),4),0,dtype='u2')
        weights[:,0]=j
        if i>=split:
            side='Port' if key.startswith('Port') else 'Starboard'
            part=key[len(side):].split()[0]
            count={'Tread':72,'Pin':72,'Roller':7,'Guide':3,'End':2,'Bolt':1}.get(part)
            if count:
                group={'Tread':'Shoe','Pin':'Shoe','Bolt':'End'}.get(part,part)
                joints=[m.lut[side+group+'%02d'%k] for k in range(count)]
                assert len(xyz)%count==0 and np.array_equal(tri.ravel(),np.arange(len(xyz)))
                weights[:,0]=np.repeat(joints,len(xyz)//count)
                # Match the tangent at the exact link centre, including the join
                # between a straight run and an arc. This is a rigid rest rotation.
                if group=='Shoe':
                    xyz=xyz.copy();n=n.copy()
                    for k in range(count):
                        point=at(k*pitch)
                        t=at(k*pitch+1)-at(k*pitch-1)
                        normal=np.array([np.interp(k*pitch,lengths,np.r_[c,c[0]]) for c in profile[:,2:].T])
                        correction=np.arctan2(*normal)+np.arctan2(t[1],t[0])
                        r=Rotation.from_rotvec([correction,0,0])
                        sl=slice(len(xyz)*k//count,len(xyz)*(k+1)//count)
                        pivot=np.array([0,point[1],point[0]])
                        centre=m.nodes[joints[k]]['translation'][1]*1000+m.nodes[0]['translation'][1]*1000
                        xyz[sl]=r.apply(xyz[sl]-pivot)+pivot+[0,centre-point[1],0]
                        n[sl]=r.apply(n[sl])
        assert (np.ptp(weights[tri,0],axis=1)==0).all()
        attrs=dict(POSITION=m.put(xyz*.001,bounds=True),NORMAL=m.put(n),JOINTS_0=m.put(weights,5123),
                   WEIGHTS_0=m.put(np.tile([1.,0,0,0],(len(xyz),1))))
        if key in uv_sources:
            src=uv_sources.pop(key)
            assert np.array_equal(tri.ravel(),original.get(src['indices']).ravel())
            assert np.allclose(xyz,original.get(src['attributes']['POSITION'])*1000-[0,56,0],atol=.0001)
            # The base packet writer supports scalar, vec3, vec4 and mat4.
            tex=original.get(src['attributes']['TEXCOORD_0'])
            uv=m.put(tex.reshape(-1,1))
            m.doc['accessors'][uv].update(type='VEC2',count=len(tex))
            attrs['TEXCOORD_0']=uv
        m.doc['scenes'][0]['nodes'].append(len(m.nodes))
        m.nodes.append(dict(name=key,skin=0,mesh=len(m.doc['meshes'])))
        m.doc['meshes'].append(dict(name=key,primitives=[dict(material=mat,attributes=attrs,indices=m.put(tri.reshape(-1,1),5125))]))
    assert len(names)==len(pieces) and not uv_sources

def build():
    rig=travel()
    m=File(path)
    drive=emit(m,rig)
    surfaces(m)
    dest.mkdir(exist_ok=True)
    output=dest/path.name
    scratch=root.parents[5]/'.cache/stance-selected/id1'
    scratch.mkdir(parents=True,exist_ok=True)
    tmp=scratch/path.name
    m.write(tmp)
    v=File(tmp)
    for k in ['extensions','materials','textures','images']:
        assert original.doc.get(k)==v.doc.get(k)
    assert original.doc['animations']==v.doc['animations'][:2]
    for i in range(1,17):assert np.array_equal(original.get(i),v.get(i))
    p=[];tris=0;uv={}
    for obj in v.doc['meshes']:
        pr,=obj['primitives']
        a=pr['attributes']
        if 'emissiveTexture' in v.doc['materials'][pr['material']]:
            uv[obj['name']]=v.get(a['TEXCOORD_0'])
        w=v.get(a['WEIGHTS_0'])
        j=v.get(a['JOINTS_0'])
        assert np.all(w==[1,0,0,0]) and j.max()<len(v.joints)
        ix=v.get(pr['indices']).ravel()
        x=v.get(a['POSITION'])
        assert np.isfinite(x).all() and ix.max()<len(x)
        tris+=len(ix)//3
        p.append(x)
    assert len(uv)==4
    for mesh in original.doc['meshes']:
        if mesh['name'] in uv:
            assert np.array_equal(uv[mesh['name']],original.get(mesh['primitives'][0]['attributes']['TEXCOORD_0']))
    xyz=np.vstack(p)*1000
    assert abs(xyz[:,1].max()-1510)<.01 and abs(xyz[:,1].min())<.05
    assert tris==230948 and len(v.joints)==208 and len(v.doc['materials'])==34
    if output.exists() and digest(output)!=digest(tmp):raise FileExistsError(output)
    output.write_bytes(tmp.read_bytes())
    for name in ['tray','cycle','lights']:
        f=path.parent/(prefix+name+'.json')
        (dest/f.name).write_bytes(f.read_bytes())
    (dest/(prefix+'drive.json')).write_text(json.dumps(drive,separators=(',',':'))+'\n',encoding='utf8')
    info=dict(source=sha,output=digest(tmp),triangles=tris,bones=len(v.joints),materials=len(v.doc['materials']),
              boundsMm=np.array([xyz.min(0),xyz.max(0)],float).round(4).tolist(),pitchMm=pitch,
              frames=steps+1,linksPerSide=links)
    (dest/'tracked.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf8')
    print(info)
if __name__=='__main__':build()

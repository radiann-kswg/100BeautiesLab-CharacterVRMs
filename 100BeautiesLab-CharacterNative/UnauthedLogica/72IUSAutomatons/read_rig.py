"""Decode only the saved GLB and Unity tracks. No Blender source needed."""
from vrm_io import *
from collections import defaultdict

class Rig:
    def __init__(self,num,armed):
        d,model,path,_=info(num,armed)
        g,get=load(path); self.g=g
        ext=g['extensions']['VRMC_vrm']
        ref=(load(ROOT/'Armed'/('72IUS'+num)/path.name)[0] if armed else js(TN))['extensions']['VRMC_vrm']
        assert ext['specVersion']=='1.0' and ext['humanoid']==ref['humanoid']
        assert ext['meta']==dict(ref['meta'],name=model,version=version(armed,num))
        nodes=g['nodes']; names=[n['name'] for n in nodes]
        skin=g['skins'][0];self.names=names[:-1]
        assert skin['joints']==list(range(len(nodes)-1)) and len(set(names))==len(nodes)
        assert all('scale' not in n and 'matrix' not in n for n in nodes)
        assert sorted(i for n in nodes for i in n.get('children',[]))==list(range(1,len(nodes)-1))
        ibm=get(skin['inverseBindMatrices']).astype(float).reshape(-1,4,4).transpose(0,2,1)
        assert np.max(abs(world(nodes,{})[:-1]@ibm-np.eye(4)))<1e-6
        self.ibm=ibm
        self.geom=defaultdict(list)
        self.joints={}
        for pr in g['meshes'][0]['primitives']:
            a=pr['attributes'];v=get(a['POSITION']);n=get(a['NORMAL']);j=get(a['JOINTS_0']);w=get(a['WEIGHTS_0'])
            assert (w==[1,0,0,0]).all() and j.max()<len(ibm) and len(v)==len(n)==len(j)==len(w)
            assert np.max(abs(np.linalg.norm(n,axis=1)-1))<1e-5
            tri=get(pr['indices']).reshape(-1,3).astype('i')
            off=0;end=0
            for name,start,count,nt,slot in pr['extras']['parts']:
                assert start==end
                end=start+count
                f=tri[off:off+nt]-start; off+=nt
                assert f.min()==0 and f.max()<count and np.unique(f).size==count
                k=int(j[start,0]);assert np.all(j[start:end,0]==k) and self.joints.setdefault(name,k)==k
                self.geom[name].append((v[start:end].astype(float),n[start:end],f,pr['material'],slot))
            assert off==len(tri) and end==len(v)
        self.clips={};self.files=[path]
        for label,frames in samples(num,armed).items():
            file=d/(model+'-'+label+'.json'); self.files.append(file)
            c=js(file);assert c['fps']==24 and c['frames']==len(frames)
            assert file.stem==c['model']+'-'+('motion' if label=='steer-motion' else label)
            anim=next(a for a in g['animations'] if a['name']=={'motion':'CoreDeploy','steer-motion':'Steering'}.get(label,label))
            table={}
            for tr in c['tracks']:
                k='rotation' if tr['rotation'] else 'translation'
                arr=np.array(tr['data'],dtype='f').reshape(len(frames),-1)*reflect(k)
                if tr['rotation']:assert np.max(abs(np.linalg.norm(arr,axis=1)-1))<1e-6
                table[names.index(tr['bone']),k]=arr
            assert len(table)==len(anim['channels'])==2*(len(nodes)-20)
            for ch in anim['channels']:
                sm=anim['samplers'][ch['sampler']];t=ch['target']
                assert np.array_equal(get(sm['input']).ravel(),np.asarray(np.arange(len(frames))/24,'f'))
                assert np.array_equal(get(sm['output']),table[t['node'],t['path']])
            self.clips[label]=np.array([world(nodes,{k:v[f] for k,v in table.items()})[:-1] for f in range(len(frames))])
        if armed:
            lights=d/(model+'-lights.json');self.files.append(lights)
            assert js(lights)==dict(model=model,frames=96,fps=24,expressions=[],weights=[[] for _ in range(96)])
            tray,cycle=self.clips['tray'],self.clips['cycle']
            assert np.array_equal(tray,tray[::-1]) and np.array_equal(tray[0],cycle[0]) and np.array_equal(cycle[-1],cycle[0])
            hold=90 if num.startswith('6') else 87
            assert (tray[hold:205-hold]==tray[hold]).all()
            socket=self.names.index('DockSocket')
            delta=tray[:,socket,:3,3]-tray[0,socket,:3,3]
            assert np.max(abs(delta[:,0:2]))<1e-6
            assert abs(delta[hold,2]+{'8214':.432,'8216':.54}.get(num,.288))<1e-6
            self.poses=np.concatenate([tray,cycle] if num.startswith('6') else [cycle,tray])
        else:
            m=self.clips['motion']
            assert np.array_equal(m[:88],m[:-89:-1]) and np.all(m[87:118]==m[87])
            self.poses=m
            if 'steer-motion' in self.clips:
                s=self.clips['steer-motion']
                assert (s[96:]==m[87]).all() and (s[0]==m[87]).all()
                self.poses=np.concatenate([m[:87],s[:97],m[118:]])
        self.skin=self.poses@ibm
        assert np.max(abs(self.skin[0 if armed else 87]-np.eye(4)))<1e-6


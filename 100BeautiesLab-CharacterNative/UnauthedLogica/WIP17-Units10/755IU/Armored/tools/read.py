"""Decode the saved GLB directly for both measurement and photography."""
from source import *
class Model:
    def __init__(self):
        raw=path('WIP.vrm').read_bytes()
        self.doc,self.get=decode(path('WIP.vrm'))
        d=self.doc
        self.ext=d['extensions']['VRMC_vrm']
        off=28+struct.unpack_from('<I',raw,12)[0]
        def fetch(idx):
            a=d['accessors'][idx];view=d['bufferViews'][a['bufferView']]
            return np.frombuffer(raw,'<f4',2*a['count'],off+view['byteOffset']).reshape(-1,2)
        view=d['bufferViews'][d['images'][0]['bufferView']]
        start=off+view['byteOffset']
        self.image=raw[start:start+view['byteLength']]
        self.nodes=d['nodes']
        skin,=d['skins']
        self.keys=skin['joints']
        self.inv={i:M(mat.reshape(4,4).T.tolist()) for i,mat in zip(self.keys,self.get(skin['inverseBindMatrices']))}
        self.parents={j:i for i,n in enumerate(self.nodes) for j in n.get('children',[])}
        self.anim={}
        for clip in d['animations']:
            tracks={}
            for c in clip['channels']:
                prop=c['target']['path']
                assert prop in ('rotation','translation')
                samp=clip['samplers'][c['sampler']]
                times=self.get(samp['input']).ravel()
                arr=self.get(samp['output'])
                assert np.max(abs(times*24-np.arange(len(arr))))<.0001 and samp['interpolation']=='LINEAR'
                if prop=='rotation':assert np.max(abs(np.linalg.norm(arr,axis=1)-1))<1e-6
                tracks[c['target']['node'],prop]=arr
            self.anim[clip['name']]=tracks
        self.parts={}
        for n in self.nodes:
            if 'mesh' not in n:continue
            p,=d['meshes'][n['mesh']]['primitives']
            assert n['skin']==0 and 'targets' not in p
            a=p['attributes']
            assert np.all(self.get(a['WEIGHTS_0'])==[1,0,0,0])
            idx,=np.unique(self.get(a['JOINTS_0'])[:,0])
            def vec(k):return self.get(a[k])[:,[0,2,1]]*[1,-1,1]
            self.parts[n['name']]=(int(self.keys[idx]),vec('POSITION'),self.get(p['indices']).reshape(-1,3),
                p['material'],vec('NORMAL'),fetch(a['TEXCOORD_0']) if 'TEXCOORD_0' in a else None)
        self.lights=json.loads(path('lights.json').read_text())
    def matrices(self,clip,frame):
        world={};res={}
        tracks=self.anim[clip]
        c=M(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
        for j in self.keys:
            n=self.nodes[j]
            pos=tracks[j,'translation'][frame-1] if (j,'translation') in tracks else n['translation']
            q=tracks[j,'rotation'][frame-1] if (j,'rotation') in tracks else (0,0,0,1)
            world[j]=world.get(self.parents.get(j),M.Identity(4))@tr(pos,Q((q[3],*q[:3])).normalized())
            res[j]=np.array(c@world[j]@self.inv[j]@c.transposed())
        return res
    def colors(self,weights):
        mats=self.doc['materials']
        initial={'color':np.array([m['pbrMetallicRoughness']['baseColorFactor'] for m in mats],float),
                 'emissionColor':np.array([m['emissiveFactor'] for m in mats],float)}
        result={key:v.copy() for key,v in initial.items()}
        for name,weight in zip(self.lights['expressions'],weights):
            if not weight:continue
            for item in self.ext['expressions']['custom'][name]['materialColorBinds']:
                key,i=item['type'],item['material']
                base=initial[key][i]
                result[key][i]+=(item['targetValue'][:len(base)]-base)*weight
        return result['color'],result['emissionColor']

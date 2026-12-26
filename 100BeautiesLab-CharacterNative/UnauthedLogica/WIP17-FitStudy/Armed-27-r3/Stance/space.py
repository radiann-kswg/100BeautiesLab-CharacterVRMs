"""Extra and relocated surfaces of the static blockouts versus the existing moving parts.
Run once with project Python, then from Blender for triangle BVH intersection.
"""
from pathlib import Path
import hashlib,json,sys
import numpy as np
here=Path(__file__).resolve().parent
cache=Path('.cache/wip17/detail27')
sys.dont_write_bytecode=True
sys.path.insert(0,str(here))
units=['LE2','LR1','89','189']
def file(unit):return cache/('stanceP' if unit.isnumeric() else 'stanceH')
def prepare():
    from review import assets,File,poses
    for unit in units:
        tag=('7274IS' if unit.isnumeric() else '755IU-')+unit
        path,=assets.glob('*/Armed/'+tag+'/*.vrm')
        m=File(path);parts={}
        for mesh in m.doc['meshes']:
            for p in mesh['primitives']:
                a=p['attributes'];j=m.get(a['JOINTS_0'])[:,0]
                assert j.min()==j.max() and np.allclose(m.get(a['WEIGHTS_0'])[:,0],1)
                parts.setdefault(j[0],[]).append(m.get(a['POSITION'])[m.get(p['indices']).ravel()])
        data={'sha':np.array(hashlib.sha256(path.read_bytes()).hexdigest())}
        for c in m.doc['animations']:
            if c['name'] not in ('CoreTray','GuestDock'):continue
            x=poses(m,c)
            for j,v in parts.items():
                if abs(x[:,j]-x[:1,j]).max()<1e-6:continue
                key=c['name']+'/'+m.nodes[m.joints[j]]['name']
                data[key+'/mat']=x[:,j]
                data[key+'/v']=np.vstack(v)
        np.savez(cache/'swivel'/(unit+'-rig.npz'),**data)

def bvh(unit):
    sys.path.insert(0,str(here.parents[1]/'LD1-fold/Receiver'))
    from audit import pairs,group,posed,capture,fittings
    def body(mat,v):
        m=mat.copy();m[:,:3,3]*=1000
        v,ids=np.unique(v.reshape(-1,3),axis=0,return_inverse=True)
        return group(m,1000*v,ids.reshape(-1,3))
    def overlap(rig,grouping,raw,factor=(1,1,1)):
        a={}
        for key,tri in new.items():
            if tri.size:
                a[key]=body(rig,tri*factor)
        return pairs(a,grouping,raw)
    q=np.load(cache/'swivel'/(unit+'-rig.npz'))
    d={'source':str(q['sha'])}
    for variant in 'AB':
        p=file(unit)/(unit+'-'+variant+'.npz')
        import io
        new=dict(np.load(io.BytesIO(p.read_bytes())))
        if variant=='B' and unit.isnumeric():
            # Torso, tray, hatch and core translate as a group. Ignore the
            # pre-existing surfaces that move with the body, including the tray.
            new={'new':new['new']-np.array([0,0,{'89':.210,'189':.165}[unit]])}
        r=d[variant]={}
        for clip in ('CoreTray','GuestDock'):
            path={}
            for k in q:
                if not k.startswith(clip+'/') or not k.endswith('/mat'):continue
                mat=q[k];path[k.split('/')[1]]=body(mat,q[k[:-3]+'v'])
            if path:
                count=len(mat)
                r[clip]=dict(frames=count,moving=sorted(path),hits=overlap(np.tile(np.eye(4),(count,1,1)),path,{'f':np.arange(1,count+1)}))
        if not unit.isnumeric():
            keys=(capture/(unit+'.txt')).read_text(encoding='utf-8-sig').splitlines()
            raw=np.fromfile(capture/(unit+'.bin'),dtype=[('f','<i4'),('h','<i4'),('w','<f4',(len(keys),3,4))])
            w=np.tile(np.eye(4),(len(raw),len(keys),1,1));w[:,:,:3,:]=raw['w']
            host,h,_=posed(unit,'host',keys,w,True)
            assert h==d['source']
            guest,g,_=posed('LD1','LD1',keys,w)
            assert g==json.loads((here.parents[1]/'LD1-fold/Swivel/Unity'/(unit+'-vs-LD1.json')).read_bytes())['guestSha256']
            root=host['chest'][0].copy();root[:,:3,3]*=.001
            arm={k:v for k,v in host.items() if k in ('rightHand','rightLowerArm','rightUpperArm','GunSocketR')}
            r['pickup']=dict(samples=len(raw),ld1=g,receiver=sorted(arm),hits=overlap(root,{**arm,**{'LD1.'+k:v for k,v in guest.items()},**fittings(keys,w)[0]},raw,[-1,1,1]))
        print(unit,variant,{k:list(v['hits']) for k,v in r.items()},flush=True)
    (file(unit)/(unit+'-space.json')).write_text(json.dumps(d,indent=1)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':
    if '--' in sys.argv:
        for n in sys.argv[sys.argv.index('--')+1:] or units:bvh(n)
    else:prepare()

"""Machine only hidden guide features. All dimensions are F1 glTF mm about the core."""
from fitlib import *

def box(x,y,z,dx,dy,dz):
    return trimesh.creation.box([dx,dy,dz]).apply_translation([x,y,z])
def add(*b):return trimesh.boolean.union(b,engine='manifold')
def cut(*b):return trimesh.boolean.difference(b,engine='manifold')
def shape(r,sk,i):
    p=r.parts[i]
    return metal(base(p,sk)[p['f']])
def make(n,root):
    r=V.Rig(original(n)); f=V.File(original(n))
    assert r.sha==read(SD/(n+'-support.json'))['sha']
    sk=r.skin({k:v[:1] for k,v in r.raw.items()})
    N=[p['name'] for p in r.parts]
    mids=[x['mesh'] for x in f.nodes if 'mesh' in x]
    changes={}
    def mesh(k):return shape(r,sk,N.index(k))
    def replace(k,y,reason):
        i=N.index(k); p=r.parts[i]; K=sk[p['bone']][0]
        assert k not in changes and y.is_volume and y.body_count==1,(k,y.is_volume,y.body_count)
        v=surface(y).reshape(-1,6)
        pos=(v[:,:3]+V.C-K[:3,3])@K[:3,:3]*.001
        vals,index=np.unique(np.c_[pos,v[:,3:]@K[:3,:3]].astype('f4'),axis=0,return_inverse=True)
        prim=f.doc['meshes'][mids[i]]['primitives'][0]; a=prim['attributes']
        assert set(a)=={'POSITION','NORMAL','JOINTS_0','WEIGHTS_0'}
        a.update(POSITION=f.put(vals[:,:3],bounds=True),NORMAL=f.put(vals[:,3:]),
                 WEIGHTS_0=f.put(np.tile([1,0,0,0],(len(vals),1))),
                 JOINTS_0=f.put(np.tile([f.joints.index(p['bone']),0,0,0],(len(vals),1)),5123))
        prim['indices']=f.put(index.ravel(),5125)
        changes[k]=dict(reason=reason,volumeRatio=round(float(y.volume/mesh(k).volume),6))
    for side,s in [('L',1),('R',-1)]:
        post='Rail door post '+side
        frame=next(k for k in N if k.startswith('Armour core frame '+('B' if s==1 else 'A')+' G'))
        pillars={k:mesh(k) for k in [frame,post]}
        if n=='30':
            plate=next(k for k in N if k.startswith('Armour side shell'+str(s)+' G'))
            replace(plate,add(mesh(plate),box(s*98,100,-89,10,3,3)),'upper sliding land')
        for lv in (['400','490'] if n=='30' else ['383','473']):
            key=side+' '+lv
            rod='Rail door rod '+key
            sleeve='Shoe rod sleeve '+key
            x,y,z=mesh('Shoe door sleeve '+key).bounds.mean(0)+[s*7,0,0]
            if n=='30':
                # Preserve the original plate gap. Adding an internal tenon would
                # introduce a new ungrouped same-bone contact throughout the clip.
                if lv=='490':
                    replace(rod,cut(mesh(rod),box(x,y,-35.6,15,15,100)),'upper stop')
                continue
            if lv=='473' or n!='11':
                stop=-76 if n=='11' else (-77.6 if lv=='383' else -85)
                replace(rod,cut(mesh(rod),box(x,y,stop+50,15,15,100)),'stop')
            ext=5.35 if lv=='473' and n!='11' else 0.
            web=box(x+s*3.95,y,z,1.86,8.8,12.0)
            # Extend the tapered contact into each existing jaw. Keep space
            # over the upper seat for the travelling rail shoe.
            pads=[box(x-1.425*s,y+d*(4.095+end)/2,z,4.65,end-4.095,14)
                  for d,end in [(-1,6.25),(1,5.45 if lv=='473' else 6.25)]]
            b=add(mesh(sleeve),web,*pads)
            if ext:b=add(b,box(x+s*4.06,y,z-6.5-ext/2,2.06,2.4,ext+1))
            replace(sleeve,b,'bearing web and jaw pads'+(' and rear land' if ext else ''))
            if lv=='473' and n!='11':
                shoe='Shoe rail shoe '+side+'R'
                replace(shoe,cut(mesh(shoe),box(x+s*1.8,y-1.8,z,10,10,22)),'rail corner relief')
                continue
            for k,q in pillars.items():
                # Relative arm travel in Y is [0,2.206]. The opening is 10.8 high.
                cy=y+1.1;cx=mesh(k).bounds.mean(0)[0]
                notch=box(cx,cy,z-2,28,10.8,35)
                pieces=[cut(q,notch)]
                if lv=='383':
                    z0=-71.1; z1=z-2
                    pieces.append(box(cx,cy,z0,4,15.2,4))
                    for dy in [-7.6,7.6]:
                        pieces.append(box(cx,cy+dy,(z0+z1)/2,4,4,abs(z0-z1)+4))
                else:
                    x0=s*(71 if k==frame else 120)
                    pieces.append(box(x0,cy,z,4,15.2,4))
                    for dy in [-7.6,7.6]:
                        pieces.append(box((x0+cx)/2,cy+dy,z,abs(x0-cx)+4,4,4))
                pillars[k]=add(*pieces)
        if n!='30':
            for k,q in pillars.items():replace(k,q,'lower fork'+(' and upper return' if n=='11' else ''))
    dest=V.path(n,root/'Models')
    dest.parent.mkdir(parents=True,exist_ok=True)
    f.write(dest); mod=V.Rig(dest)
    for p in original(n).parent.glob('*.json'):
        obj=read(p)
        if 'trial' in obj:
            assert obj['trial']==r.sha
            obj['trial']=mod.sha
            save(dest.parent/p.name,obj)
        else:shutil.copyfile(p,dest.parent/p.name)
    for name in changes:
        b=shape(mod,sk,N.index(name))
        if not b.is_volume or b.body_count!=1:print('CHECK',name,b.is_volume,b.body_count)
    save(root/(n+'-fit.json'),dict(source=r.sha,sha=mod.sha,changes=changes))
    print(n,len(changes),mod.sha)
if __name__=='__main__':
    for n in sys.argv[1:] or UNITS:
        assert n in UNITS
        make(n,FIT)

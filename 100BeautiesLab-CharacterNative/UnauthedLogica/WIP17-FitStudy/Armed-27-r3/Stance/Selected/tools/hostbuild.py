"""Rebuild LE2 B and LR1 A from the immutable Paired r3 and the approved static plates.
No assets are imported or replaced. Run at repository root with the stance preview environment.
"""
import sys, json
from pathlib import Path
from collections import defaultdict
import numpy as np

selected = Path(__file__).resolve().parents[1]
stance, r3, fit = selected.parents[:3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(stance/'Hosts'), str(fit/'Armed-27/Tools')]
from packet import File, digest, tag
from render import Studies
import form

choices = {'LE2':'B', 'LR1':'A'}
shots = json.loads((stance/'Hosts/dimensions.json').read_bytes())

class Assembly(Studies):
    def __init__(self,unit):
        self.n=unit
        self.b=choices[unit]=='B'
        self.le=unit=='LE2'
        self.layers=defaultdict(list)
        for self.sign,self.sideName in ((1,'left'),(-1,'right')):
            self.shift=np.zeros(3)
            self.zone='shoulder'
            self.mount=self.sideName+'Shoulder'
            (form.gate if self.le else form.fork)(self)
            self.zone='body'
            self.mount='chest'
            form.focus(self)
            self.mount='hips'
            form.waist(self)
            self.mount=self.sideName+'Foot'
            self.shift=self.leg(self.sign)
            (form.shinguard if self.le else form.hock)(self)

    def plate(self,mat,poly,thick,bevel=3,axis=2):
        # Trim just the hidden backing of LR1's swept shoulder pair. A 126 mm
        # backing touched ForkLBack for 35 of 96 frames near the inner root.
        if not self.le and self.zone=='shoulder' and poly[0]==(317,1087,215):
            assert thick==126 and axis==2
            thick=110
        super().plate(mat,poly,thick,bevel,axis)

    def bolt(self,mat,x,y,z,r,depth,axis=2):
        # Seat LE2's two pairs of stops into the chamfer without moving caps.
        if self.le and self.zone=='shoulder' and mat==form.K and r==10:
            assert depth==23 and x in (364,391)
            depth=49 if x==364 else 59
        super().bolt(mat,x,y,z,r,depth,axis)

    def put(self,tris,mat):
        bone=self.mount
        # The raised brow follows the head; the waist is independent of the chest.
        if bone=='chest' and np.min(tris[:,:,1])>1300:
            bone='head'
        self.layers[bone,mat].append(tris*.001)

def move_feet(m,kit):
    """Translate the complete leg chain, including the rest transforms and inverse binds."""
    if not kit.b:return
    acc=m.skin['inverseBindMatrices']
    ib=m.get(acc).reshape(-1,4,4).transpose(0,2,1).copy()
    for side,sign in [('left',1),('right',-1)]:
        dv=kit.leg(sign)*.001
        top=m.nodes[m.lut[side+'UpperLeg']]
        top['translation']=(np.array(top['translation'])+dv).tolist()
        for bone in ['UpperLeg','LowerLeg','Foot']:
            i=m.joints.index(m.lut[side+bone])
            ib[i,:3,3]-=ib[i,:3,:3]@dv
    m.skin['inverseBindMatrices']=m.put(ib.transpose(0,2,1).reshape(-1,16))
    for mesh in m.doc['meshes']:
        for p in mesh['primitives']:
            a=p['attributes']
            key=m.nodes[m.joints[m.get(a['JOINTS_0'])[0,0]]]['name']
            if key not in ('leftFoot','rightFoot'): continue
            dv=kit.leg(1 if key=='leftFoot' else -1)
            xyz=m.get(a['POSITION'])*1000.
            xyz+=dv
            a['POSITION']=m.put(xyz*.001,bounds=True)

def assemble(unit):
    key=tag(unit)
    before=r3/'Paired'/key
    source,=before.glob('*.vrm')
    choice=choices[unit]
    target=selected/key
    target.mkdir(exist_ok=True,parents=True)
    expected=next(x for x in shots[unit] if x['variant']==choice)
    assert digest(source)==expected['source']
    kit=Assembly(unit)
    m=File(source)
    move_feet(m,kit)
    sections=[]
    for (bone,mat),parts in kit.layers.items():
        v=np.concatenate(parts)
        norm=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
        mag=np.linalg.norm(norm,axis=1)
        assert mag.min()>1e-10
        normals=np.repeat(norm/mag[:,None],3,axis=0)
        m.add(bone,'IS '+mat,v.reshape(-1,3),normals,np.arange(3*len(v)))
        section=dict(node=m.nodes[-1]['name'],mount=bone,material='IS '+mat,parts=[len(p) for p in parts])
        sections.append(section)
    output=target/source.name
    m.write(output)
    report=dict(model=key,variant=choice,base=digest(source),result=digest(output),sections=sections)
    report['json']={}
    for suffix in ('cycle','dock','lights','tray'):
        f,=before.glob('*-Armored-'+suffix+'.json')
        (target/f.name).write_bytes(f.read_bytes())
        report['json'][f.name]=digest(f)
    check=File(output)
    src=File(source)
    for key in ('extensions','animations','materials'):
        assert check.doc[key]==src.doc[key]
    for a in check.doc['animations']:
        for s in a['samplers']:
            for k in ('input','output'):assert np.array_equal(check.get(s[k]),src.get(s[k]))
    ib=check.get(check.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    bind=np.zeros((len(check.joints),3))
    for j,i in enumerate(check.joints):
        node=check.nodes[i]
        assert np.allclose(node.get('rotation',[0,0,0,1]),[0,0,0,1])
        par=next((n for n,x in enumerate(check.nodes) if i in x.get('children',[])),None)
        bind[j]=node.get('translation',[0,0,0])
        if par is not None:bind[j]+=bind[check.joints.index(par)]
    assert np.max(abs(ib[:,:3,3]+bind))<.000001
    v=[];count=0
    for mesh in check.doc['meshes']:
        for p in mesh['primitives']:
            a=p['attributes']
            assert np.all(check.get(a['WEIGHTS_0'])==[1,0,0,0])
            assert np.ptp(check.get(a['JOINTS_0'])[:,0])==0
            xyz=check.get(a['POSITION'])
            faces=check.get(p['indices'])
            assert np.isfinite(xyz).all() and faces.max()<len(xyz)
            count+=faces.size//3
            v.append(xyz)
    v=np.vstack(v)*1000
    bounds=np.array([v.min(0),v.max(0)])
    assert np.max(np.abs(bounds-expected['boundsMM']))<.02
    assert count==expected['triangles'] and count<=250000
    assert len(check.doc['materials'])==expected['materials']<=40
    report.update(boundsMM=bounds.astype(float).round(3).tolist(),triangles=count,materials=len(check.doc['materials']))
    (target/'assemblies.json').write_text(json.dumps(report,indent=1)+'\n',encoding='utf8')
    print(unit,choice,digest(output),count,report['boundsMM'],flush=True)

if __name__=='__main__':
    for unit in choices:assemble(unit)

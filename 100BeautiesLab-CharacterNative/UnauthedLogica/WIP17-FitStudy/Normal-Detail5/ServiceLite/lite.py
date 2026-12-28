"""Read-only inputs. All solution files are relative to ServiceLite or our own cache."""
from pathlib import Path
import sys,os,csv,shutil
OUT=Path(__file__).resolve().parent
BASE=OUT.parent
REPO=BASE.parents[3]
WORK=REPO/'.cache/7274-lite-1228'
WORK.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(BASE/'ServiceStrong'),str(BASE/'ServiceFit')]
sys.path.append(str(REPO/'.cache/service-fit-7274/deps'))
from model import Unit,Rig,path,sha,read,save,table,np,tm,C,T,UNITS,G,points
from rig import File
DRIVE=BASE/'ServiceDrive'
FIT=BASE/'ServiceFit'
BRAKE=BASE/'FitBrake'
STRONG=BASE/'ServiceStrong'
def csvrows(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def log(p,data):
    p.parent.mkdir(exist_ok=True,parents=True)
    save(p,data)
def drive(n):return path(n,DRIVE/'Models')
def donor(n):return path(n,(BRAKE if n=='30' else FIT)/'Models')
def target(n,root=OUT):return path(n,root/'Models')
def origins(n):
    f=read(FIT/(n+'-fit.json'))
    assert sha(drive(n))==f['source']
    if n=='30':
        g=read(BRAKE/'30-fit.json')
        assert g['source']==f['sha']
        f=g
    assert sha(donor(n))==f['sha']
    return f['changes']
def swap(a,k,other):
    assert a.bone(k)==other.bone(k) and a.p[k]['mat']==other.p[k]['mat']
    a.p[k]=other.p[k]
    a.meshes.pop(k,None)
class Source(Unit):
    def __init__(self,n,folder):
        self.n=n;self.ed=folder.name
        self.r=Rig(path(n,folder/'Models'))
        self.changed={}
        self.p={p['name']:p for p in self.r.parts}
        self.sk=self.r.skin(self.r.interpolate(T))
        self.meshes={}
        self.label=dict(unit=n,edition=self.ed)
        self.levels=['400','490'] if n=='30' else ['383','473']
def force(n,s):
    return float(next(r['B_N'] for r in csvrows(STRONG/'bearings.csv') if
                 r['unit']==n and r['edition']=='ServiceDrive' and r['side']==s))

def write(n,names,root=OUT):
    assert names and set(names)<=origins(n).keys()
    a=File(drive(n));b=File(donor(n))
    assert a.nodes==b.nodes and a.doc['materials']==b.doc['materials']
    for node in a.nodes:
        if 'mesh' not in node or node['name'] not in names:continue
        old,new=[f.doc['meshes'][node['mesh']]['primitives'][0] for f in [a,b]]
        assert old['material']==new['material'] and old['attributes'].keys()==new['attributes'].keys()
        def clone(i):
            attr=b.doc['accessors'][i]
            return a.put(b.get(i),attr['componentType'],'min' in attr)
        old['attributes']={k:clone(v) for k,v in new['attributes'].items()}
        old['indices']=clone(new['indices'])
    dst=target(n,root)
    dst.parent.mkdir(exist_ok=True,parents=True)
    a.write(dst)
    digest=sha(dst);oldsha=sha(drive(n))
    for p in drive(n).parent.glob('*.json'):
        d=read(p)
        if 'trial' in d:
            assert d['trial']==oldsha
            d['trial']=digest
            save(dst.parent/p.name,d)
        else:shutil.copyfile(p,dst.parent/p.name)
    log(root/f'{n}-fit.json',dict(source=oldsha,donor=sha(donor(n)),sha=digest,changes=sorted(names)))
    return dst

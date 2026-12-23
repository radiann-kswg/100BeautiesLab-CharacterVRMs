"""Cross-check the published files against the source, baked skin and package."""
from pathlib import Path
from extract_motion import read
import hashlib,json,tarfile,re,sys
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def j(p):return json.loads(p.read_text(encoding='utf-8-sig'))
base=Path("series10")
spec=j(base/"Armored/7274-armored-wip.json")["models"]
units=[]
package=Path(sys.argv[1])
db=Path(sys.argv[2])
records=[]
for path in sorted(package.glob('workbench10-*.log')):
    records.extend(s for s in path.read_text(encoding='utf-8',errors='replace').splitlines() if re.match("^(PLAYCHECK|RIGTEST) ",s))
assert len(records)==52 and all(('valid=True human=True' in s or s.endswith('True')) and 'False' not in s for s in records)
Path("unity-checks.txt").write_text('\n'.join(records)+'\n')
def check(path,arm):
    name=path.name
    vrm=path/(name+"-WIP.vrm")
    assert sha(vrm)==j(path/'capture.json')['sha256']
    assert sha(vrm)==sha(db/('armedBodyWip' if arm else 'normalBodyWip')/name.split('-')[0]/vrm.name)
    png=path/'vrm-armored-pose-20261223.png' if arm else vrm.with_suffix('.png')
    assert sha(png)==sha(db/('armedBodyWip' if arm else 'normalBodyWip')/name.split('-')[0]/vrm.with_suffix('.png').name)
    d,f=read(vrm)
    assert d['extensions']['VRMC_vrm']['meta']['version']==('WIP-09' if name.startswith('7274IS181') else 'WIP-10')
    assert all('scale' not in n for n in d['nodes'])
    assert not any('targets' in p for mesh in d['meshes'] for p in mesh['primitives'])
    anim,=d['animations']
    assert {x['target']['path'] for x in anim['channels']}<={'rotation','translation'}
    assert len([s for s in records if s.startswith('RIGTEST '+name+' ')])==1
    assert len([s for s in records if s.startswith('PLAYCHECK '+name+'-cycle(')])==1
    info=j(path/'export-audit.json')
    assert info['return_mm']<.01 and info['orthogonality_error']<.0001
    return dict(file=vrm.name,sha256=sha(vrm),parts=info['parts'],height_mm=info['height_mm'],return_mm=info['return_mm'],clip=anim['name'],minimum_mm=info['bottom_mm'])
for m in sorted(spec,key=lambda r:int(r['id'][6:])):
    name=m['id'];n=base/name;a=base/'Armored'/(name+'-Armored')
    std=check(n,False);arm=check(a,True)
    nd=j(n/'export-audit.json');ad=j(a/'export-audit.json');closed=j(n/'closed-check.json')
    assert not ad['moving_surface_pairs'] and not ad['core_obstacles']
    assert ad['core_objects']==nd['parts'] and ad['core_delta_mm']<.01
    assert j(a/'audit.json')['source_sha256']==sha(n/(name+'-WIP.blend'))
    assert not closed['1'] and not closed['205']
    assert nd['diameter_mm']<350 and nd['bounds_delta_mm']<.01
    row=dict(id=name,normal=std,armed=arm,packed_mm=nd['diameter_mm'],closed_hits=[len(closed[s]) for s in ['1','205']],
        source_sha256=j(n/'audit.json')['source_sha256'],max_bounds_error_mm=nd['bounds_delta_mm'],
        retained_pct=nd['skin']['retained_pct'],core_error_mm=ad['core_delta_mm'],
        sampled_surface_pairs={k:sum(v) for k,v in nd['overlapping_pairs_by_sample_aux_mixed_skin'].items()})
    units.append(row)
data={}
with tarfile.open(package/'7274Automata-WIP.unitypackage','r:gz') as tf:
    for m in tf:
        if m.isfile() and m.name.split('/')[-1] in ('asset','pathname'):
            p,tag=m.name.rsplit('/',1)
            value=tf.extractfile(m).read()
            data.setdefault(p,{})[tag]=hashlib.sha256(value).hexdigest() if tag=='asset' else value.decode('utf8').strip().split('/')[-1]
packed={a['pathname']:a['asset'] for a in data.values() if 'asset' in a}
targets=[Path("AutomatonReview.cs")]+list(base.rglob('*.vrm'))+list(base.rglob('*-motion.json'))+[Path('AutomatonDeployment.cs')]
for p in targets:assert packed[p.name]==sha(p),p
assert len(targets)==54 and len([n for n in packed if n.endswith('-cycle.prefab')])==26
print('Unity archive verified',len(packed))
assert len(units)==13
Path('pairs.json').write_text(json.dumps(units,indent=2)+'\n')
for k in ('packed_mm','max_bounds_error_mm','retained_pct','core_error_mm'):
    print(k,min(r[k] for r in units),max(r[k] for r in units))
print('max return',max(r['normal']['return_mm'] for r in units))
print("sample 42",min(r['sampled_surface_pairs']['42'] for r in units),max(r['sampled_surface_pairs']['42'] for r in units))
for part in ('181-182-dock.glb','181-182-dock.png'):
    assert sha(base/'DockStudy'/part)==sha(db/'armedBodyWip'/'7274IS181'/part)
for dn in ('armedBodyWip','normalBodyWip'):
    assert len(list((db/dn).glob('7274IS*/*.vrm')))==13
    assert not list((db/dn).glob('*.vrm'))
print('DB result: 26 nested VRMs and 26 thumbs, combined study in armedBodyWip/7274IS181')

refs=[]
def collect(data):
    if isinstance(data,dict):
        for k,v in data.items():
            if k in ('armedBodyWip_VRMPath','normalBodyWip_VRMPath'):
                for ref in v:
                    if not ref.startswith("7274IS"):continue
                    model=db/k.split('_')[0]/ref
                    if not model.suffix:model=model.with_suffix('.vrm')
                    assert model.exists() and model.with_suffix('.png').exists(),model
                    refs.append(model)
            else:collect(v)
    elif isinstance(data,list):
        for v in data:collect(v)
collect(j(db.parent.parent/'DataBases/db_PrimaryMobs.json'))
assert len(refs)==28 and len(set(refs))==27,len(refs)
print('28 DB references including both routes to 181-182 verified')

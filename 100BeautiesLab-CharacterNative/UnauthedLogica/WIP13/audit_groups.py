"""Measure WIP12 and WIP13 in mm, from the real VRM files and embedded motion."""
from pathlib import Path
import sys,re,hashlib,json
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from capture import Capture,decode

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def j(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def check(v):
    model=v.name
    doc,_=decode(v/(model+'-WIP.vrm'))
    assert not any('scale' in n for n in doc['nodes'])
    assert not any('targets' in p for m in doc['meshes'] for p in m['primitives'])
    assert not any('Pivot' in n['name'] for n in doc['nodes'] if 'name' in n)
    assert all(ch['target']['path'] in ('translation','rotation') for ch in doc['animations'][0]['channels'])
def test(p):
    n=p.name[6:]; a=p.parent/'Armored'/(p.name+'-Armored')
    old=Path(sys.argv[sys.argv.index('--')+1])/p.name
    check(p);check(a)
    prev=Capture(old);x=Capture(p)
    assert set(x.bind)==set(prev.bind)
    assert j(p/'closed-check.json')=={'1':[],'205':[]}
    assert not any(re.match('^(LTI_)?[LR](mantle|guard|belt)',k) for k in x.bind)
    def compare(name):
        if re.fullmatch('eye[0-9]*',name):
            return {'182':'eye bay','14':'lens glass'}.get(n,'visor')
        if name=='no '+n:
            if n=='182':return 'number window'
            if 'V2_number plate' in x.bind:return 'number plate'
            return {'14':'helmet','11':'helmet A','181':'helmet A'}[n]
        if re.fullmatch('[LR] pin[0-9]+',name):return name[:2]+'connector'
        if name in ('L no','R no'):return name[:2]+'pod'
        if name in ('L elbow cap','R elbow cap'):return name[:2]+'elbow'
    keys=[(k,'V2_'+compare(k[3:])) for k in x.bind if k.startswith('V2_') and compare(k[3:])]
    for k,anchor in keys:
        assert x.bind[k]==x.bind[anchor],(n,k,anchor)
        if 'Seat '+k[3:] in x.bind:assert x.bind[k]==x.bind['Seat '+k[3:]]
    eyes=[(k,g) for k,g in keys if k.startswith('V2_eye')]
    assert eyes
    pin_count=sum(' pin' in k for k,g in keys)
    stats={}
    for tag,c in [('was',prev),('now',x)]:
        matrices=[c.mats(f) for f in range(205)]
        err=0
        for k,g in eyes:
            point=np.r_[(c.V[k].min(0)+c.V[k].max(0))*.5,1.]
            pos=np.array([np.linalg.inv(m[c.bind[g]])@m[c.bind[k]]@point for m in matrices])
            err=max(err,float(np.linalg.norm(pos-pos[87],axis=1).max()*1000))
        stats[tag]=round(err,5)
        if tag=='now':
            assert err<.001
            low=np.full(205,1e3)
            for k,v in c.V.items():
                y=np.array([m[c.bind[k]][1] for m in matrices])
                axes,ix=np.unique(y[:,:3],axis=0,return_inverse=True)
                low=np.minimum(low,(v@axes.T).min(axis=0)[ix]+y[:,3])
            stats['min_ground_mm']=round(float(low.min()*1000),5)
            stats['max_ground_mm']=round(float(low.max()*1000),3)
            stats['standing_floor_mm']=round(float(low[87]*1000),4)
            assert stats['min_ground_mm']>-.01
            if n not in ('181','182','14'):
                rel=[np.linalg.inv(m[c.bind['V2_visor']])@m[c.bind['V2_number plate' if n!='11' else 'V2_helmet A']] for m in matrices]
                # Stage 44 uses zero-based elapsed intervals, F45 through F161 inclusive.
                assert np.max(abs(np.array(rel)[44:161]-rel[87]))<.000003
                assert np.max(abs(np.array(rel)[43]-rel[87]))>.0001
    ab=j(a/'audit.json');ad=j(a/'export-audit.json')
    assert not ad['core_obstacles'] and not ad['moving_surface_pairs'] and ad['core_delta_mm']<.001
    audit=j(p/'audit.json');r=j(p/'export-audit.json')
    assert r['diameter_mm']<350 and r['lowest_in_cycle_mm']>-.01
    assert not any('eye' in k for k in r['moving_surface_pairs'])
    return dict(model=p.name,meshes=len(x.bind),used_bones_before=len(set(prev.bind.values())),used_bones_after=len(set(x.bind.values())),fixed_meshes=len(audit['mounts']),eyes=len(eyes),connector_pins=pin_count,max_eye_drift_mm={t:stats.pop(t) for t in ['was','now']},**stats,diameter_mm=round(r['diameter_mm'],4),height_mm=round(r['height_mm'],3),core_delta_mm=round(ad['core_delta_mm'],6),pairs_before=len(j(old/'export-audit.json')['moving_surface_pairs']),pairs_after=len(r['moving_surface_pairs']),sha256=x.source)
rows=[]
for p in sorted(Path('series13').glob('7274IS*')):
    d=test(p);rows.append(d)
    print(d['model'],d['max_eye_drift_mm'],d['pairs_before'],d['pairs_after'],flush=True)
assert len(rows)==13
Path('groups.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')

"""Compare draft ServiceFit trials against the exact merged ServiceDrive inputs. Read only."""
from pathlib import Path
import json,hashlib,struct,sys
here=Path(__file__).resolve().parent
source=here.parent/'Normal-Detail5/ServiceDrive'
trial=Path(sys.argv[1])
def glb(p):
    raw=p.read_bytes(); n=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+n]);base=28+n
    def data(i):
        acc=doc['accessors'][i];view=doc['bufferViews'][acc['bufferView']]
        off=base+view.get('byteOffset',0)+acc.get('byteOffset',0)
        assert 'byteStride' not in view and acc['componentType']==5126
        return raw[off:off+acc['count']*dict(SCALAR=4,VEC3=12,VEC4=16)[acc['type']]]
    clips={}
    for a in doc['animations']:
        clips[a['name']]={}
        for c in a['channels']:
            s=a['samplers'][c['sampler']]; t=c['target']
            key=(t['node'],t['path'])
            assert key not in clips[a['name']]
            clips[a['name']][key]=(data(s['input']),data(s['output']),s.get('interpolation','LINEAR'))
    return hashlib.sha256(raw).hexdigest(),clips,doc['extensions']['VRMC_vrm']['meta'],doc['nodes']
def read(p):return json.loads(p.read_bytes())
def samples(x):
    assert x['steps']==817 and x['sub']==4
    return {(i,j):{k for a,b in spans for k in range(round(a*4),round(b*4)+1)} for i,j,spans in x['hits']}
def transient(x):return sum(not v.intersection((4,352,472,820)) for v in x.values())
results={}
for n in ('11','27','30','280'):
    path=f'Models/7274IS{n}/7274IS{n}-WIP.vrm'
    old=glb(source/path);new=glb(trial/path)
    assert old[1:]==new[1:] and len(new[1])==5
    v=read(trial/f'{n}-verify.json')
    assert (v['prior'],v['sha'])==(old[0],new[0])
    local=read(trial/f'Receivers/{n}-summary.json')
    assert all(c==0 and b<=a for a,b,c in local.values())
    row=dict(prior=old[0],trial=new[0],channels={k:len(t) for k,t in new[1].items()},
             localBefore=sum(a>0 for a,b,c in local.values()),localAfter={k:b for k,(a,b,c) in local.items() if b})
    if (trial/f'After/{n}.json').exists():
        a=read(trial/f'Before/{n}.json');b=read(trial/f'After/{n}.json')
        assert a['sha']==old[0] and b['sha']==new[0] and a['names']==b['names']
        before=samples(a);after=samples(b)
        row['body']=dict(allPairs=[len(before),len(after)],transient=[transient(before),transient(after)],
                         extraSamples=sum(len(v-before.get(k,set())) for k,v in after.items()))
    results[n]=row
    print(n,row['trial'][:12],row['localBefore'],len(row['localAfter']),row.get('body'))
(here/'fit.json').write_text(json.dumps(results,indent=2)+'\n')

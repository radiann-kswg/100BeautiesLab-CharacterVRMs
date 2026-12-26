"""py -3.12 -B check.py <unit>...  寸法・剛体・交差を現行と比べる → checks.json。基準の交差は .cache/corecheck/base<n>.json"""
import sys,json,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent; sys.path.insert(0,str(here.parent/'CoreCheck-Claude'))
from core import Vrm
TRI={'82':250000,'93':250000,'225':270000,'280':435000}   # 225・280 は現行がすでに 25 万を超えている(258,311・426,801)
H={'82':620,'93':610,'225':620,'280':620}; C=np.array([0,174.7,0]); cache=here.parents[3]/'.cache/corecheck'
f=here/'checks.json'; out=json.loads(f.read_text('utf8')) if f.exists() else {}
for n in sys.argv[1:]:
    p=here/f'Models/7274IS{n}/7274IS{n}-WIP.vrm'; m=Vrm(p); q=lambda t:np.vstack([v for v,_,_ in m.pose(t)])
    a,b=q(1),q(88); lo=[float(q(t)[:,1].min()) for t in range(1,104,3)]
    r=float(np.linalg.norm(a-C,axis=1).max()); d,e=[{' | '.join(sorted(k.split(' | '))):v for k,v in json.loads(x.read_text())['clips']['CoreDeploy']['pairs'].items()} for x in (here/f'pairs-{n}.json',cache/f'base{n}.json')]
    out[n]=dict(vrm=hashlib.sha256(p.read_bytes()).hexdigest(),triangles=int(sum(len(x['f']) for x in m.parts)),core_size=np.ptp(a,0).round(1).tolist(),core_radius=round(r,2),core_floor=round(float(a[:,1].min()),1),stand_height=round(float(b[:,1].max()),1),stand_floor=round(float(b[:,1].min()),2),stand_size=np.ptp(b,0).round(1).tolist(),floor_min=round(min(lo),2),
      pairs_before=len(e),pairs_after=len(d),new_pairs={k:[v['first'],v['frames'],v['peak_triangles']] for k,v in d.items() if k not in e})
    print(n,json.dumps(out[n],ensure_ascii=False,indent=1)); assert r<=175 and abs(out[n]['stand_height']-H[n])<.5 and min(lo)>-.6 and out[n]['triangles']<TRI[n]
f.write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf8')

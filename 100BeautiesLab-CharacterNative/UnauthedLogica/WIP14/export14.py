import sys,json,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'WIP13'))
from capture import Capture,decode
root=Path("series14/7274IS181")
x=Capture(root)
data={"v"+k:v for k,v in x.rest.items()}
data.update({"f"+k:v for k,v in x.F.items()})
data['links']=json.dumps({k:x.nodes[i]['name'] for k,i in x.bind.items()})
indices=list(x.mats(0))
data['bones']=np.array([x.nodes[i]['name'] for i in indices])
R=np.array(x.conversion)
data["motion"]=np.array([[R@m[i]@R.T for i in indices] for m in (x.mats(j*.25) for j in range(817))])
data['vrm']=x.source
doc,read=decode(root/(root.name+"-WIP.vrm"))
drivers={i for k,i in x.bind.items() if k.startswith(('Carrier','V2_back plate'))}
for i in list(drivers):
 while 'name' in x.nodes[i] and i in x.parent:
  i=next(j for j,n in enumerate(x.nodes) if i in n.get('children',[]))
  drivers.add(i)
for ch in doc['animations'][0]['channels']:
 if ch['target']['node'] in drivers:
  s=doc['animations'][0]['samplers'][ch['sampler']]
  assert s.get('interpolation','LINEAR')=='LINEAR'
  if ch['target']['path']!='translation':
   a=read(s['output'])
   assert abs(a-a[0]).max()<.000002
print('Linear rail/plate paths',len(drivers))
np.savez('actual.npz',**data)

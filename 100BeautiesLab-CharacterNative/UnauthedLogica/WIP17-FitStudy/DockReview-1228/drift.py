"""Recompute total COM displacement from ServiceDrive binary output, ignoring shell origins."""
from pathlib import Path
import csv,json,numpy as np
here=Path(__file__).resolve().parent
src=here.parent/'Normal-Detail5/ServiceDrive/Calibrate'
poses=np.memmap('.cache/service-drive/Calibrate/poses.bin','<f4','r').reshape(-1,9)
rows=list(csv.DictReader((src/'trials.csv').open()))
data={}; start=0
for row in rows:
    hz=int(row['hz']); stop=start+hz*8+1
    trace=poses[start:stop];start=stop
    z=trace[:,6]*1000.; x=-trace[:,5]*1000.
    peak=int(abs(z).argmax())
    assert abs(abs(z[peak])-float(row['maxZ'])*1e3)<.002 and abs(float(row['x'])*1000+x[-1])<.002
    key=(row['id'],round(float(row['friction']),2),hz)
    data.setdefault(key,{})[int(row['profile'])]=dict(zPeak=float(z[peak]),at=peak/hz,xAt=float(x[peak]),at5=float(x[5*hz]),endError=float(np.hypot(1040-x[-1],z[-1])),tail=float(row['tailSpeed'])*1000,over=float(max(0,x.max()-1040)),samples=[[float(x[i]),float(z[i])] for i in range(0,len(x),hz//4)])
assert start==len(poses) and len(data)==102
old,new=116350305,336350305
out=[]
for key,v in data.items():
    out.append(dict(id=key[0],friction=key[1],hz=key[2],before=v[old],after=v[new],delta=abs(v[new]['zPeak'])-abs(v[old]['zPeak'])))
for k in ['before','after']:
    for id in ('30_A_3','30_B_3'):
        r=[o[k] for o in out if o['id']==id]
        print(k,id,len(r),sum(a['at5']>=500 for a in r),round(max(abs(a['zPeak']) for a in r),3),round(np.mean([a['endError'] for a in r]),3))
out.sort(key=lambda r:-abs(r['after']['zPeak']))
print('worse',sum(o['delta']>.001 for o in out))
for o in out[:4]:print(o['id'],o['friction'],o['hz'],o['before']['zPeak'],o['after']['zPeak'],o['after']['at'],o['after']['xAt'])
print(np.round(out[0]['after']['samples'][:14]).astype(int).tolist())
(here/'drift.json').write_text(json.dumps(out,default=float,separators=(',',':'))+'\n')

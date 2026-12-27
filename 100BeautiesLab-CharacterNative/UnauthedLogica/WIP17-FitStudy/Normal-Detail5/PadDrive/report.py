"""All solver samples, with training rates and two held-out rates separated."""
from pads import *
from stats5 import metrics,read as rows
import padscan as project,moderngl
RUN=OUT.parents[4]/'.cache/pad-drive'
def compare():
    project.HERE=OUT
    project.RUN=RUN
    ctx=moderngl.create_standalone_context(require=430)
    project.measured('Drive',ctx,False)
    ctx.release()
    tests=rows(OUT/'Drive/scan.csv')
    assert len(tests)==648
    results={}
    for split in ['main','extra','all']:
        groups=defaultdict(list)
        for t in tests:
            if split!='all' and (t['hz'] in (320,440))!=(split=='extra'):continue
            k=t['id'].split('_')[0]+('f' if t['direction']>0 else 'b')
            groups[k,int(t['profile'])//10000].append(t)
        data={}
        for (k,i),g in groups.items():
            z=metrics(g)
            z.update(endError=float(np.mean([np.hypot(t['x8']-1.04*t['direction'],t['z8'])*1000 for t in g])),fired=sum(t['fired']>=0 for t in g),
                worseZ=sum(a['maxZ']>b['maxZ']+1e-5 for a,b in zip(g,groups[k,0])))
            data[k+str(i)]=z
            if split=='all':print(k,i,*[round(z[a],2) for a in ['minX','maxZ','avgZ','peakOver','over','reverse','stop8','endError','floor','fired','worseZ']])
        results[split]=data
    save(OUT/'drive.json',results)
if __name__=='__main__':compare()



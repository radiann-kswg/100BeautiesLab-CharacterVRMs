"""Compare the retimed hover handover with Deploy-35 at matching source instants."""
from common5 import *
from overlap import Probe,focus

def compare(a,b,first,last,div,key):
    domain=np.arange(first*div,last*div+1)/div
    remap=np.interp(domain,[1,46,47,87,88],[1,46,46.46875,86,88])
    def collisions(m,t):
        reader=Probe(m)
        selected=focus(m,'280') if key=='cheeks' else sorted(set(reader.j))
        hits=reader.scan(m.skin(m.interpolate(t)),selected)
        return {k:[i for i,x in enumerate(hits) if k in x] for k in sorted(set.union(*hits))}
    old=collisions(a,remap)
    new=collisions(b,domain)
    changes={k:[len(old.get(k,[])),len(new.get(k,[]))] for k in sorted(set(new)|set(old)) if len(old.get(k,[]))!=len(new.get(k,[]))}
    return dict(first=first,last=last,samples=len(domain),before=len(old),after=len(new),
                added=sorted(set(new)-set(old)),removed=sorted(set(old)-set(new)),counts=changes)

if __name__=='__main__':
    src=Rig(path('280',OUT.parent/'Deploy-35/Models'))
    dst=Rig(path('280',MODELS))
    report=dict(source=src.sha,trial=dst.sha)
    for key,start,end,sub in [('cheeks',1,31,32),('handover',45,49,32),('hold',86,88,32)]:
        r=compare(src,dst,start,end,sub,key)
        print(key,r['before'],r['after'],r['added'][:3],flush=True)
        report[key]=r
    save(OUT/'handover-280.json',report)

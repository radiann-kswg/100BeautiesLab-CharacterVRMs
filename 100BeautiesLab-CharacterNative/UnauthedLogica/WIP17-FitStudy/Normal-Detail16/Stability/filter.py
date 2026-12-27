"""Refine the displacement windows with the original rigid assembly and all surfaces."""
import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(os.environ.get("NORMAL16",Path(__file__).resolve().parent.parent))/"Mechanics"))
from contact import *
import itertools
from time import time
here=Path(__file__).parent;src=base/'Mechanics/Models'
def candidates(n):
    m=Model(n,src);t0=time();cache={}
    ranked=read(here/'Search'/(n+'.json'));best=[]
    T=m.fk(np.arange(1,89),True)
    for j,items in sorted(ranked,key=lambda q:-q[1][0][0]):
        _,a,b,c,d,_=items[0][-1];idx=[k for k,v in m.geom.items()if v[0]==j]
        key=idx[0]
        if ('Tread' in key and n=='189') or 'CLK' in key or 'eye' in key:continue
        if any(z[0]==key and z[1]<d and z[4]>a for z in best):continue
        ancestor=m.j.index(m.parent[m.j[j]])
        def stage(step,items):
            if not items:return []
            fr=np.arange(a*step,d*step+1)/step
            chk=Check(m,fr);chk.cache=cache
            R=chk.T[:,ancestor,:3,:3]@np.linalg.inv(m.ib[ancestor])[:3,:3]
            g=np.interp(fr,np.arange(1,89),ramp(a,b,np.arange(1,89))*(1-ramp(c,d,np.arange(1,89))))
            before=chk.query(idx)
            if not before:return []
            bottom=np.minimum.reduce([(chk.T[:,j,1,:3]@m.geom[k][1].T).min(1)+chk.T[:,j,1,3]for k in idx])
            opts=[]
            for _,_,_,rule in items:
                p=np.array(rule[-1])
                shift=(R@p)*g[:,None]
                if min(bottom+shift[:,1])<.005:continue
                res=chk.query(idx,{k:shift for k in idx},stop=before)
                if res is None or any(len(t)>len(before[k])for k,t in res.items()):continue
                lost=len(before)-len(res);gain=(counts(before)[1]-counts(res)[1])/step
                if lost==0 and gain<1.2:continue
                opts.append((10*lost+gain-.2*np.linalg.norm(p),lost,gain,rule))
                if step>=16:break
            return sorted(opts,reverse=True)
        options=stage(4,items[:4])
        options=stage(16,options[:2])
        if options:
            print(n,options[0],round(time()-t0,1),flush=True)
            best.append(options[0][-1])
            save(here/'Select'/(n+'.json'),best)
    print('done',n,len(best),time()-t0,flush=True)
    save(here/'Select'/(n+'.json'),best)
if __name__=='__main__':
    (here/'Select').mkdir(exist_ok=True)
    candidates(sys.argv[1])

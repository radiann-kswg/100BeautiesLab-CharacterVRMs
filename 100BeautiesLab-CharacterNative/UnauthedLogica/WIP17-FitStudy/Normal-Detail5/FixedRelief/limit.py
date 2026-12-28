"""A necessary point-in-time subtraction for a fixed relief inside the old solid."""
from verify import *
from routes import shoe
def test(n):
    a=source(n)
    raw,_=reference(a);cases={};stats={}
    for s in 'LR':
        k=shoe(s);r=rod(s,473);m=a.mesh(k)
        times=raw[r+' / '+k]
        opts=[]
        for frame in times:
            idx=np.searchsorted(T,frame)
            assert T[idx]==frame
            bar=a.mesh(r).copy().apply_transform(a.relative(r,k)[idx])
            joint=tm.boolean.intersection([m,bar])
            if joint.volume>0:opts.append((joint.volume,frame,bar))
        volume,frame,bar=max(opts,key=lambda x:x[0])
        cut=tm.boolean.difference([m,bar])
        assert cut.is_volume
        b=build(a,{k:cut},CACHE/n/('limit'+s))
        cases[s]=(b,[k])
        stats[s]=dict(frame=frame,volume=volume,hit_times=len(times))
    log(HERE/(n+'-minimum-cut.json'),stats)
    compare(a,cases,[88],HERE/(n+'-minimum-views.json'),checker=algorithm)
if __name__=='__main__':test(sys.argv[1])

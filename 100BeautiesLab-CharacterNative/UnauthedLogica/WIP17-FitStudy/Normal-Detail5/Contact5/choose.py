"""Paired validation. Use the same shape and gains throughout a unit's runs."""
from supports import *
def choose():
    choices={'11':(2,13,0),'273':(1,5,1),'280':(2,6,3),'27':(0,308,204),'30':(0,305,305)}
    src=units()
    fit={h['id']:h for h in read(HERE/'Support/hulls.json')['hulls']}
    pool=[]
    for key,ref in src.items():
        n=key.split('_')[0]
        extra,f,r=choices[n]
        candidate=fit[key+'_'+str(extra)] if extra else dict(ref,id=key+'_5')
        sha=V.digest(V.path(n,SRC/'Models'))
        assert candidate.get('sourceSha',sha)==sha
        pool.extend([dict(ref,sourceSha=sha),dict(candidate,specified=True,forwardCode=f,reverseCode=r,sourceSha=sha)])
        if n=='27':
            edge=next(h for h in read(HERE/'Edges/hulls.json')['hulls'] if h['id']==key+'_3')
            pool.append(dict(edge,specified=True,forwardCode=208,reverseCode=21))
    assert len(pool)==22
    save(RUN/'Final/hulls.json',dict(hulls=pool))
if __name__=='__main__':choose()

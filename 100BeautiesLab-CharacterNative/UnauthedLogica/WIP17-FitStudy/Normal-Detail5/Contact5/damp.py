"""Re-test braking alone with the same 8 s profiles and the same supports."""
from supports import *
def prepare():
    pool=[]
    for h in read(RUN/'Final/hulls.json')['hulls']:
        if not h.get('specified') or h['id'].split('_')[0] not in ('27','273','280'):continue
        for level in [1,2]:
            pool.append(dict(h,id=h['id']+str(level),forwardCode=h['forwardCode']+level*1000,reverseCode=h['reverseCode']+level*1000))
    assert len(pool)==16
    save(RUN/'Damp/hulls.json',dict(hulls=pool))
if __name__=='__main__':prepare()

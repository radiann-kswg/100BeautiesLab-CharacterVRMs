"""Retain the ungrouped hit instants that contacts.measure normally reduces to three numbers."""
from fitlib import *
import inspect

def capture(n,source):
    # Keep the collision loop identical to pair_check. Return raw data just
    # before the grouping step, without changing the existing library.
    code=inspect.getsource(contacts.measure)
    anchor='    result={k:[len(v),v[0],v[-1]] for k,v in hits.items()}'
    assert code.count(anchor)==1
    scope=dict(vars(contacts),risk=pair_check.scope)
    exec(code.split(anchor)[0]+'    return dict(hits)\n',scope)
    return scope['measure'](n,source)
if __name__=='__main__':
    for n in sys.argv[1:] or UNITS:
        a=capture(n,SD/'Models')
        b=capture(n,FIT/'Models')
        extra={k:sorted(set(v)-set(a.get(k,()))) for k,v in b.items() if set(v)-set(a.get(k,()))}
        print(n,len(a),len(b),sum(map(len,extra.values())))
        save(FIT/'Receivers'/(n+'-raw.json'),dict(prior=digest(original(n)),sha=digest(edited(n)),before=a,after=b,extra=extra))
        assert not extra

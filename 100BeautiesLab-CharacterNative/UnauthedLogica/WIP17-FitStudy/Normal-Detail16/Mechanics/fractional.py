"""Check the changed windows between the first pass samples. Does not rebuild any VRM."""
from revise import *
for n in sys.argv[1:]:
    src=Model(n);rev=Model(n,out);paths=rules(n)
    info=read(out/n/'audit.json')
    assert info['model']==digest(rev.path) and info['source']==digest(src.path)
    q=audit(src,rev,paths,32)
    folder=here/'Fractional';folder.mkdir(exist_ok=True)
    save(folder/(n+'.json'),q)
    print(n,q['baseline'],q['candidate'],q['newPairs'][:6],q['longer'][:4],q['minChangedY'],flush=True)

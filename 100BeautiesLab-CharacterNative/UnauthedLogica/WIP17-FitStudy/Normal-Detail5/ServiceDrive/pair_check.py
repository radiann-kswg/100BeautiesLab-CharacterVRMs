from bore import *
import contacts
from edge_geometry import risk
def scope(n,name):
    return (name=='V2_visor' if n=='273' else risk(n,name) and (n!='30' or name.startswith('Rail door rod')))
if __name__=='__main__':
    contacts.risk=scope
    for n in sys.argv[1:]:
        root=HERE/'Receivers'
        root.mkdir(exist_ok=True)
        before=contacts.measure(n,baseline(n),True,directory=root)
        after=contacts.measure(n,HERE/'Models',False,directory=root)
        val={k:[len(before.get(k,[])),len(after.get(k,[])),len(after.get(k,set())-before.get(k,set()))] for k in sorted(before.keys()|after.keys())}
        save(root/(n+'-summary.json'),val)
        print(n,len(before),len(after),sum(t[2] for t in val.values()),flush=True)

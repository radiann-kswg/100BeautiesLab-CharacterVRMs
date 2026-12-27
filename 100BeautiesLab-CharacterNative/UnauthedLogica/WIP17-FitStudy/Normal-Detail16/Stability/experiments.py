"""Pair each supplemental trial with its own baseline. Inputs repeat IDs, so check both order and source hash."""
from summary import *
def main():
    ref={}
    for name in ['Alt','Control']:
        for r in csvrows(name+'/trials.csv'):
            if r['id']in ('06','189'):ref[(r['sha'],key(r))]=r
    assert len(ref)==60
    out={}
    for folder in ['Supports','Sweep']:
        data=list(csvrows(folder+'/trials.csv'))
        raw=list(csvrows(folder+'/traces.csv'))
        hulls=read(folder+'/hulls.json')['hulls']
        assert len(data)==60 and len(raw)==60*105 and len(hulls)==4
        assert set((r['sha'],key(r))for r in data)==set(ref)
        for i,r in enumerate(data):
            h=hulls[i//15]
            assert r['sha']==h['sha'] and r['vertices']==h['budget']==len(h['xyz'])//3
            a=ref[r['sha'],key(r)]
            if folder=='Supports' or not r['direction'] or r['mode']=='old':
                assert all(r[k]==a[k] for k in r if k not in ('cookError','vertices'))
            for j,s in enumerate(raw[i*105:(i+1)*105]):
                assert key(s)==key(r) and abs(s['s']-(j-4)/20)<1e-5
        out[folder]=[]
        for n in ('06','189'):
            pairs=[r for r in data if r['id']==n and r['direction'] and r['mode']!='old']
            for subset in ('Control','Alt','Both'):
                active=[r for r in pairs if (subset=='Both' or ((r['sha']==read('Models/'+n+'/audit.json')['sha'])==(subset=='Control')))]
                original=[ref[r['sha'],key(r)]for r in active]
                for r in active+original:r['forward']=r['direction']*r['x']
                rec=dict(id=n,source=subset,prior=aggregate(original),test=aggregate(active))
                out[folder].append(rec)
                if folder=='Sweep':
                    for field in ['prior','test']:
                        row=rec[field]
                        print(n,subset,field,row['reach'],round(row['smallest']*1000,1),*[round(row[k][op]*1000,1)for k,op in [('maxZ','maximum'),('maxZ','mean'),('stopTravel','mean'),('tailTravel','mean'),('endSpeed','mean')]])
    (here/'experiments.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()

"""Fresh input for the seven variants, using the same launch directions, hull budget and mass assumptions."""
from bank import reduce,base,Model,save,read
from pathlib import Path
p=Path(__file__).resolve().parent/'Locked'
rows=[]
for spec in read(base/'rollCheck.json'):
    n=spec['id']
    if n in ('05','06','82','89','93','124','189'):
        rows.extend(reduce(Model(n,p),spec))
assert len(rows)==7 and all(r['budget']==120 for r in rows)
(p/'Drive').mkdir(exist_ok=True)
save(p/'Drive/hulls.json',dict(hulls=rows))

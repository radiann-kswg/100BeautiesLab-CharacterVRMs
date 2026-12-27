"""Reference constant groups from the Normal-35 source. Exclude extra runner bones."""
from common5 import *
sys.path.insert(0,str(OUT.parent/'Normal-Fleet27'))
from relative import matrices, rigid_pairs, measure
ref=Rig(path('280', OUT.parent/'Normal-35/Models'))
names=list(ref.ids)
pairs=list(rigid_pairs(matrices(ref,names,False)))
data=dict(source=ref.sha,pairs=len(pairs))
for key,src in [('previous',path('280',SURFACE/'Models')),('base',path('280',OUT.parent/'Deploy-35/Models')),('detail',path('280',MODELS))]:
    data[key]=measure(src,names,pairs)
    print(key,data[key],flush=True)
save(OUT/'rigid-280.json',data)

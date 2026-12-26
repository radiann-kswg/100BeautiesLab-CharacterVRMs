import numpy as np,json,sys
p='100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/LD1-fold/ClaudeClear/paths.json';o=json.load(open(p))
for a in sys.argv[1:]:
    f,s=a.split(':');d=np.load(f'.cache/ld1clear/{f}-best{s}.npz')
    o[f]=dict(start=dict(bone=str(d['pa']),point=d['p'].round(4).tolist()),end=dict(bone=str(d['pb']),point=d['q'].round(4).tolist()),ratio=round(float(d['ratio']),4),angles={c:d[c+'_phi'].astype(int).tolist() for c in('ToGatling','ToTwin')})
open(p,'w',encoding='utf8').write('{\n'+',\n'.join(f' {json.dumps(k)}: {json.dumps(v)}' for k,v in o.items())+'\n}\n')

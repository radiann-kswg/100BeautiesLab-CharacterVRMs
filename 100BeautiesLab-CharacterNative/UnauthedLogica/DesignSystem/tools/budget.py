import json,struct,glob,os
A='Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/'
rows={}
for p in sorted(glob.glob(A+'*/*/*/*.vrm')):
    p=p.replace('\\','/');form,u=p.split('/')[-3:-1]
    raw=open(p,'rb').read();n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n])
    t=sum(d['accessors'][q['indices']]['count']//3 for m in d['meshes'] for q in m['primitives'])
    rows.setdefault(u,{})[form]=(t,len(d.get('materials',[])),len(d['skins'][0]['joints']),sum('mesh' in x for x in d['nodes']),round(len(raw)/1e6,1))
for u,r in rows.items(): print(u,'|'.join(str(r.get(f)) for f in('Normal','Armed')),'残り',[250000-r[f][0] for f in r])

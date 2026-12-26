"""骨ごとの表面と動きを npz に出す。blender -b -P dump.py -- <vrm> <out.npz>"""
import sys;sys.argv_=sys.argv[:]
import numpy as np
a=sys.argv[sys.argv.index('--')+1:]
sys.path.insert(0,'D:/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs/.cache/ld1clear')
from scan import load
d={}
for c in('ToGatling','ToTwin'):
    m,g,S,bone,par=load(a[0],c)
    for k in S:d[f'S|{c}|{k}']=S[k];d[f'B|{c}|{k}']=bone[k]
for k,(v,f) in g.items():d['V|'+k]=v;d['F|'+k]=f
for i in range(5):
    for s in 'LR':
        k=f'Fold{s}{i}_0';best=None
        a0=d[f'B|ToGatling|{k}'][:,:3,3];a1=d[f'B|ToTwin|{k}'][:,:3,3]
        for p in g:
            if p.startswith(('Fold','Bridge','Clevis')):continue
            q=[np.einsum('nji,nj->ni',d[f'S|{c}|{p}'][:,:3,:3],x-d[f'S|{c}|{p}'][:,:3,3]) for c,x in(('ToGatling',a0),('ToTwin',a1))]
            q=np.vstack(q);r=np.ptp(q,axis=0).max()
            if best is None or r<best[0]:best=(r,p,q[0])
        d['A|'+k]=np.array([best[1]]);d['P|'+k]=best[2];dist=np.linalg.norm(d['V|'+best[1]]-best[2],axis=1).min()
        print(k,best[0].round(4),best[1],best[2].round(2),'最寄り頂点まで %.1f'%dist)
np.savez(a[1],**d)

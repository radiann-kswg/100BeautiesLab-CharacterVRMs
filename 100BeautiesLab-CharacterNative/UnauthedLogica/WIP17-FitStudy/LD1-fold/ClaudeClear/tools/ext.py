import numpy as np,sys
d=np.load(sys.argv[1])
for c in('ToGatling','ToTwin'):
    for i in range(5):
        for s in 'LR':
            w=[];lo=[]
            for j in '01':
                k=f'Fold{s}{i}_{j}';S=d[f'S|{c}|{k}'];v=d['V|'+k];p=np.einsum('nij,vj->nvi',S[:,:3,:3],v)+S[:,None,:3,3];w.append(p[-1]);lo.append(p[:120,:,1].min(1))
            w=np.vstack(w);lo=np.min(lo,0);print(c,f'Fold{s}{i}','終端 z %.1f..%.1f'%(w[:,2].min(),w[:,2].max()),'床 min %.2f F%d 始め %.2f'%(lo.min(),lo.argmin()+1,lo[0]),'<<<' if lo.min()<-.01 or(c=='ToGatling' and(w[:,2].min()<-600.01 or w[:,2].max()>500.01)) else '')

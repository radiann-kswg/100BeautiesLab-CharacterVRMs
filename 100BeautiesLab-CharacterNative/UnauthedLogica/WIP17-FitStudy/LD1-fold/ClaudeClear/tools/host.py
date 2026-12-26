"""受け側3機の部品を、LD1 から見た位置で障害物として足す。cwd は .cache/ld1audit"""
import sys,json
import numpy as np
from pathlib import Path
root='D:/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs/';inp,out=sys.argv[sys.argv.index('--')+1:]
sys.path.insert(0,root+'100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/LD1-fold/Receiver')
import audit
d=dict(np.load(root+inp));fl=np.diag([-1.,1,1,1]);n=0
for u in('LE2','LR1','LR3'):
    keys=(audit.capture/(u+'.txt')).read_text(encoding='utf-8-sig').splitlines();raw=np.fromfile(audit.capture/(u+'.bin'),dtype=[('f','<i4'),('h','<i4'),('w','<f4',(len(keys),3,4))]);w=np.tile(np.eye(4),(len(raw),len(keys),1,1));w[:,:,:3,:]=raw['w']
    log=json.loads((audit.capture/(u+'.json')).read_bytes());host,_,_=audit.posed(u,'host',keys,w,log['guardVertices']>0);guest,_,_=audit.posed('LD1','LD1',keys,w);fit,_=audit.fittings(keys,w)
    clip,other=('ToTwin','ToGatling') if u=='LR3' else ('ToGatling','ToTwin');G=guest['BeltL'][0];last=np.array([np.flatnonzero(raw['f']==f)[-1] for f in range(1,146)])
    B=d[f'S|{clip}|BeltL'];T=B@fl@np.linalg.inv(G[last])
    for tag,parts in(('',host),('fit-',fit)):
        for k,(mat,v,f,*_) in parts.items():
            M=mat[last];sc=np.linalg.norm(M[0,:3,:3],axis=0);M=M.copy();M[:,:3,:3]/=sc;S=T@M@fl;V=v*sc*[-1,1,1]
            c=(V.max(0)+V.min(0))/2;r=np.linalg.norm((V.max(0)-V.min(0)))/2;p=(S[:,:3,:3]@c+S[:,:3,3])[36:]
            A=d[f'S|{clip}|HoodL'];h=(d['V|HoodL'].max(0)+d['V|HoodL'].min(0))/2;q=(B[:,:3,:3]@((d['V|BeltL'].max(0)+d['V|BeltL'].min(0))/2)+B[:,:3,3])[36:];q2=(A[:,:3,:3]@h+A[:,:3,3])[36:]
            if min(np.linalg.norm(p-q,axis=1).min(),np.linalg.norm(p-q2,axis=1).min())-r>420:continue
            key=f'H:{u}:{tag}{k}';d['V|'+key]=V;d['F|'+key]=f;d[f'S|{clip}|{key}']=S;far=np.tile(np.eye(4),(145,1,1));far[:,:3,3]=1e5;d[f'S|{other}|{key}']=far;n+=1
np.savez(root+out,**d);print('HOST',n,sorted({k.split(':',1)[1] for k in d if k.startswith('V|H:')})[:80])

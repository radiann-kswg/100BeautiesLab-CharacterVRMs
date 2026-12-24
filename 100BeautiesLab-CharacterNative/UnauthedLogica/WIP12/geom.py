import numpy as np,json,re
def load(n):
 d=np.load('pose'+n+'.npz')
 B=json.loads(str(d['links']));bis=list(d['bones']);M=d['motion']
 V={k:d['v'+k]*1000 for k in B};F={k:d['f'+k] for k in B}
 A={k:M[:,bis.index(B[k])] for k in B}
 P={k:v@A[k][0,:3,:3].T+A[k][0,:3,3]*1000-[0,0,174.7] for k,v in V.items()}
 return B,V,F,A,P

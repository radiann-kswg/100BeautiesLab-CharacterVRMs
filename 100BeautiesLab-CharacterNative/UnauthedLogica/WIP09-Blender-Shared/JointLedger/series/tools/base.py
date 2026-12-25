# base.py <unit>: build the model once and keep it (without the solid bodies), so that fitting and checks start quickly
import sys,importlib,pickle,os,hashlib,glob;sys.path[:0]=['bl','bl/bi'];from model import *
import manifold3d as m3
SRC=sorted(set(glob.glob('bl/bi/u*.py'))|{'bl/bi/%s.py'%k for k in('model','biped','quad','geo')}|{'bl/fk.py'})
def key(u):
    h=hashlib.sha1()
    for p in ['bl/bi/u%s.py'%u]+['bl/bi/%s.py'%k for k in('model','biped','quad','geo')]: h.update(open(p,'rb').read())
    return h.hexdigest()[:12]
def strip(o,d=0):
    """drop the manifold objects (they cannot be pickled; the motion does not use them)"""
    if isinstance(o,m3.Manifold): return None
    if isinstance(o,dict): return {k:strip(v,d+1) for k,v in o.items()} if d<4 else o
    if type(o) in(list,tuple): return type(o)(strip(v,d+1) for v in o) if d<4 else o
    return o
def base(u):
    p='bl/bi/cache/%s-%s.pkl'%(u,key(u));M=importlib.import_module('u'+u)
    if os.path.exists(p): m=M.U.__new__(M.U);m.__dict__.update(pickle.load(open(p,'rb')));m.R=Rig('bl/u12/rig%s.pkl'%u);m.lft=lambda k:1 if k=='L' else -1;return m
    m=M.U();m.members();d={}
    for k,v in m.__dict__.items():
        v=strip(v)
        try: pickle.dumps(v);d[k]=v
        except Exception as e: print('not kept',k)
    pickle.dump(d,open(p+'.%d'%os.getpid(),'wb'));os.replace(p+'.%d'%os.getpid(),p);return m
if __name__=='__main__': base(sys.argv[1]);print('built',sys.argv[1])

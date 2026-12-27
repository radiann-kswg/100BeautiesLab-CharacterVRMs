"""三角面どうしの交差を GPU で解く(Unity のコンピュートシェーダー TriHit)。新しいライブラリは要らない。
 g=Gpu(); g.load([(頂点 mm (n,3), 三角面 (k,3)), ...]); hit=g.run(a, b, M)   # a,b: メッシュ番号 (n,)、M: A の座標→B の座標 (n,3,4)。hit は (n,) の 0/1
 g.close()
環境変数 TRIHIT_UPROJ = 検査用 Unity プロジェクト(Assets/Editor へ TriHit.cs と TriHit.compute を写して使う)、TRIHIT_UNITY = Unity.exe。"""
import os,struct,subprocess,tempfile,time,shutil,atexit,numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent
class Gpu:
    def __init__(s):
        proj=Path(os.environ['TRIHIT_UPROJ']); ed=proj/'Assets'/'Editor'; ed.mkdir(parents=True,exist_ok=True)
        for f in ('TriHit.cs','TriHit.compute'):
            if not (ed/f).exists() or (ed/f).read_bytes()!=(here/f).read_bytes(): shutil.copyfile(here/f,ed/f)
        s.dir=Path(tempfile.mkdtemp(prefix='trihit')); s.log=s.dir/'unity.log'
        s.p=subprocess.Popen([os.environ.get('TRIHIT_UNITY','C:/Program Files/Unity/Hub/Editor/6000.7.0f1/Editor/Unity.exe'),'-batchmode',*(['-force-d3d11'] if os.name=='nt' else []),'-job-worker-count','2','-projectPath',str(proj),'-executeMethod','TriHit.Serve','-logFile',str(s.log)],env={**os.environ,'TRIHIT_DIR':str(s.dir)})
        atexit.register(s.close); t=time.time()
        while not (s.dir/'ready').exists():
            assert s.p.poll() is None,'Unity が起動に失敗した: '+str(s.log)
            assert time.time()-t<600; time.sleep(.5)
        s.device=(s.dir/'ready').read_text()
    def _send(s,b):
        (s.dir/'job.tmp').write_bytes(b); os.replace(s.dir/'job.tmp',s.dir/'job.bin'); r=s.dir/'res.bin'
        while not r.exists():
            assert s.p.poll() is None,'Unity が途中で止まった: '+str(s.log)
            time.sleep(.002)
        for _ in range(200):
            try: d=r.read_bytes(); r.unlink(); return d
            except PermissionError: time.sleep(.005)
    def load(s,meshes):
        b=[struct.pack('<ii',0,len(meshes))]
        for v,t in meshes: x=np.asarray(v,'<f4')[np.asarray(t)]; b+=[struct.pack('<i',len(x)),x.tobytes()]
        s.count=np.array([len(t) for _,t in meshes]); return struct.unpack('<i',s._send(b''.join(b)))[0]
    def run(s,a,b,M):
        n=len(a)
        if not n: return np.zeros(0,np.uint8)
        t=np.zeros(n,dtype=[('a','<i4'),('b','<i4'),('m','<f4',12)]); t['a']=a; t['b']=b; t['m']=np.asarray(M).reshape(n,12)
        o=np.argsort(s.count[t['a']],kind='stable'); h=np.frombuffer(s._send(struct.pack('<ii',1,n)+t[o].tobytes()),np.uint8); out=np.empty(n,np.uint8); out[o]=h; return out   # A の枚数が近い仕事を並べて、空回りを減らす
    def close(s):
        if s.p.poll() is None:
            (s.dir/'stop').write_text('')
            try: s.p.wait(30)
            except subprocess.TimeoutExpired: s.p.kill()
def tasks(lo,hi,T,joint,hot,off=None):
    """箱が重なる (時刻, メッシュ i, メッシュ u) と、i の座標→u の座標の変換。lo,hi: (F,n,3) 世界座標の箱、T: (F,骨,4,4)、joint: メッシュ→骨。Codex の contact.Check.query と同じ組を出す"""
    n=lo.shape[1]; hot=np.asarray(sorted(hot)); ish=np.zeros(n,bool); ish[hot]=True; tt=[]; ii=[]; uu=[]
    if off is not None: lo=lo+off; hi=hi+off
    for i in hot:
        ok=((hi>lo[:,i,None])&(lo<hi[:,i,None])).all(2); ok[:,(joint==joint[i])|(ish&(np.arange(n)<=i))]=False; t,u=np.nonzero(ok); tt.append(t); uu.append(u); ii.append(np.full(len(t),i))
    t,i,u=map(np.concatenate,(tt,ii,uu)); A=T[t,joint[i]]; B=T[t,joint[u]]; d=A[:,:3,3]-B[:,:3,3]
    if off is not None: d=d+off[t,i]-off[t,u]
    Rb=B[:,:3,:3].transpose(0,2,1); M=np.concatenate([Rb@A[:,:3,:3],(Rb@d[...,None])],2); return t,i,u,M

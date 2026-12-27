"""FCL=<python-fcl のあるフォルダ> TRIHIT_UPROJ=<検査用 Unity プロジェクト> py -3.12 -B retime.py <機番> <骨の名前の正規表現>[=t] ...
「=t」を付けると、合う骨をまとめて同じ時期にずらす(一体で動く骨用)。書いた順に重ねる。
755IU の通常試作(Normal-Detail16/Stability/Models)で、名前が合う骨の「動く時期」だけをずらして、収納途中の交差を減らす試作。
骨が親から見て動く区間 [a0,a1] を [s,s+L] へ写す(通る道と両端の姿は同じ。速さと時期だけ変わる)。F1・F88〜118・F205 は変えず、復路は対称。
1本ずつ順に、その骨の部品が当たる延べ件数(0.5 コマ刻み。新しい相手との当たりも数える)が最も減る s・L を選ぶ。2巡する。時期が変わるので新しい相手と当たる組は出る。その数は retime.json の new_pairs に残す。
書き換えるのは、その骨の CoreDeploy の位置と向きのキー、motion.json の同じトラックだけ。結果は Models/<機番>/retime.json。"""
import sys,os,json,struct,hashlib,re,time
from pathlib import Path
here=Path(__file__).resolve().parent; W=here.parent
os.environ.setdefault('NORMAL16',str(W/'Normal-Detail16')); sys.path.append(os.environ['FCL']); sys.path.insert(0,str(W/'Normal-Detail16'/'Mechanics'))
from contact import *   # Codex の道具(読むだけ)
sys.path.insert(0,str(W/'GpuHit')); from trihit import Gpu,tasks   # 三角面の交差は GPU で解く(Unity のコンピュートシェーダー)
n=sys.argv[1]; src=W/'Normal-Detail16'/'Stability'/'Models'; out=here/'Models'/n; m=Model(n,src); J=m.j; Fi=np.arange(1,206.); tt=np.minimum(Fi,206-Fi); t0=time.time()
by=defaultdict(list)
for k,(j,_,_) in m.geom.items(): by[J[j]].append(k)
kids=defaultdict(list)
for c_,p_ in m.parent.items(): kids[p_].append(c_)
sub=lambda x:[x]+[y for c_ in kids[x] for y in sub(c_)]
orig={}; log=[]
def put(x,s,L):
    T,R,a0,a1=orig[x]; u=np.clip(a0+(tt-s)*(a1-a0)/L,a0,a1); m.tracks[x,'translation']=np.array([np.interp(u,Fi,c) for c in T.T]).T; 
    if isinstance(R,Slerp): m.tracks[x,'rotation']=Slerp(Fi,R(u))
F=np.arange(1,88.01,.5); G_=Gpu(); G_.load([(v,t) for _,v,t in m.geom.values()]); print(n,'GPU',G_.device,flush=True); state={}
for spec in sys.argv[2:]:   # 「正規表現」か「正規表現=t」(合う骨をまとめて同じ時期にずらす)。順に重ねる
    pat,TOG=(spec[:-2],True) if spec.endswith('=t') else (spec,False); now=[]
    for x in J:
        if not re.search(pat,m.nodes[x]['name']) or not by[x] or x in orig: continue
        T=m.tracks.get((x,'translation')); R=m.tracks.get((x,'rotation')); assert T is not None and len(T)==205,m.nodes[x]['name']
        q=R(Fi).as_quat() if isinstance(R,Slerp) else np.zeros((205,4)); q*=np.sign((q*q[0]).sum(1))[:,None]; assert np.abs(T-T[::-1]).max()<1e-6 and np.abs(q-q[::-1]).max()<1e-5
        mv=np.flatnonzero((np.abs(np.diff(T[:88],axis=0)).max(1)>1e-7)|(np.abs(np.diff(q[:88],axis=0)).max(1)>1e-7)); orig[x]=(T.copy(),R,int(mv[0])+1,int(mv[-1])+2); state[x]=(orig[x][2],orig[x][3]-orig[x][2]); now.append(x)
    units=[now] if TOG else [[x] for x in now]; assert not TOG or len({orig[x][2:] for x in now})==1
    for rnd in range(1 if TOG else 2):
        for g in units:
            a0,a1=orig[g[0]][2:]; L0=a1-a0; best=None; cur=state[g[0]]
            cand=[]; A=[]; B=[]; MM=[]
            for L in sorted({L0,round(L0*.75)}):
                for s in sorted({a0,*range(max(2,a0-16),min(86-L,a0+16)+1,2)}):
                    lo,hi=min(a0,max(2,a0-16))-1,max(a1,a0+16+L0)+1
                    for x in g: put(x,s,L)
                    fr=F[(F>=lo)&(F<=hi)]; h=Check(m,fr); ks=[k for x in g for y in sub(x) for k in by[y]]   # 下に付いた骨の部品も一緒に動くので、床と当たりはまとめて見る
                    if (s,L)!=cur and min(((h.T[:,m.geom[k][0],1,:3]@m.geom[k][1].T).min(1)+h.T[:,m.geom[k][0],1,3]).min() for k in ks)<-1e-4: continue   # 床を割る時期は採らない
                    t_,i_,u_,M_=tasks(h.lo,h.hi,h.T,h.j,[h.idx[k] for k in ks]); cand.append((s,L,len(t_))); A.append(i_); B.append(u_); MM.append(M_)
            hit=G_.run(np.concatenate(A),np.concatenate(B),np.concatenate(MM)); o=0   # 候補をまとめて 1 回で GPU へ
            for s,L,k in cand:
                c=int(hit[o:o+k].sum()); o+=k
                if (s,L)==cur: c0=c
                if best is None or c<best[0] or (c==best[0] and abs(s-a0)<abs(best[1]-a0)): best=(c,s,L)
            if best[0]<c0:
                for x in g: state[x]=best[1:]
                log.append([pat,rnd,'+'.join(m.nodes[x]['name'] for x in g),[a0,a1],[best[1],best[1]+best[2]],c0,best[0]]); print(n,*log[-1],round(time.time()-t0),flush=True)
            for x in g: put(x,*state[x])
# 書き出し(バイナリの該当箇所を上書き)
raw=bytearray(m.path.read_bytes()); n0=struct.unpack_from('<I',raw,12)[0]; an=m.doc['animations'][0]; mot=next(m.path.parent.glob('*-motion.json')); j=json.loads(mot.read_text(encoding='utf8')); used=[s['output'] for a in m.doc['animations'] for s in a['samplers']]
for x,(s,L) in state.items():
    if (s,L)==(orig[x][2],orig[x][3]-orig[x][2]): continue
    for path,w_,new in [('translation',3,m.tracks[x,'translation'])]+([('rotation',4,m.tracks[x,'rotation'](Fi).as_quat())] if isinstance(orig[x][1],Slerp) else []):
        sm,=[an['samplers'][c['sampler']] for c in an['channels'] if c['target']=={'node':x,'path':path}]; assert used.count(sm['output'])==1
        ac=m.doc['accessors'][sm['output']]; v=m.doc['bufferViews'][ac['bufferView']]; o=28+n0+v.get('byteOffset',0)+ac.get('byteOffset',0); assert 'max' not in ac and ac['count']==205
        old=np.frombuffer(bytes(raw[o:o+820*w_]),'<f4').reshape(205,w_)
        if w_==4: new=new*np.sign((new*old).sum(1))[:,None]   # 符号は元のキーに合わせる
        new=new.astype('<f4'); assert np.abs(new[[0,204]]-old[[0,204]]).max()<2e-6 and np.abs(new[87:118]-old[87:118]).max()<2e-6; new[[0,204]]=old[[0,204]]; new[87:118]=old[87:118]; raw[o:o+820*w_]=new.tobytes()
        tk,=[q for q in j['tracks'] if q['bone']==m.nodes[x]['name'] and q['rotation']==(w_==4)]; sg=np.array([-1,1,1]) if w_==3 else np.array([1,-1,-1,1]); od=np.array(tk['data']).reshape(205,w_); assert np.abs(od-old*sg).max()<1e-6,(path,np.abs(od-old*sg).max())
        tk['data']=(new.astype(float)*sg).round(10).ravel().tolist()
out.mkdir(parents=True,exist_ok=True); (out/m.path.name).write_bytes(bytes(raw)); (out/mot.name).write_bytes(json.dumps(j,separators=(',',':'),ensure_ascii=False).encode())
for f in m.path.parent.glob('*-roll.json'): (out/f.name).write_bytes(f.read_bytes())
r=Model(n,here/'Models'); m0=Model(n,W/'Normal-Detail16'/'Stability'/'Models'); G=np.arange(1,88.001,.25); 
def gsweep(u):
    q=defaultdict(list)
    for o in range(0,len(G),120):
        h=Check(u,G[o:o+120]); t_,i_,u_,M_=tasks(h.lo,h.hi,h.T,h.j,range(len(h.keys))); hit=G_.run(i_,u_,M_)>0
        for a_,b_,c_ in zip(t_[hit],i_[hit],u_[hit]): q[h.keys[b_],h.keys[c_]].append(float(h.F[a_]))
    return q
old,new=gsweep(m0),gsweep(r); G_.close(); P,Q=m0.fk(Fi),r.fk(Fi); mid=lambda q:{k:v for k,v in q.items() if min(v)>1 and max(v)<88}; a,b=mid(old),mid(new)
res=dict(model=n,source=hashlib.sha256(m0.path.read_bytes()).hexdigest(),vrm=hashlib.sha256((out/m.path.name).read_bytes()).hexdigest(),bones=sys.argv[2:],step=.25,pairs=[len(old),len(new)],transient_pairs=[len(a),len(b)],transient_times=[sum(map(len,a.values())),sum(map(len,b.values()))],
    gone_pairs=sum(k not in new for k in old),new_pairs=[[*k,len(v)] for k,v in new.items() if k not in old],ends_max_mm=float(max(np.abs((Q-P)[[0,204]]).max(),np.abs((Q-P)[87:118]).max())),retimed=log)
res['retimed']=log
(out/'retime.json').write_text(json.dumps(res,ensure_ascii=False,indent=1),encoding='utf8'); print(n,{k:v for k,v in res.items() if k not in('retimed','source','new_pairs')},'new_pairs',len(res['new_pairs']),sum(q[2] for q in res['new_pairs']),round(time.time()-t0),flush=True)

"""FCL=<python-fcl のあるフォルダ> TRIHIT_UPROJ=<検査用 Unity プロジェクト> py -3.12 -B retime.py <機番> <骨の名前の正規表現>[=t] ...
「=t」は合う骨を1組に、「=k」は正規表現の ( ) で取れた文字が同じ骨を1組にして、同じ時期にずらす(一体で動く骨や、リンクでつながる骨用)。書いた順に重ねる。
755IU の通常試作(Normal-Detail16/Stability/Models)で、名前が合う骨の「動く時期」だけをずらして、収納途中の交差を減らす試作。
骨が親から見て動く区間 [a0,a1] を [s,s+L] へ写す(通る道と両端の姿は同じ。速さと時期だけ変わる)。F1・F88〜118・F205 は変えず、復路は対称。
1本ずつ順に、その骨の部品が途中だけ当たる延べ件数(0.5 コマ刻み。F1 か F88 で触れている組は数えない。新しい相手との当たりは数える)が最も減る s・L を選ぶ。2巡する。時期が変わるので新しい相手と当たる組は出る。その数は retime.json の new_pairs に残す。
書き換えるのは、その骨の CoreDeploy の位置と向きのキー、motion.json の同じトラックだけ。結果は Models/<機番>/retime.json。"""
import sys,os,json,struct,hashlib,re,time
from pathlib import Path
here=Path(__file__).resolve().parent; W=here.parent
os.environ.setdefault('NORMAL16',str(W/'Normal-Detail16')); sys.path.append(os.environ['FCL']); sys.path.insert(0,str(W/'Normal-Detail16'/'Mechanics'))
from contact import *   # Codex の道具(読むだけ)
sys.path.insert(0,str(W/'GpuHit')); from trihit import Gpu,tasks   # 三角面の交差は GPU で解く(Unity のコンピュートシェーダー)
n=sys.argv[1]; src=Path(os.environ.get('SRC',W/'Normal-Detail16'/'Stability'/'Models')); out=Path(os.environ.get('OUT',here/'Models'))/n   # SRC=元にする Models、OUT=書き出す Models
m=Model(n,src); J=m.j; Fi=np.arange(1,206.); tt=np.minimum(Fi,206-Fi); t0=time.time()
by=defaultdict(list)
for k,(j,_,_) in m.geom.items(): by[J[j]].append(k)
kids=defaultdict(list)
for c_,p_ in m.parent.items(): kids[p_].append(c_)
sub=lambda x:[x]+[y for c_ in kids[x] for y in sub(c_)]
human={v['node'] for v in m.doc['extensions']['VRMC_vrm']['humanoid']['humanBones'].values()}
orig={}; log=[]; bump=defaultdict(lambda:np.zeros(3)); state={}   # state[骨]=(s,L,A0,A1): 組の区間 [A0,A1] を [s,s+L] へ写す
def put(x,s,L,A0,A1):
    T,R=orig[x]; u=np.clip(A0+(tt-s)*(A1-A0)/L,A0,A1)
    if len(T)==205: m.tracks[x,'translation']=np.array([np.interp(u,Fi,c) for c in T.T]).T+bump[x]*(np.sin(np.pi*np.clip((tt-s)/L,0,1))**2)[:,None]   # bump: 動いている間だけ、親から見て横へふくらむ
    if isinstance(R,Slerp): m.tracks[x,'rotation']=Slerp(Fi,R(u))
F=np.arange(1,88.01,.5); G_=Gpu(); G_.load([(v,t) for _,v,t in m.geom.values()]); print(n,'GPU',G_.device,flush=True); nm_=len(m.geom)
h=Check(m,F); t_,i_,u_,M_=tasks(h.lo,h.hi,h.T,h.j,range(nm_)); k_=G_.run(i_,u_,M_)>0; cnt=np.zeros((nm_,nm_),int); np.add.at(cnt,(i_[k_],u_[k_]),1); cnt=cnt+cnt.T
e_=k_&((t_==0)|(t_==len(F)-1)); rest=np.zeros((nm_,nm_),bool); rest[i_[e_],u_[e_]]=rest[u_[e_],i_[e_]]=True   # F1 か F88 で触れている組。時期をずらしても変わらないので、数えない
always=cnt==len(F)   # 初めから終わりまで触れている組(リンクや軸受け)。離れる候補は採らない
for spec in sys.argv[2:]:   # 「正規表現」(1本ずつ)、「正規表現=t」(合う骨を1組に)、「正規表現=k」(正規表現の ( ) で取れた文字が同じ骨を1組に)。順に重ねる
    pat,mode=(spec[:-2],spec[-1]) if spec[-2:] in('=t','=k','=b') else (spec,''); grp=defaultdict(list)
    for x in J:
        g_=re.search(pat,m.nodes[x]['name']) if pat!='auto' else (not human&set(sub(x)) and sum(len(by[y]) for y in sub(x))<=40)   # auto: 人型の骨を下に持たない、40 メッシュ以下の骨を1本ずつ
        if not g_ or not by[x] or (x in orig and mode!='b'): continue
        if x in orig: grp[0].append((x,*state[x][2:])); continue
        T=m.tracks.get((x,'translation'),np.zeros((1,3))); R=m.tracks.get((x,'rotation')); q=R(Fi).as_quat() if isinstance(R,Slerp) else np.zeros((205,4)); q*=np.sign((q*q[0]).sum(1))[:,None]; T2=T if len(T)==205 else np.zeros((205,3))
        assert np.abs(T2-T2[::-1]).max()<1e-6 and np.abs(q-q[::-1]).max()<1e-5; mv=np.flatnonzero((np.abs(np.diff(T2[:88],axis=0)).max(1)>1e-7)|(np.abs(np.diff(q[:88],axis=0)).max(1)>1e-7))
        if not len(mv) or (mode=='b' and len(T)!=205): continue
        orig[x]=(T.copy(),R); grp[x if mode=='' or pat=='auto' else 0 if mode in 'tb' else ''.join(v for v in g_.groups() if v)].append((x,int(mv[0])+1,int(mv[-1])+2))
    for rnd in range(2 if mode=='' and pat!='auto' else 1):
        for key,gg in grp.items():
            g=[x for x,_,_ in gg]; a0,a1=min(a for _,a,_ in gg),max(b for _,_,b in gg); L0=a1-a0; best=None
            for x in g: state.setdefault(x,(a0,L0,a0,a1))
            cur=state[g[0]][:2]; cand=[]; A=[]; B=[]; MM=[]; ks=[k for x in g for y in sub(x) for k in by[y]]   # 下に付いた骨の部品も一緒に動くので、床と当たりはまとめて見る
            if mode=='b':   # 「=b」: 時期はそのまま、通り道を横へふくらませる(親から見た x・y・z の ± に 4〜24mm)。位置のキーを持つ骨だけ
                s,L=cur; fr=F[(F>=s-1)&(F<=s+L+1)]; res_=[]
                for d in [np.zeros(3)]+[np.eye(3)[i]*sg*k/1000 for i in range(3) for sg in(1,-1) for k in(4,8,12,16,24)]:
                    for x in g: bump[x]=d; put(x,*state[x])
                    h=Check(m,fr)
                    if d.any() and min(((h.T[:,m.geom[k][0],1,:3]@m.geom[k][1].T).min(1)+h.T[:,m.geom[k][0],1,3]).min() for k in ks)<-1e-4: continue
                    t_,i_,u_,M_=tasks(h.lo,h.hi,h.T,h.j,[h.idx[k] for k in ks]); cand.append((d,len(t_))); A.append(i_); B.append(u_); MM.append(M_)
                A,B=np.concatenate(A),np.concatenate(B); hit=G_.run(A,B,np.concatenate(MM)); o=0
                for d,k in cand: sl=slice(o,o+k); o+=k; res_.append((int((hit[sl]*~rest[A[sl],B[sl]]).sum()),-int((hit[sl]*always[A[sl],B[sl]]).sum()),d))
                c0,k0,_=res_[0]; c,_,d=min([q for q in res_ if q[1]<=k0],key=lambda q:(q[0],np.abs(q[2]).sum()))
                for x in g: bump[x]=d; put(x,*state[x])
                if d.any(): log.append([pat,'bump','+'.join(m.nodes[x]['name'] for x in g),[s,s+L],(d*1000).tolist(),c0,c]); print(n,*log[-1],round(time.time()-t0),flush=True)
                continue
            for L in sorted({L0,round(L0*.75)}):
                for s in sorted({a0,*range(max(2,a0-16),min(86-L,a0+16)+1,2)}):
                    lo,hi=min(a0,max(2,a0-16))-1,max(a1,a0+16+L0)+1
                    for x in g: put(x,s,L,a0,a1)
                    fr=F[(F>=lo)&(F<=hi)]; h=Check(m,fr)
                    if (s,L)!=cur and min(((h.T[:,m.geom[k][0],1,:3]@m.geom[k][1].T).min(1)+h.T[:,m.geom[k][0],1,3]).min() for k in ks)<-1e-4: continue   # 床を割る時期は採らない
                    t_,i_,u_,M_=tasks(h.lo,h.hi,h.T,h.j,[h.idx[k] for k in ks]); cand.append((s,L,len(t_))); A.append(i_); B.append(u_); MM.append(M_)
            A,B=np.concatenate(A),np.concatenate(B); hit=G_.run(A,B,np.concatenate(MM)); o=0; res_=[]   # 候補をまとめて 1 回で GPU へ
            for s,L,k in cand: sl=slice(o,o+k); o+=k; res_.append((s,L,int((hit[sl]*~rest[A[sl],B[sl]]).sum()),int((hit[sl]*always[A[sl],B[sl]]).sum())))
            c0,k0=next(q[2:] for q in res_ if q[:2]==cur)
            for s,L,c,k in res_:
                if k<k0: continue   # 触れ続けていた組が離れる
                if best is None or c<best[0] or (c==best[0] and abs(s-a0)<abs(best[1]-a0)): best=(c,s,L)
            if best[0]<c0:
                for x in g: state[x]=(*best[1:],a0,a1)
                log.append([pat,rnd,'+'.join(m.nodes[x]['name'] for x in g),[a0,a1],[best[1],best[1]+best[2]],c0,best[0]]); print(n,*log[-1],round(time.time()-t0),flush=True)
            for x in g: put(x,*state[x])
# 書き出し(バイナリの該当箇所を上書き)
raw=bytearray(m.path.read_bytes()); n0=struct.unpack_from('<I',raw,12)[0]; an=m.doc['animations'][0]; mot=next(m.path.parent.glob('*-motion.json')); j=json.loads(mot.read_text(encoding='utf8')); used=[s['output'] for a in m.doc['animations'] for s in a['samplers']]
for x,(s,L,A0,A1) in state.items():
    if (s,L)==(A0,A1-A0) and not bump[x].any(): continue
    for path,w_,new in ([('translation',3,m.tracks[x,'translation'])] if len(orig[x][0])==205 else [])+([('rotation',4,m.tracks[x,'rotation'](Fi).as_quat())] if isinstance(orig[x][1],Slerp) else []):
        sm,=[an['samplers'][c['sampler']] for c in an['channels'] if c['target']=={'node':x,'path':path}]; assert used.count(sm['output'])==1
        ac=m.doc['accessors'][sm['output']]; v=m.doc['bufferViews'][ac['bufferView']]; o=28+n0+v.get('byteOffset',0)+ac.get('byteOffset',0); assert 'max' not in ac and ac['count']==205
        old=np.frombuffer(bytes(raw[o:o+820*w_]),'<f4').reshape(205,w_)
        if w_==4: new=new*np.sign((new*old).sum(1))[:,None]   # 符号は元のキーに合わせる
        new=new.astype('<f4'); assert np.abs(new[[0,204]]-old[[0,204]]).max()<2e-6 and np.abs(new[87:118]-old[87:118]).max()<2e-6; new[[0,204]]=old[[0,204]]; new[87:118]=old[87:118]; raw[o:o+820*w_]=new.tobytes()
        tk,=[q for q in j['tracks'] if q['bone']==m.nodes[x]['name'] and q['rotation']==(w_==4)]; sg=np.array([-1,1,1]) if w_==3 else np.array([1,-1,-1,1]); od=np.array(tk['data']).reshape(205,w_); assert np.abs(od-old*sg).max()<1e-6,(path,np.abs(od-old*sg).max())
        tk['data']=(new.astype(float)*sg).round(10).ravel().tolist()
out.mkdir(parents=True,exist_ok=True); (out/m.path.name).write_bytes(bytes(raw)); (out/mot.name).write_bytes(json.dumps(j,separators=(',',':'),ensure_ascii=False).encode())
for f in m.path.parent.glob('*-roll.json'): (out/f.name).write_bytes(f.read_bytes())
r=Model(n,out.parent); m0=Model(n,src); G=np.arange(1,88.001,.25); 
def gsweep(u):
    q=defaultdict(list)
    for o in range(0,len(G),120):
        h=Check(u,G[o:o+120]); t_,i_,u_,M_=tasks(h.lo,h.hi,h.T,h.j,range(len(h.keys))); hit=G_.run(i_,u_,M_)>0
        for a_,b_,c_ in zip(t_[hit],i_[hit],u_[hit]): q[h.keys[b_],h.keys[c_]].append(float(h.F[a_]))
    return q
old,new=gsweep(m0),gsweep(r); G_.close(); P,Q=m0.fk(Fi),r.fk(Fi); mid=lambda q:{k:v for k,v in q.items() if min(v)>1 and max(v)<88}; a,b=mid(old),mid(new)
res=dict(model=n,source=hashlib.sha256(m0.path.read_bytes()).hexdigest(),vrm=hashlib.sha256((out/m.path.name).read_bytes()).hexdigest(),bones=sys.argv[2:],step=.25,pairs=[len(old),len(new)],transient_pairs=[len(a),len(b)],transient_times=[sum(map(len,a.values())),sum(map(len,b.values()))],
    gone_pairs=sum(k not in new for k in old),new_pairs=[[*k,len(v)] for k,v in new.items() if k not in old],always_pairs=sum(len(v)==len(G) for v in old.values()),lost_contact=[[*k,len(G)-len(new.get(k,()))] for k,v in old.items() if len(v)==len(G) and len(new.get(k,()))<len(G)],ends_max_mm=float(max(np.abs((Q-P)[[0,204]]).max(),np.abs((Q-P)[87:118]).max())),retimed=log)
res['retimed']=log
(out/'retime.json').write_text(json.dumps(res,ensure_ascii=False,indent=1),encoding='utf8'); print(n,{k:v for k,v in res.items() if k not in('retimed','source','new_pairs','lost_contact','bones')},'lost_contact',len(res['lost_contact']),'new_pairs',len(res['new_pairs']),sum(q[2] for q in res['new_pairs']),round(time.time()-t0),flush=True)

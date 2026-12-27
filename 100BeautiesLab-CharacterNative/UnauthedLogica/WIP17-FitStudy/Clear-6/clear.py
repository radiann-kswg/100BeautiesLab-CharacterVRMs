"""FCL=<python-fcl のあるフォルダ> py -3.12 -B clear.py <機番>...
通常6機(Detail-6/Models)の、収納途中だけに出る部品どうしの交差を、短い退避で減らす試作。考え方と道具は Codex の Normal-Detail16(Mechanics/contact.py の三角面の交差検査、Stability/explore.py の探し方)に合わせた。
 対象   F1 と F88 では当たらず途中だけ当たる組。その片方が、自分の位置キーを持つ骨(とその下の骨)に付いた 12 メッシュ以下の部品で、当たる区間が 14 コマ以下のもの
 退避   親の骨から見て一定の向きへ最大 10mm、区間の前後 3 コマでなめらかに出入りする。F1・F88〜118・F205 は動かさない。復路は対称
 採る条件 その区間(1/4 コマ刻み)で、どの組も新しい時刻に当たらない。床から 0.3mm 以上。人型の骨・灯・表示・端子・刻印の部品は動かさない
書き換えるのは、退避した骨の CoreDeploy の位置キーと motion.json の同じトラックだけ(バイナリの該当箇所を上書き)。結果は Models/<機番>/clear.json。"""
import sys,os,json,struct,hashlib,time,itertools
from pathlib import Path
here=Path(__file__).resolve().parent; W=here.parent
os.environ.setdefault('NORMAL16',str(W/'Normal-Detail16')); sys.path.append(os.environ['FCL']); sys.path.insert(0,str(W/'Normal-Detail16'/'Mechanics'))
from contact import *   # Model・Check・sweep・ramp・np (Codex の道具。読むだけ)
SKIP=['pin ','signal','state','number','conductor','glyph',' light',' pip','screen','port hinge','cable','engraving','letter']; STEP=4; I=np.arange(1,89.)
V=np.array([t for t in itertools.product((-1.,0.,1.),repeat=3) if any(t)]); V=V[np.argsort(np.linalg.norm(V,axis=1),kind='stable')]
scale=lambda a,b,c,d,F: np.interp(F,I,ramp(a,b,I)*(1-ramp(c,d,I)))[:,None]   # キーは整数コマにだけあるので、間は直線
def search(m,log):
    J=m.j; jn={x:i for i,x in enumerate(J)}; kids=defaultdict(list); by=defaultdict(list)
    for c,p in m.parent.items(): kids[p].append(c)
    for k,(j,_,_) in m.geom.items(): by[J[j]].append(k)
    sub=lambda x: [x]+[y for c in kids[x] for y in sub(c)]
    human={v['node'] for v in m.doc['extensions']['VRMC_vrm']['humanoid']['humanBones'].values()}
    F=np.arange(1,88.001,1/STEP); w=Check(m,F); base=w.query(list(m.geom)); Tw=m.fk(F,True); tr={k for k,v in base.items() if v[0]>1 and v[-1]<88}
    work=[]
    for x in J:
        if len(m.tracks.get((x,'translation'),()))!=205 or m.parent.get(x) not in jn or human&set(sub(x)): continue
        keys=[k for y in sub(x) for k in by[y]]; ks=set(keys)
        if not keys or len(keys)>12 or any(s in k.lower() for k in keys for s in SKIP): continue
        ts=np.array(sorted({t for k in tr if (k[0] in ks)!=(k[1] in ks) for t in base[k]})); covered=set()
        runs=[r for r in np.split(ts,np.flatnonzero(np.diff(ts)>1.5/STEP)+1) if len(r) and r[0]>=2 and r[-1]<=86 and r[-1]-r[0]<=14]
        for r in sorted(runs,key=len,reverse=True):
            b,c=int(r[0]),int(np.ceil(r[-1])); a,d=max(b-3,1),min(88,c+3)
            if (a==1 and b<3) or covered&set(range(b,c+1)): continue
            covered|=set(range(a,d+1)); work.append((len(r),x,keys,a,b,c,d))
    work.sort(key=lambda t:(-t[0],t[1],t[3])); acc=defaultdict(lambda:np.zeros((len(F),3))); paths=[]
    for cnt,x,keys,a,b,c,d in work:
        sl=slice((a-1)*STEP,(d-1)*STEP+1); fr=F[sl]; h=Check(m,fr); h.cache=w.cache; R=Tw[sl,jn[m.parent[x]],:3,:3]; g=scale(a,b,c,d,fr); ks=set(keys)
        bottom=np.minimum.reduce([(h.T[:,m.geom[k][0],1,:3]@m.geom[k][1].T).min(1)+h.T[:,m.geom[k][0],1,3] for k in keys])+acc[keys[0]][sl,1]
        if bottom.min()<.3: continue
        now={k:v[sl] for k,v in acc.items()}; before=h.query(keys,shift=now); mine=lambda q: {k:v for k,v in q.items() if k in tr and (k[0] in ks)!=(k[1] in ks)}; b0=mine(before)
        if not b0: continue
        best=None
        for rad in (1.25,3,5.5,8):
            for p in V*rad:
                if np.linalg.norm(p)>10 or np.linalg.norm(p)/(b-a)>3.7: continue
                off=(R@p)*g
                if (bottom+off[:,1]).min()<.3: continue
                new=h.query(keys,shift={**now,**{k:now.get(k,0)+off for k in keys}})
                if any(set(v)-set(before.get(k,())) for k,v in new.items()): continue
                n1=mine(new); gone=len(b0)-len(n1); loss=sum(map(len,b0.values()))-sum(map(len,n1.values())); merit=gone*18+loss-.25*np.linalg.norm(p)
                if (gone or loss>=4) and (best is None or merit>best[0]+1e-9): best=(merit,gone,loss,p)
        if best:
            p=best[3]; paths.append([m.nodes[x]['name'],a,b,c,d,[float(v) for v in p]]); full=(Tw[:,jn[m.parent[x]],:3,:3]@p)*scale(a,b,c,d,F)
            for k in keys: acc[k]=acc[k]+full
            log(f'{m.nodes[x]["name"]} F{a}-{d} {p.tolist()} 組 -{best[1]} 延べ -{best[2]}')
    return paths,len(work)
def write(m,paths,out):
    Fi=np.arange(1,206.); t=np.minimum(Fi,206-Fi); delta=defaultdict(lambda:np.zeros((205,3))); idx={m.nodes[i]['name']:i for i in m.j}; assert len(idx)==len(m.j)
    for name,a,b,c,d,p in paths: delta[idx[name]]+=np.array(p)*(ramp(a,b,t)*(1-ramp(c,d,t)))[:,None]
    raw=bytearray(m.path.read_bytes()); n0=struct.unpack_from('<I',raw,12)[0]; an,=m.doc['animations']; mot=next(m.path.parent.glob('*-motion.json')); j=json.loads(mot.read_text(encoding='utf8'))
    for x,off in delta.items():
        assert not off[[0,204]].any() and not off[87:118].any()
        s,=[an['samplers'][c['sampler']] for c in an['channels'] if c['target']['node']==x and c['target']['path']=='translation']; assert sum(q['output']==s['output'] for q in an['samplers'])==1
        ac=m.doc['accessors'][s['output']]; v=m.doc['bufferViews'][ac['bufferView']]; o=28+n0+v.get('byteOffset',0)+ac.get('byteOffset',0); assert 'max' not in ac and ac['count']==205
        old=np.frombuffer(bytes(raw[o:o+2460]),'<f4').reshape(205,3); new=(old+off*.001).astype('<f4'); raw[o:o+2460]=new.tobytes()
        tk,=[q for q in j['tracks'] if q['bone']==m.nodes[x]['name'] and not q['rotation']]; assert np.abs(np.array(tk['data']).reshape(205,3)-old*[-1,1,1]).max()<1e-7
        tk['data']=[round(float(q),8) for q in (new.astype(float)*[-1,1,1]).ravel()]
    out.mkdir(parents=True,exist_ok=True); (out/m.path.name).write_bytes(bytes(raw)); (out/mot.name).write_bytes(json.dumps(j,separators=(',',':'),ensure_ascii=False).encode())
def audit(m,r):
    F=np.arange(1,88.001,1/STEP); old,new=[sweep(u,list(u.geom),F) for u in (m,r)]; P,Q=m.fk(np.arange(1,206.)),r.fk(np.arange(1,206.)); assert np.array_equal(P[[0,204]],Q[[0,204]]) and np.array_equal(P[87:118],Q[87:118])
    mid=lambda q: {k:v for k,v in q.items() if min(v)>1 and max(v)<88}; a,b=mid(old),mid(new)
    return dict(step=1/STEP,pairs=[len(old),len(new)],transient_pairs=[len(a),len(b)],transient_times=[sum(map(len,a.values())),sum(map(len,b.values()))],
        new_pairs=[list(k) for k in new if k not in old],longer=[[*k,len(old[k]),len(v)] for k,v in new.items() if k in old and len(v)>len(old[k])],new_times=sum(len(set(v)-set(old.get(k,()))) for k,v in new.items()),
        move_max_mm=round(float(np.linalg.norm((Q-P)[...,:3,3],axis=-1).max()),3))
for n in sys.argv[1:]:
    t0=time.time(); m=Model('7274IS'+n,W/'Detail-6'/'Models'); out=here/'Models'/('7274IS'+n); lines=[]; pj=out/'paths.json'; out.mkdir(parents=True,exist_ok=True)
    if not pj.exists(): pj.write_text(json.dumps(search(m,lambda s:print(n,s,flush=True))[0],ensure_ascii=False),encoding='utf8')   # 探すのに時間がかかるので、見つけた退避は先に残す
    paths=json.loads(pj.read_text(encoding='utf8')); write(m,paths,out)
    r=dict(model='7274IS'+n,source=hashlib.sha256(m.path.read_bytes()).hexdigest(),vrm=hashlib.sha256((out/m.path.name).read_bytes()).hexdigest(),paths=paths,**audit(m,Model('7274IS'+n,here/'Models')))
    (out/'clear.json').write_text(json.dumps(r,ensure_ascii=False,indent=1),encoding='utf8'); print(n,{k:v for k,v in r.items() if k not in('paths','source','vrm')},round(time.time()-t0),flush=True)

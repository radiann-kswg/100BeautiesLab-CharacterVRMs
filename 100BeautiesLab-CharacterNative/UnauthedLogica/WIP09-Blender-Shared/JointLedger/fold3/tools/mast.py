import os;os.environ['TK']='[77,83,81,86]';os.environ['FQ']='bl/jnt/fq5.json';exec(open('bl/jnt/full4.py').read());C=Full()
print([(f,)+tuple(np.round((np.linalg.inv(full(q,f)[0]['Guide022']@np.linalg.inv(Xc[88]['Guide022']))@full(q,f)[0]['Guide011']@np.linalg.inv(Xc[88]['Guide011']))[:3,3],1)) for f in (1,6,10,14,18,30,36,40,44,48,52,56,60,70,80,88)])
def cyl2(a,b,r): return trimesh.creation.cylinder(radius=r,segment=np.array([a,b],float),sections=12)
def mastX(X):
    Pb=X['Guide022']@np.linalg.inv(Xc[88]['Guide022']);W=X['Guide011']@np.linalg.inv(Xc[88]['Guide011']);return Pb@T([0,0,(np.linalg.inv(Pb)@W)[2,3]])
c=[((x,y,b),cyl2((x,y,253),(x,y,b),4.5)) for x in (0,10,20,30,40,48) for y in range(-46,50,8) for b in (124,136)];res={k:collections.defaultdict(list) for k,_ in c}
for f in list(range(1,89,4)):
    X,P=full(q,f);[C.cm.set_transform(b,x) for b,x in X.items()]
    for k,x in P.items(): C.cm.set_transform(k,x);C.cm.set_transform(k+' R',MX4@x@MX4)
    M=mastX(X)
    for key,m in c:
        h,n,d=C.cm.in_collision_single(m,M,return_names=True,return_data=True);dp={}
        for e in d:
            o=[z for z in e.names if z!='__external'][0]
            if o not in ('Guide011','Guide022'): dp[o]=max(dp.get(o,0),e.depth)
        for o,v in dp.items():
            if v>.5: res[key][o if o not in REST else lab3(o)].append((f,round(v,1)))
for k,r in sorted(res.items(),key=lambda x:sum(v for l in x[1].values() for _,v in l))[:14]: print(k,{o:(max(v for _,v in l),l[0][0],l[-1][0],len(l)) for o,l in r.items()})

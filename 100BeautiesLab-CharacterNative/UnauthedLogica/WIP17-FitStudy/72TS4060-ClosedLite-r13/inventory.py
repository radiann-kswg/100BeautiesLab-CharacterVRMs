from source13 import *
def run(folder):
    src=source()
    hits=np.load(D/"4060-visibility.npz")["hits"]
    counts={}
    top=Counter()
    start=0
    for n in src.nodes[1:]:
        R,t=verify.rigid(n)
        group=n["name"].split("__")[0]
        for m,x,f,uv in geometry(src,n):
            rad=np.linalg.norm(x@R.T+t*1000-C,axis=1)[f].max(1)
            h=hits[start:start+len(f)]
            start+=len(f)
            high=(rad>=174.5999)
            vis=h>0
            if group=="Armor":top.update(np.round(rad,2).tolist())
            counts.setdefault(group,np.zeros(8,int))[:]+=[len(f),high.sum(),vis.sum(),(vis|high).sum(),h.sum(),h[~high].sum(),(h>=4).sum(),(h>=10).sum()]
    for tag,vals in counts.items():print(tag,vals)
    print(sum(counts.values()),top.most_common(18))
if __name__=="__main__":execute(run)

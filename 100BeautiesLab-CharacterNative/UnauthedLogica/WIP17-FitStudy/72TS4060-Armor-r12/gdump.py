import sys; from pathlib import Path
exec(open(Path(sys.argv[sys.argv.index("--")+1])/"groups.py",encoding="utf8").read().replace('if __name__=="__main__":','if 0:'))
B=json.load(open(W/"groups.json")); o={}
for n in B:
    g=GR[n]
    for p,(pos,R) in zip(g["M"],poses(g,B[n]["s"])):
        R=np.array(R); o[p["name"]+"_p"]=pos; o[p["name"]+"_R"]=R
        if g["sym"]: M=np.diag([-1.,1,1]); q=p["name"][:-2]+"L"+p["name"][-1]; o[q+"_p"]=pos*[-1,1,1]; o[q+"_R"]=M@R@M
for p in PL: e=np.linalg.norm(o[p["name"]+"_p"][-1]-p["fin"]-seats[p["name"]]) ; assert e<.05,(p["name"],e); assert abs(o[p["name"]+"_R"][-1]-p["R"]).max()<1e-5; assert np.linalg.norm(o[p["name"]+"_p"][0]-p["c"])<1e-6
np.savez(W/"poses.npz",**o); print("dumped",len(o)//2)

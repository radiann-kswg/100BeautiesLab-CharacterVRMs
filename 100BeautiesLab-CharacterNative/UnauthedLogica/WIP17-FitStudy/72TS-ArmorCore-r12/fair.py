from rig import *
from link import *
def main(folder):
    k=sys.argv[1]
    m=Model(k)
    rows=json.loads((D/"work"/(k+"-routes.json")).read_bytes())
    require(sorted(x["plate"] for x in rows)==sorted(m.names0),"incomplete")
    m.prepare(folder)
    path=folder/"routes.json"
    path.write_text(json.dumps(rows),"utf8")
    host.blender(D/"fair_gpu.py",folder)
    if k=="4030":
        host.blender(D/"repair_gpu.py",folder)
    out=json.loads(path.read_bytes())
    for i,row in enumerate(out):
        p=np.asarray(row["points"])
        r=row["radius"]
        for z in range(p.shape[1]-1):
            a,b=p[:,z],p[:,z+1]
            assert against(out[:i],np.arange(103),a,b,r).all()
            if k=="4052":assert wheel_free(a[92:],b[92:],r).all()
        assert np.max(abs(p[:,[0,-1]]-m.world(np.arange(103)[:,None],np.array(row["faces"]))))<.0001
    (D/"work"/(k+"-fair.json")).write_bytes(path.read_bytes())
if __name__=="__main__":execute(main)

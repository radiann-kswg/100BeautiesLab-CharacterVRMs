"""Encode matching, unmodified physics samples in separate comparison VRMs."""
from bore import *
import ride, supports
import csv
def ref(test,code,dir):
    raw=np.memmap(TMP/test/'origins.bin',mode='r',dtype='<f4').reshape(-1,7)
    cursor=0
    with (HERE/test/'scan.csv').open() as stream:
        for t in csv.DictReader(stream):
            hz=int(float(t['hz']));end=cursor+hz*8+hz//4
            if float(t['profile'])==code and float(t['direction'])==dir and hz==360 and abs(float(t['friction'])-.5)<.0001 and '_A_' in t['id']:
                return raw[cursor:end].copy()
            cursor=end
    raise KeyError(code)

def prepare(n,code1,code2,test):
    # Only drop the two obsolete root clips. Reuse all physical joints and all current mesh data.
    route(n)
    model=V.path(n,HERE/'Models')
    folder=TMP/'Replay'/'Models'/model.parent.name
    folder.mkdir(exist_ok=True,parents=True)
    f=V.File(model)
    f.doc['animations']=[a for a in f.doc['animations'] if a['name'] not in ('CoreForward','CoreReverse')]
    dest=folder/model.name
    f.write(dest)
    uid=V.digest(dest)
    for key in ['balance','motion','rest','surface']:
        path=model.parent/(model.parent.name+'-'+key+'.json')
        d=read(path)
        if 'trial' in d:d['trial']=uid
        save(folder/path.name,d)
    hs={h['id']:h for h in read(HERE/'Confirm/hulls.json')['hulls']}
    id=n+'_A_3'
    hs[id]['sourceSha']=uid
    data={id+'_f':ref('Confirm',code1,1),id+'_b':ref(test,code2,-1)}
    np.savez_compressed(HERE/(n+'-representative.npz'),**data)
    ride.SRC=supports.SRC=TMP/'Replay'
    ride.HERE=HERE
    rig,P,ids=supports.geometry(n,hs[id]['phi'])
    ctx=moderngl.create_standalone_context(require=430)
    info=ride.bake(n,ctx,data,hs)
    ctx.release()
    info.update(forward=code1,reverse=code2,reverseSet=test,shapeSource=read(HERE/(n+'-route.json'))['sha'])
    save(HERE/(n+'-bake.json'),info)
if __name__=='__main__':prepare(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])

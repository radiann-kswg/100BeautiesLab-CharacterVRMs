"""Read the independent Play Mode trace. Does not launch Unity."""
import sys,json,csv,hashlib
from pathlib import Path
from math import dist
from itertools import islice
import numpy as np
from dial import h,HERE,W,DIAL,CROWN

def rows(file):
    with file.open(encoding='utf-8-sig') as f:return list(islice(csv.DictReader(f),805))

def run(folder):
    inputs={v['id']:v for v in h.read(folder/'inputs.json')['items']}
    output={}
    for k in ['4030','4052']:
        base=W/'72TS-Path-r12/Lite'
        previous,=base.glob(k+'-????????.json')
        record=h.read(previous)
        normal=W/'72TS-Serial-r14'/k
        assert inputs[k]['sha']==record['vrm']['sha'] and inputs[k]['hidden']==record['vrm']['core_faces']
        assert inputs[k+'N']['sha']==h.sha(normal/f'72TS{k}-Normal-r14-WIP.vrm')
        control,trace=[rows(base/(previous.stem+'-'+part+'.csv')) for part in ('control','transfer')]
        path=folder/(k+'.csv')
        actual=rows(path)
        assert len(actual)==len(control)==805 and len(trace)==601
        motion=h.paths(*h.unpack(normal/'CoreDeploy.glb'))
        t,pos,m=motion[DIAL,'translation']
        assert m=='STEP' and np.array_equal(pos,motion[CROWN,'translation'][1])
        xyz=lambda r,n:[float(r[n+'_'+a]) for a in 'xyz']
        delta=[]
        dial=[]
        for j,(plan,row) in enumerate(zip(control,actual)):
            assert int(row['frame'])==int(plan['frame'])==j
            assert int(row['showNormal'])==int(plan['draw_normal'])
            i=int(plan['dock_frame'])
            assert abs(float(row['tDock'])-i/24)<.000005
            x,y,z=[float(trace[i][a]) for a in 'XYZ']
            delta.append(dist([-x,z,-y],xyz(row,'Transfer__Core')))
            if int(row['showNormal']):
                f=int(plan['normal_frame'])
                assert abs(float(row['tNormal'])-f/24)<.000005
                origin=np.array([float(plan['normal_glTF_'+a+'_m']) for a in 'XYZ'])
                x,y,z=pos[np.searchsorted(t.astype(float),f/24,'right')-1]
                target=(origin+[x,z,-y])*[-1000,1000,1000]
                assert dist(xyz(row,CROWN),xyz(row,DIAL))<.001
                for name in [CROWN,DIAL]:
                    dial.append(dist(target,xyz(row,name)))
        switch=max(float(actual[i]['joinMM']) for i in (300,504))
        print(k,max(delta),switch,max(dial),len(dial))
        assert max(delta)<.001 and switch<.001 and max(dial)<.001 and len(dial)==410
        output[k]=dict(armed=inputs[k]['sha'],normal=inputs[k+'N']['sha'],csv=hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
                       frames=len(delta),max_center_mm=max(delta),switch_mm=switch,
                       center_tracks=[name for name in (CROWN,DIAL) if name+'_x' in actual[0]],
                       max_plate_center_mm=max(dial))
    data=(json.dumps(output,indent=2)+'\n').encode()
    file=HERE/'unity.json'
    if not file.exists():
        with file.open('xb') as f:f.write(data)
    assert file.read_bytes()==data

if __name__=='__main__':
    run(Path(sys.argv[1]) if len(sys.argv)>1 else W/'72TS-Unity-r13/serial')

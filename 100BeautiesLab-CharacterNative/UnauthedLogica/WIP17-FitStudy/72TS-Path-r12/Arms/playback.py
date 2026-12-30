"""Join the Unity log to the 805 scheduled poses. No editor or geometry rebuild."""
import json,csv,sys,hashlib
from pathlib import Path
from itertools import islice
from math import dist

HERE=Path(__file__).resolve().parent
W=HERE.parent.parent


def run(case):
    base=HERE if case!='lite' else HERE.parent/'Lite'
    unity=W/'72TS-Unity-r13'/case
    inputs={x['id']:x for x in json.loads((unity/'inputs.json').read_bytes())['items']}
    out={}
    for k in ['4030','4052']:
        source,=base.glob(k+'-????????.json')
        report=json.loads(source.read_bytes())
        assert inputs[k]['sha']==report['vrm']['sha']
        assert inputs[k]['hidden']==report['vrm']['core_faces']
        normal=inputs[k+'N']['sha']
        if case=='full':assert normal==report['normal_vrm']
        else:assert normal==json.loads((W/'72TS-Smooth-r13'/k/'support.json').read_bytes())['vrm']
        def rows(part):
            with source.with_name(source.stem+'-'+part+'.csv').open() as f:return list(csv.DictReader(f))
        schedule,trace=rows('control'),rows('transfer')
        assert len(schedule)==805 and len(trace)==601
        path=unity/(k+'.csv')
        with path.open(encoding='utf-8-sig') as f:actual=list(islice(csv.DictReader(f),805))
        assert len(actual)==805
        delta=[]
        for j,(plan,sample) in enumerate(zip(schedule,actual)):
            assert int(sample['frame'])==int(plan['frame'])==j
            assert int(sample['showNormal'])==int(plan['draw_normal'])
            index=int(plan['dock_frame'])
            assert abs(float(sample['tDock'])-index/24)<.000005
            if int(sample['showNormal']):assert abs(float(sample['tNormal'])-int(plan['normal_frame'])/24)<.000005
            xyz=[float(trace[index][a]) for a in 'XYZ']
            measured=[float(sample['Transfer__Core_'+a]) for a in 'xyz']
            delta.append(dist([-xyz[0],xyz[2],-xyz[1]],measured))
        peak=max(delta)
        switch=max(float(actual[i]['joinMM']) for i in [300,504])
        assert peak<.001 and switch<.001
        out[k]=dict(armed=inputs[k]['sha'],normal=normal,unity_csv=hashlib.sha256(path.read_bytes()).hexdigest(),
                    checked=len(delta),peak_mm=peak,peak_frame=delta.index(peak),switch_mm=switch,final_mm=delta[-1])
        print(case,k,peak,switch,delta[-1])
    file=base/('unity-'+case+'.json')
    result=(json.dumps(out,indent=2)+'\n').encode()
    if not file.exists():
        with file.open('xb') as f:f.write(result)
    assert file.read_bytes()==result


if __name__=='__main__':
    for case in sys.argv[1:]:
        assert case in ('full','smooth','lite')
        run(case)

"""Check Unity's measurements against independent dock and transfer results."""
import csv
import sys
from scipy.spatial.transform import Rotation
from pathlib import Path
import json
import numpy as np

here = Path(__file__).resolve().parent
run = Path(sys.argv[1])
path = here.parent / "72TS-Path-r12" / "Arms"
info = json.loads((run / "inputs.json").read_bytes())["items"]


def audit(item):
    k = item["id"]
    rows = np.loadtxt(run / (k + ".csv"), delimiter=",", skiprows=1)
    assert np.all(np.isfinite(rows))
    assert len(rows) == item["extra"] + 805
    assert np.array_equal(rows[:, 0], np.arange(len(rows)))
    main = rows[:805]
    control, = path.glob(k+"-*-control.csv")
    ref = np.loadtxt(control, delimiter=",", skiprows=1)
    assert np.array_equal(main[:, 3], ref[:, 4])
    assert np.max(abs(main[:, 1:3] * 24 - ref[:, 1:3])) < .0001
    world = np.loadtxt(str(control).replace("-control.csv", "-transfer.csv"), delimiter=",",
                       skiprows=1, usecols=[1, 2, 3])
    center = (world * [-1, -1, 1])[:, [0, 2, 1]]
    error = abs(center[ref[:, 1].astype(int)]-main[:, 8:11])
    parked = main[300:505, 8:11]
    assert np.max(abs(parked-parked[0])) < .0005
    assert np.max(error) < .002
    assert rows[:, 4].max() <= .01 and rows[:, 5].max() <= .01
    assert abs(rows[:, 6:8]).max() < .002
    # Record the dial separately on r14 to verify concentricity with the fixed rim.
    width = 9
    if run.name == "serial":
        width = 12
        delta = main[300:505, -9:-6] - main[300:505, -3:]
        assert np.max(np.linalg.norm(delta,axis=1)) < .001
    reverse = abs(main[:, 8:-width]-main[::-1, 8:-width]).max()
    normal = abs(main[300:505, -width:]-main[504:299:-1, -width:]).max()
    assert max(reverse, normal) < .002
    lower = main[:, 11:17]
    assert abs(lower[:98]-lower[:-99:-1]).max() < .002
    normals, = [r for r in info if r["id"] == k+"N"]
    edges = np.loadtxt(run / (k + "-normal-edges.csv"), delimiter=",", skiprows=1)
    assert np.array_equal(edges[:, 0], np.arange(205, 205+normals["extra"]))
    assert np.isfinite(edges).all() and edges[:,2:].max() < .01
    images = sorted(run.glob(k+"-*.png"))
    assert len(images)==(54 if run.name in ("serial","lite") else 49),len(images)
    # Measure motion from the actual Unity socket transforms in order, including reversal.
    sockets={}
    with (run/(k+"-joints.csv")).open() as f:
        for sample,link,*q in list(csv.reader(f))[1:]:
            series=sockets.setdefault(link,[])
            assert int(sample)==len(series)
            series.append(list(map(float,q)))
    assert len(sockets)>=33
    peaks={}
    axes=[]
    shift=[]
    twist=[]
    for link,records in sockets.items():
        track=np.array(records)
        assert track.shape==(205,7) and np.isfinite(track).all()
        assert np.array_equal(track,track[::-1])
        R=Rotation.from_quat(track[:,3:])
        unit=R.as_matrix()[:,:,2]
        q=np.degrees(np.arccos(np.clip((unit[1:]*unit[:-1]).sum(1),-1,1)))
        t=np.degrees((R[:-1].inv()*R[1:]).magnitude())
        shift.append(1000*np.linalg.norm(np.diff(track[:,:3],axis=0),axis=1))
        peaks[link]=dict(maxAxisDeg=float(q.max()),at=int(q.argmax()),maxRotationDeg=float(t.max()))
        axes.append(q)
        twist.append(t)
    name = max(peaks,key=lambda n:peaks[n]["maxAxisDeg"])
    joints=dict(count=len(peaks),peak=name,axisDeg=float(np.max(axes)),rmsDeg=float(np.mean(np.square(axes))**.5),
                maxRotationDeg=float(np.max(twist)),maxShiftMM=float(np.max(shift)),perSocket=peaks)
    stat=here.parent/("72TS-ArmorCore-r12" if run.name=="full" else "72TS-Smooth-r13")/k
    if run.name=="full":
        expected=json.loads((stat/"study.json").read_bytes())["max_angle_step_deg"]
    else:
        expected=json.loads((stat/"support.json").read_bytes())["peak_axis_deg"]
    assert abs(expected-joints["axisDeg"])<.001,(expected,joints["axisDeg"])
    (run/(k+"-angles.json")).write_text(json.dumps(joints,indent=2)+"\n",newline="\n")
    record = dict(joints={n:v for n,v in joints.items() if n!="perSocket"},normalSamples=205+len(edges), normalEdgeMM=edges[:,2].max(), normalEdgeDeg=edges[:,3].max(),
                  samples=len(rows), keys=item["keys"], hidden=item["hidden"], captures=len(images),
                  position_mm=rows[:,4].max(), rotation_deg=rows[:,5].max(),
                  parked_unity_mm=parked[0].tolist(), join_mm=rows[:,6].max(),
                  feed_mm=rows[:,7].max() if k=="4052" else None, center_mm=error.max(),
                  dock_reverse_mm=reverse, normal_reverse_mm=normal)
    print(k, record)
    return record


results = {item["id"]:audit(item) for item in info if item["grid"]==601}
assert len(results) == 2
(run / "results.json").write_text(json.dumps(results, indent=2)+"\n",encoding="utf8")

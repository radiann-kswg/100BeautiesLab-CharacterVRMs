"""Blender GPU readback of the adopted rough. Does not render or save a scene."""
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector
import numpy as np

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'72TS-Transfer-Check-r07'),str(HERE)]
import transfer_gpu as gpu
import check as c
from route import A,FULL,DN,N,SEAT,PIVOT,rx,route,degrees,write_once,cos,sin,pi,sqrt

ROUGH='8c33f3382a0b6c73351b495a8bc4bb095e65a3f46c3700cebe44ba597de7953e'
HULL='affdc0fc7ccc08d2170da55b0baa2fe4ed20eec36f8b528ead94d4b94df19e79'
SRC=Path('C:/Claude Coworks ProjectFile/100BeautiesLab/UnauthedLogica-GeneratorsAI/.cache/new28/ts07/k4060/rough.py')


def geometry(path):
    # Narrow, hash-pinned excerpts. No IO, scene import, lighting or rendering from the source.
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==ROUGH
    src=raw.decode('utf8')
    def excerpt(begin,end):
        i=src.index(begin)
        return src[i:src.index(end,i)]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ns=dict(bpy=bpy,np=np,sc=bpy.context.scene,Matrix=Matrix,Vector=Vector)
    ns['MAT']={n:bpy.data.materials.new(n) for n in 'ivory sakura steel dark gold red mist lamp'.split()}
    code='from math import *\n'+excerpt('def add(','# --- 球面')+excerpt('def box(','CC=np.array')+excerpt('D=col("dock")','def ball(')
    exec(compile(code,'<pinned rough geometry>','exec'),ns)
    assert abs(ns['RAMP']-A)<1.e-12
    def read(objects):
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        out={}
        for ob in objects:
            o=ob.evaluated_get(dg)
            me=o.to_mesh()
            me.calc_loop_triangles()
            v=np.array([tuple(p.co) for p in me.vertices])
            f=np.array([tuple(p.vertices) for p in me.loop_triangles])
            mat=np.array(o.matrix_world)
            out[o.name]=((v@mat[:3,:3].T+mat[:3,3])*1000)[f]
            o.to_mesh_clear()
        return out
    leaf=read(ns['door'])
    ns['hinge'](FULL)
    opened=read(ns['D'].objects)
    for n,v in leaf.items():
        assert np.max(abs(v@rx(-FULL).T+PIVOT-opened[n]))<.001
    # Actual central belt of the rough near both tread contacts? The two contacts
    # lie outside |x|=70, so include all side sections, not only the centre band.
    ns.update(H=70.,RO=174.9,RI=173.75)
    code=excerpt('def band(','PL=[]')
    exec(compile(code,'<pinned plate meshes>','exec'),ns)
    col=ns['col']('ball')
    for i in range(18):
        a=-60+20*i
        ns['plate']('band',ns['band'](a,a+20),'hull',col)
    for side in (-1,1):
        for lo in (-160,-80,0,80):
            for a,b in ((0,.5),(.5,1),(0,-1)):
                ns['plate']('side',ns['side'](side,lo,lo+80,a,b),'hull',col)
    plates=read(col.objects)
    assert len(plates)==42
    return leaf,opened,plates


def hull():
    g=c.Clip(c.OLD/'72TS4060-H-r05c.glb')
    assert g.sha==HULL
    offset=1000*np.array(g.root['translation'])[[0,2,1]]*[1,-1,1]
    assert np.max(abs(offset-SEAT))<.001
    out={}
    for n in g.hw:
        if n.startswith('Pocket') or (n.startswith('4060_') and 'Door' not in n):
            assert not {'translation','rotation'}.intersection(g.node[n])
            out[n]=g.tri[n]+offset
    return out


def distance(parts,points,errors=None):
    if errors is None:errors=np.zeros(len(points)-1)
    values,_=gpu.distance_interval(parts,{n:points for n in parts},{n:errors for n in parts})
    # Kernel only evaluates faces whose AABB lies within 300 mm.
    return {n:min(300.-max(errors),v['d']) for n,v in values.items()}


def groups(parts):
    return {n:np.vstack([v for k,v in parts.items() if k.split('.')[0]==n])
            for n in sorted(set(k.split('.')[0] for k in parts))}


def audit(path):
    assert '5060 Ti' in gpu.dev
    leaf,opened,plates=geometry(path)
    fixed=hull()
    floor={n:float(v[:,:,2].min()) for n,v in groups(opened).items()}
    side={n:float(abs(v[:,:,0]).min()) for n,v in fixed.items() if 'Track' in n or 'cover_band' in n}
    door_width=max(abs(t[:,:,0]).max() for t in opened.values())
    # Test the actual door sweep against H. Use all bevelled leaf triangles.
    # Bounding volumes only cull fixed faces impossible to reach at any angle.
    obs={}
    for n,t in fixed.items():
        mask=(t.max(1)>[-239,204, -30]).all(1)&(t.min(1)<[239,670,600]).all(1)
        if mask.any():obs[n]=t[mask]
    angles=np.linspace(0,FULL,127)
    hits=[]
    for a in angles:
        p={n:v@rx(-a).T for n,v in leaf.items()}
        result=gpu.crossing(p,obs,PIVOT,[0.,0.,0.])
        if result['pairs']:
            hits.append([degrees(a),result['pairs'],[[e['part'],e['obstacle']] for e in result['events']]])
    # Constant ball pose in the frame of the rotating door. Bound arc/chord error.
    centres=np.vstack([rx(a)@(SEAT-PIVOT) for a in angles])
    drift=np.linalg.norm(SEAT-PIVOT)*(1-cos(FULL/252))
    opening=distance(groups(leaf),centres,np.full(len(angles)-1,drift))
    rails=groups(opened)
    seat=distance(fixed,np.stack([SEAT,SEAT]))
    hz=62.5+sqrt(174.9**2-126**2)
    p=PIVOT+190*DN+hz*N
    near=distance(rails,np.stack([p,p]))
    rot=rx(-pi/2-(190+190)/123*.5)@np.diag([-1,-1,1])
    strips={k:t for k,t in opened.items() if k.startswith(('tread','rail'))}
    contact=gpu.crossing({n:v@rot.T for n,v in plates.items()},strips,p,np.zeros(3))
    print('rough',min(floor.values()),len(hits),near['tread'],contact['pairs'],flush=True)
    out=dict(rough=ROUGH,hull=HULL,gpu=gpu.dev,blender=bpy.app.version_string,
        ramp_deg=degrees(A),door_deg=degrees(FULL),triangles=dict(
        door=sum(map(len,leaf.values())),hull=sum(map(len,fixed.values())),plates=sum(map(len,plates.values()))),
        original=dict(min_z=floor,seat=seat,side_x=side,door_max_abs_x=door_width,
            opening_poses=len(angles),door_hull_hits=hits,opening_min_to_centre=opening,
            opening_sag=drift,photo08_centre=p.tolist(),normal_height=hz,
            photo08_distance=near,photo08_clashes=contact['pairs'],
            photo08_colliders=sorted(set(e['obstacle'] for e in contact['events']))))
    for name,r,end in [('nominal',174.9,344),('limit',175.,343)]:
        xyz,ph,gap,info=route(r,end=end)
        err=np.zeros(len(xyz)-1)
        err[120:192]=info['arc_sag']
        whole={**fixed,**rails}
        a=distance(whole,xyz,err)
        b=distance(whole,xyz[::-1].copy(),err[::-1].copy())
        diff=max(abs(a[n]-b[n]) for n in whole)
        print(name,sorted(a.items(),key=lambda kv:kv[1])[:7],diff,flush=True)
        assert diff<.002
        out[name]=dict(path=info,forward=a,reverse=b,delta=diff,
                       min_bound_excluding_tread=min(v for n,v in a.items() if n!='tread')-r)
    assert contact['pairs'] and out['original']['photo08_distance']['tread']<174.9
    return out


if __name__=='__main__':
    path=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv and sys.argv[-1]!='--' else SRC
    result=audit(path)
    write_once('4060-rough.json',(json.dumps(result,indent=2,allow_nan=False)+'\n').encode())

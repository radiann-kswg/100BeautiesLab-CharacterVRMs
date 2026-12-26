"""Resolve each assembly in Blender world metres using the actual skinned VRMs."""
from source import *
from read import Model
from collections import Counter

def index(x,name):return next(i for i in x.keys if x.nodes[i]['name']==name)
def world(x,skin,name):
    i=index(x,name)
    c=np.array([[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1]])
    return skin[i]@c@np.linalg.inv(np.array(x.inv[i]))@c.T

def docking(x):
    gun=Model(lambda k:ld/('755IU-LD1-Armored-'+k))
    twin=unit=='LR3'
    clip='ToTwin' if twin else 'ToGatling'
    rest=x.matrices('GuestDock',145)
    end=gun.matrices(clip,145)
    data=json.loads((ld/'check.json').read_text(encoding='utf8'))
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    for p in (ld/'755IU-LD1-Armored-WIP.vrm',ld.parents[1]/'LD1/755IU-LD1-WIP.vrm',study):
        assert sha(p)==data['sha256'][p.name],p
    ref=data['motion'][clip]['d2'][unit]
    transforms={};align={};names={}
    for h in ('RL' if twin else 'R')+'C':
        target='GuestCore' if h=='C' else 'GunSocket'+h
        origin='Core' if h=='C' else 'GunGrip'+h
        a,b=world(x,rest,target),world(gun,end,origin)
        mat=a@np.linalg.inv(b)
        align[h]=mat
        transforms[h]=dict(target=target,source=origin,target_world=a.tolist(),source_world=b.tolist(),matrix=mat.tolist())
        if h!='C':assert np.max(abs(mat-np.array(ref['transforms_m'][h])))<.000001
        else:assert np.max(abs(a[:3,3]-guest*.001))<.000001
    result={}
    for j,m in end.items():
        side=j
        while side in gun.parents and not gun.nodes[side]['name'].startswith('GunGrip'):
            side=gun.parents[side]
        key=gun.nodes[side]['name']
        if gun.nodes[j]['name']=='Core':h='C'
        elif key.startswith('GunGrip'):h=key[-1] if twin else 'R'
        else:continue
        result[j]=align[h]@m
        names[j]=h
    groups={'host':[],**{k:[] for k in align}}
    for src,pose in [(x,rest),(gun,result)]:
        for node in src.nodes:
            if 'mesh' not in node:continue
            j,v,f,*_=src.parts[node['name']]
            if j not in pose:continue
            m=pose[j]
            pts=(v@m[:3,:3].T+m[:3,3])*1000
            group='host' if src==x else names[j]
            for label,t,n in node['extras']['parts']:
                groups[group].append((label,pts[f[t:t+n]]))
    def tree(parts):
        a=np.vstack([tri for label,tri in parts]).reshape(-1,3)
        tags=[label for label,tri in parts for _ in tri]
        return BVHTree.FromPolygons(a.tolist(),np.arange(len(a)).reshape(-1,3).tolist(),all_triangles=True),tags
    trees={k:tree(v) for k,v in groups.items()}
    intersections={}
    from itertools import combinations
    for a,b in combinations(trees,2):
        ta,la=trees[a];tb,lb=trees[b]
        intersections[a+' | '+b]=Counter(la[i]+' | '+lb[j] for i,j in ta.overlap(tb))
    uids={label for h in align if h!='C' for label,_ in groups[h] if label in data['armor_ids']}
    assert len(uids)==418
    print('docking',intersections,flush=True)
    report=dict(model=model,host='GuestDock F145',guest=clip+' F145',units='Blender m, row-major, column vectors, left multiply posed world geometry',
        transforms=transforms,ld1_armor_parts=len(uids),ld1_core_parts=len(groups['C']),
        ld1_sha256=sha(ld/'755IU-LD1-Armored-WIP.vrm'),source_core_sha256=data['sha256']['755IU-LD1-WIP.vrm'],
        rough_placement_max_mm_from_d1=ref['placement_max_mm'],triangle_pairs=intersections)
    (dest/(unit+'-with-LD1.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    return gun,result
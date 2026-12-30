"""Recheck only closed triangles on the later elbow revision, without a GPU run."""
from shell import h,closed,sys,np,HERE,W,Path,json

ref=h.read(HERE/'4060-b6fb8d84.json')
old=W/'72TS4060-Armor-r11/72TS4060-Armor-r11.glb'
if not old.exists():old=W.parents[2]/'.cache/72TS-VRM-r11/peer-0f587fd4'/old.parent.name/old.name
folder=Path(sys.argv[1]) if len(sys.argv)>1 else W/'72TS4060-Armor-r12'
new=folder/'72TS4060-Armor-r12.glb'
vrm=folder/'72TS4060-Normal-r12-WIP.vrm'
assert h.sha(old)==ref['old'] and h.sha(W/'72TS4060-BodyDock-r12/4060/dock.glb')==ref['dock']
assert h.sha(new).startswith('c60dde246415') and h.sha(vrm).startswith('3e6942e1d19a')
a,b=closed(old),closed(new)
assert len(a)==ref['same_parts'] and all(np.array_equal(v,b[n]) for n,v in a.items())
extra={n:float(np.linalg.norm(b[n],axis=2).max()) for n in b.keys()-a.keys()}
owner=max(extra,key=extra.get)
radius=extra[owner]
counts=sum(len(b[n]) for n in extra)
assert len(extra)==ref['added_parts'] and counts==ref['added_faces']
bounds={n:x['minimum_radius']-radius for n,x in ref['contact_bounds'].items()}
report=dict(glb=h.sha(new),vrm=h.sha(vrm),reference=ref['new'],unchanged_against=ref['old'],
            identical_faces=sum(map(len,a.values())),new_faces=counts,max_radius=radius,
            delta_radius=radius-ref['added_max_radius'],outermost=owner,reserve=bounds)
print(report)
assert min(bounds.values())>.001 and report['delta_radius']<1e-6
path=HERE/'4060-c60dde24.json'
data=(json.dumps(report,indent=2)+'\n').encode()
if not path.exists():
    with path.open('xb') as f:f.write(data)
assert path.read_bytes()==data

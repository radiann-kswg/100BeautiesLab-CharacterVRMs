import bpy,json
from pathlib import Path
D=Path(__file__).resolve().parent
r=json.loads((D/'inspection.json').read_text(encoding='utf8'))
s=json.loads((D/'supports.json').read_text(encoding='utf8'))
assert r['blend_sha256']==s['blend_sha256'] and not s['above_3']
assert not r['moving_hits'] and not r['possible_containment'] and not r['edge_or_volume_issues']
assert r['rolling']['clearance_lower_mm']>0 and r['core']['1']['max_mm']<=175 and r['triangles']<=300000
assert abs(r['opening'][-1]['height']-560)<.001 and r['identical_reverse_and_hold']
assert max(r['moving_pair_counts'])==0 and len(r['moving_pair_counts'])==205
print('PASS',flush=True)

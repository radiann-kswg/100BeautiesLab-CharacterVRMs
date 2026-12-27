from pathlib import Path
import json
ctrl=Path(__file__).resolve().parent
base=ctrl.parent/'Mechanics'
out=Path('.cache/control5')
data=[h for f in ('drive','extra') for h in json.loads((base/'Physics'/(f+'.json')).read_bytes())['hulls'] if h['id'] in ('11_refit','11_alt','273','273_alt','30@90','30_alt@90','27@84','27_alt@84','280','280_alt')]
assert len(data)==10
for h in data:
    n=h['id'].split('@')[0].split('_')[0]
    h['id']=n+('_B' if 'alt' in h['id'] else '_A')
for round in ['Pilot','Main','Retest','Release','Early']:
    folder=out/round
    folder.mkdir(exist_ok=True,parents=True)
    (folder/'hulls.json').write_text(json.dumps(dict(hulls=data),separators=(',',':')),encoding='utf8')

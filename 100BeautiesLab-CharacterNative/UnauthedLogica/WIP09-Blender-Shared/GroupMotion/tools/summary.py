import json,glob,re,sys
order=['00','05','06','07','11','14','20','27','30','112','181','182','273']
print('|機番|部品|親|固定|同時|窓|現状|独立して動く数 前→後|相対の道のり mm 前→後|めり込み 組×コマ 前→後|小部品の単独移動 前→後|最下点 mm|')
print('|---|---:|---:|---:|---:|---:|---:|---|---|---|---|---:|')
for u in order:
    try: j=[json.loads(l) for l in open(f'bl/grp/group{u}.log') if l.startswith('{')][-1]
    except Exception: print(f'|{u}|計算中|'); continue
    print(f"|{u}|{j['bodies']}|{j['units']}|{j['fuse']}|{j['sync']}|{j['ride']}|{j['keep']}|{j['classes_before']} → {j['classes_after']}|{j['relpath_before']} → {j['relpath_after']}|{j['clash_before'][1]} → {j['clash_after'][1]}|{j['small_alone_before']} → {j['small_keep']}|{j['zmin']}|")

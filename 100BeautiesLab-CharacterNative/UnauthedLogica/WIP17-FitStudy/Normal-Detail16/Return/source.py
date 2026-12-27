"""Select models and surveys by SHA from the combined baseline."""
import os,sys
from pathlib import Path
folder=Path(__file__).resolve().parent
base=Path(os.environ.get('NORMAL16',folder.parent))
prev=base/'Stability'
sys.path[:0]=[str(base/'Mechanics'),str(prev)]
from contact import *
from links import rigid
before=base/'Brake'
units={v['id']:v for v in read(before/'verified.json')['models']}
def source(n):return (before/units[n]['folder']).parent
def scan(n):
    parent=base/'Settle' if n[0].isalpha() else before
    row=read(parent/'Survey'/(n+'.json'))
    assert row['sha']==units[n]['sha']
    return row
def original(n):
    m=Model(n,source(n));assert digest(m.path)==units[n]['sha']
    return m
def protect(m):
    pairs=set(tuple(row[:2]) for row in read(prev/'PairCheck'/(m.n+'.json'))['pairs'])
    pairs.update((m.nodes[m.j[i]]['name'],m.nodes[m.j[j]]['name'])for i,j in rigid(m))
    pairs.update(tuple(row)for row in read(prev/'rigidPairs.json').get(m.n,{}).get('parentChanges',[]))
    return set(x for pair in pairs for x in pair)

"""Move verified content by byte-for-byte copy. Never overwrite locally edited files."""
from qualify import *
def copy_file(src,dst):
    dst.parent.mkdir(exist_ok=True,parents=True)
    if dst.exists():assert sha(src)==sha(dst),dst
    else:shutil.copyfile(src,dst)
    assert sha(src)==sha(dst)
def promote(n):
    folder=root(n)
    config=read(folder/f'{n}-fit.json')
    digest=sha(target(n,folder))
    assert config['source']==sha(drive(n)) and config['sha']==digest
    for k in ('contacts','verify','views'):
        rec=read(folder/f'{n}-{k}.json')
        assert rec['sha']==digest
        if k=='contacts':assert rec['pass']
    ss=read(folder/f'{n}-stress.json')
    members=[v for v in ss['part_stress'] if v.get('zone')!='notch']
    assert set(config['changes'])<=set(r['part'] for r in members)
    assert max(v['ratio'] for v in members)<=1.05
    assert set(config['changes'])==set(read(folder/f'{n}-walls.json'))
    for p in folder.rglob('*'):
        if p.is_file():copy_file(p,OUT/p.relative_to(folder))
    print(n,digest,config['changes'])
if __name__=='__main__':
    for n in sys.argv[1:] or ['11','30','280']:promote(n)

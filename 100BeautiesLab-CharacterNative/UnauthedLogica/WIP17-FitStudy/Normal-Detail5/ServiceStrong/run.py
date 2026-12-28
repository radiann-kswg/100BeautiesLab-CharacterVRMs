"""Run one solver process at a time, with a timeout for degenerate input surfaces."""
from model import *
import subprocess
def cases(n):
    return ['column','shell']+(['shoe'] if n in ['27','280'] else [])+(['400','490'] if n=='30' else ['383','473'])
def solve_all():
    CACHE.mkdir(exist_ok=True,parents=True)
    failed=[]
    filters=[x for x in sys.argv[1:] if x!='--resume']
    for g in ['column','shoe','shell','400','490','383','473']:
        if filters and g not in filters:continue
        for n in UNITS:
            if g not in cases(n):continue
            for ed in ['ServiceFit','ServiceDrive']:
                for s in 'LR':
                    tag=f'{n}-{ed}-{s}-{g}'
                    if '--resume' in sys.argv and (CACHE/(tag+'.json')).exists():continue
                    print('start',tag,flush=True)
                    try:
                        subprocess.run([sys.executable,'-B','-u',str(HERE/'analysis.py'),n,ed,s,g],check=True,timeout=60)
                    except (subprocess.TimeoutExpired,subprocess.CalledProcessError):
                        print('failed',tag,flush=True)
                        failed.append(tag)
    if failed:raise RuntimeError(failed)
if __name__=='__main__':solve_all()

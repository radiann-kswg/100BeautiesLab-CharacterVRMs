"""Retain both 30 rods at full length. A depth change must clear all three paired grids."""
from qualify import *
import hinge
def pair(rows):
    result=[]
    for mesh in ['coarse','fine','check']:
        r=[v for v in rows if v['mesh']==mesh]
        if not r:break
        assert len(r)==12
        for u,v in zip(r[:6],r[6:]):
            assert u['part']==v['part'] and u['zone']==v['zone']
            result.append(dict(part=u['part'],mesh=mesh,zone=u['zone'],case=v['case'],before=u['MPa'],
                          after=v['MPa'],ratio=v['MPa']/u['MPa'],force_N=u['F_N'],residual=max(u['residual'],v['residual'])))
    return result
def gate(rows):
    return len(rows)==18 and max(z['ratio'] for z in rows if z['zone']=='member')<=1.05

def main():
    left=read(WORK/'door-L.json');right=read(WORK/'door-R.json')
    assert gate(pair(left))
    trials=[]
    for z in (-140.15,-139.65):
        r=read(WORK/f'right-{z}.json')
        trials.append(r)
    log(OUT/'Trials/30-cut-depth.json',dict(FitBrake=right,tests=trials))
    selected=next(r for r in trials if gate(pair(r['results'])))
    z=selected['depth']
    folder=root('30')
    names=list(origins('30'))
    assert names==[doorname(s) for s in 'LR']
    dst=build('30',names,z)
    assert sha(dst)==sha(target('30',WORK/('adjust-'+str(z))))
    a=Source('30',DRIVE);b=Source('30',folder)
    extra={s:hinge.evaluate(a,b,s) for s in 'LR'}
    log(folder/'30-hinge.json',extra)
    rr=left+selected['results']
    table(folder/'30-door.csv',rr)
    assert collision.compare('30',folder,True)['pass']
    outline('30',folder)
    r,e,f=final_stress('30',folder)
    for s,st in zip('LR',[left,selected['results']]):
        loads=next(d for d in f if d['side']==s)
        for row in pair(st)+extra[s]['stress']:
            if row.get('mesh','check')=='check':
                row['actual_B_MPa']=row['after']*loads['lite_N']/row['force_N']
                r.append(row)
    assert max(v['ratio'] for v in r if v.get('zone')!='notch')<=1.05
    log(folder/'30-stress.json',dict(changes=names,part_stress=r,engagement=e,loads=f))
    print('verified 30',z,flush=True)
if __name__=='__main__':main()

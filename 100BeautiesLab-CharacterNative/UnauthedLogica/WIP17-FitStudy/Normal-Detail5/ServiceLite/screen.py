"""Select only the existing donor features. Re-evaluate every non-frame combination with ServiceDrive loads."""
from lite import *
import bending
from door import doorname,keys
from travel import inertia
def baseline(n):
    return {r['part']:float(r['fine_MPa']) for r in csvrows(STRONG/'parts.csv') if
            r['unit']==n and r['edition']=='ServiceDrive' and r['role']=='solid'}

def overlap(a,s,lv):
    tag=s+' '+lv
    r='Rail door rod '+tag
    k='Shoe rod sleeve '+tag
    q=a.relative(r,k)
    assert np.max(abs(q[:,:3,:3]-np.eye(3)))<1e-6
    assert np.max(abs(q[:,:2,3]))<.0001
    z=a.mesh('Shoe door sleeve '+tag).bounds[:,2].mean()
    lo,hi=a.mesh(r).bounds[:,2,None]+q[:,2,3]
    def span(l,h):return np.maximum(0,np.minimum(h,hi)-np.maximum(l,lo))
    return span(z-7,z+7),span(*a.mesh(k).bounds[:,2])
def overlay(a,b,selected):
    import copy
    u=copy.copy(a);u.p=dict(a.p);u.meshes=dict(a.meshes)
    for k in selected:swap(u,k,b)
    u.changed=selected
    u.ed='ServiceLite';u.label=dict(unit=u.n,edition=u.ed)
    return u
def evalgroup(a,b,s,lv,used):
    u=overlay(a,b,used)
    # Leave the label for the source load lookup on ServiceDrive in bending.py.
    u.ed='ServiceDrive'
    before=baseline(a.n)
    r=bending.bending(u,s,lv,True)
    out=[]
    for k in sorted({z['part'] for z in r}):
        p=max((z for z in r if z['part']==k),key=lambda z:z['peak_MPa'])
        out.append(dict(part=k,before=before[k],after=p['peak_MPa'],case=p['case'],
                        ratio=p['peak_MPa']/before[k],force_N=p['B_N'],tetra=p['tetra'],
                        residual=p['relative_residual'],peak_mm=p['peak_xyz_mm']))
    return out

def screen(n):
    a=Source(n,DRIVE)
    b=Source(n,FIT)
    ch=origins(n)
    section=read(FIT/f'{n}-sections.json')['parts']
    trial={};chosen=[]
    for k in ch:
        if 'core frame' in k or 'door post' in k:trial[k]=dict(reason='forbidden_bridge')
        if 'rail shoe' in k:trial[k]=dict(reason='thinner_section',before=section[k]['before']['minWall'],after=section[k]['after']['minWall'])
    for s in 'LR':
        for lv in a.levels:
            tag=s+' '+lv
            rod='Rail door rod '+tag
            sock='Shoe rod sleeve '+tag
            run=[]
            for k in [rod,sock]:
                if k not in ch:continue
                u=overlay(a,b,[k])
                wall=[section[k][t]['minWall'] for t in ['before','after']]
                old,z=overlap(a,s,lv);new,w=overlap(u,s,lv)
                loss=max((old-new).max(),(z-w).max())
                note=trial[k]=dict(wall=wall,f1=[old[0],new[0]],max_loss_mm=loss)
                if loss>.0001:note['reason']='shorter_bearing'
                elif min(wall[1]-wall[0],0)<-.0001:note['reason']='thinner_section'
                else:run.append(k)
            # The FE domains are separate. Bearing reactions and rod end loads
            # depend only on unchanged bore span, centre and side force.
            data=evalgroup(a,b,s,lv,run)
            for k in run:
                links=[r for r in data if ('sleeve' in r['part'])==('sleeve' in k)]
                high=max(links,key=lambda v:v['ratio'])
                ok=high['ratio']<=1.05
                trial[k].update(stress=links,reason='eligible' if ok else 'stress',worst=high['part'],ratio=high['ratio'])
                if ok:chosen.append(k)
                print(n,k,high['part'],round(high['ratio'],4),ok,flush=True)
    assert set(ch)==set(trial)
    log(WORK/f'screen-{n}.json',dict(candidates=chosen,details=trial))

def final_stress(n,root):
    a=Source(n,DRIVE);b=Source(n,root)
    selected=read(root/f'{n}-fit.json')['changes']
    out=[];eng=[];forces=[]
    for s in 'LR':
        mass=inertia(b,s)
        F=3*sum(r['kg'] for r in mass)*(G+max(r['amax24_m_s2'] for r in mass))
        fixed=force(n,s)
        assert F<=fixed+.00001
        forces.append(dict(side=s,kg=sum(r['kg'] for r in mass),drive_N=fixed,lite_N=F))
        for lv in a.levels:
            old,z=overlap(a,s,lv);new,w=overlap(b,s,lv)
            loss=max((old-new).max(),(z-w).max())
            assert loss<=.0001
            eng.append(dict(side=s,level=lv,f1=[old[0],new[0]],minimum=[z.min(),w.min()],max_loss_mm=loss))
            if n!='30' and not any(k.endswith(s+' '+lv) for k in selected):continue
            if n=='30':
                # The actual rod and bearing solids at minimum engagement are identical.
                before=baseline(n)
                for prefix in ['Rail door rod ','Shoe door sleeve ','Shoe rod sleeve ']:
                    k=prefix+s+' '+lv
                    for f in ['v','f']:assert np.array_equal(a.p[k][f],b.p[k][f])
                    out.append(dict(part=k,before=before[k],after=before[k],ratio=1.,force_N=fixed,
                                    case='unchanged',actual_B_MPa=before[k]*F/fixed))
            else:
                solved=evalgroup(a,b,s,lv,selected)
                for r in solved:r['actual_B_MPa']=r['after']*F/fixed
                out+=solved
    return out,eng,forces
if __name__=='__main__':
    for n in sys.argv[1:] or ['11','27','280']:screen(n)

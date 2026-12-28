"""Preserve one copy of every internal cutter face, without overlapping diagonals."""
from loads import *
from solid import tetgen
def conform(ms,s,vol,unused):
    m=ms[0]
    body=door.asbody(m).simplify(.035).as_original()
    tool=door.asbody(active).as_original()
    chip,kept=body.split(tool)
    pts=[];faces=[]
    for part in [kept,chip]:
        z=part.to_mesh()
        for i,origin in enumerate(z.run_original_id):
            if part is chip and origin!=body.original_id():continue
            f=z.tri_verts[z.run_index[i]//3:z.run_index[i+1]//3]
            pts.append(z.vert_properties[f,:3].reshape(-1,3))
    v,ix=np.unique(np.vstack(pts),axis=0,return_inverse=True)
    f=ix.reshape(-1,3).astype('i4')
    t=tetgen.TetGen(v.astype(float),f)
    x,el,*_=t.tetrahedralize(fixedvolume=True,maxvolume=vol,minratio=2.1,steinerleft=55000,opt_iterations=5)
    p=x[el];cell=abs(np.linalg.det(p[:,1:]-p[:,:1]))/6
    lost=inside(active,p.mean(1))
    assert abs(cell[lost].sum()/chip.volume()-1)<.01
    assert abs(cell.sum()/m.volume-1)<.005
    print('paired',len(v),len(el),chip.volume(),flush=True)
    return x,el,lost
def pair(a,b,k,s,F,vol):
    global active
    tool=tm.boolean.union([passage(a,k,rod(s,490),True)])
    simpl=door.asbody(tool).simplify(.025).to_mesh()
    active=tm.Trimesh(simpl.vert_properties[:,:3],simpl.tri_verts,process=False)
    import inspect
    code=inspect.getsource(panels)
    code=code[:code.index('    cutter=')]+'    x,el,lost=conform([m],s,vol,None)\n'+code[code.index('    if x is None:'):]
    scope=dict(globals())
    exec(code,scope)
    return scope['panels'](a,b,k,s,F,vol)
def refine():
    folder=CACHE/'30/caps'
    a=source('30');b=Source('30',folder)
    dst,d=start('30',folder)
    # Only the right cheek supported a clean common interface. Do not repeat
    # the self-intersection error or the stalled PLC meshing on the other parts.
    for s in 'R':
        F=d['loads'][s]
        for k in ['Armour octagon helmet A Cheek '+s]:
            for vol in [1.55,1.1,.8,.56,.4]:
                try:record(dst,d,k,vol,lambda:pair(a,b,k,s,F,vol),lambda r:[y['data']['member']['peak_MPa'] for y in r])
                except (RuntimeError,AssertionError,ValueError) as e:
                    print('mesh failed',k,vol,str(e)[:180],flush=True)
                    break
                test=d['probes'][k]['test']
                if test['convergence'] and vol!=1.55:break
    # Use independent meshes with the same settings for the other surfaces.
    import inspect
    code=inspect.getsource(panels)
    code=code[:code.index('    cutter=')]+'    x=None\n'+code[code.index('    if x is None:'):]
    scope=dict(globals(),mesh=lambda ms,v:mesh(ms,v,ratio=2.1,limit=50000))
    exec(code,scope)
    for s in 'LR':
        F=d['loads'][s]
        for k in (['Armour octagon helmet A Cheek L','Armour L facet cap G035'] if s=='L' else ['Armour R facet cap G020']):
            steps=[1.35,.85] if 'Cheek' in k else [8.,5.5]
            for vol in steps:
                record(dst,d,k,vol,lambda:scope['panels'](a,b,k,s,F,vol),lambda r:[y['data']['member']['peak_MPa'] for y in r])
if __name__=='__main__':refine()

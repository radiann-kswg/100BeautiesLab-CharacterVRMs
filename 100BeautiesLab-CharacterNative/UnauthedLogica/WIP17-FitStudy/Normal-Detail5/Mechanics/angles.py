from body5 import *
def extra(root,out):
    h=read(out/'hulls.json')['hulls']
    for n,phi in zip(IDS,[170,53,80.5,84,82]):
        m=RigidCore(n,root)
        m.n=n+'_B'
        a=read(WORK.parent/f'support-{n}.json')
        row=dict(phi=phi,CG=a['center'],mass=masses[n],maxRadius=np.linalg.norm(m.P-C,axis=1).max())
        hh=hulls.reduce(m,row)
        if n=='30':
            # +0.8 degrees about the course direction. Rotate the same contact hull and COMs.
            for item in hh:
                for key in ['xyz','cg']:
                    item[key]=R.from_euler('x',.8,degrees=True).apply(np.reshape(item[key],(-1,3))).ravel().tolist()
                item['initialBankDeg']=.8
        h.extend(hh)
    dump(out/'cases.json',dict(hulls=h))
if __name__=='__main__':
    if '--base' in sys.argv:extra(MODELS,TMP/'Pilot')
    else:extra(WORK/'Models',WORK/'Physics')
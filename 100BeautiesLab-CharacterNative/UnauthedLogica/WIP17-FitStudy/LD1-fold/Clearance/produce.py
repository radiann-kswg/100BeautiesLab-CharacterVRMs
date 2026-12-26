"""LD1 belt linkage. Cold start with route.py before generating a release."""
from route import *
import assembly as asm
from bridge import result as belt
def bearing(k,length,j):
    if not k.startswith('Bridge'):
        return standard(k,length,j)
    # Alternating fork plates; brass bearing with central through hole.
    offset=(j-.5)*.0046*(1 if k[6]=='L' else -1)
    v=[[offset+x,y,z] for x in [-.00145,.00145] for y in [-.0038,.0038] for z in [.0055,length-.0055]]
    q=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    shape(k,'IS Graphite',v,[t for a,b,c,d in q for t in [(a,b,c),(a,c,d)]])
    for end in (0,length):rod(k,end,.0064,.0026,.0032,offset,'IS Brass')
    if k!='BridgeR5':rod(k,length,.0024,.0008,.0084,0,'IS Black ceramic')
standard=asm.beam
asm.beam=bearing

def bushing():
    # Flanged upper socket. The opening and support rotate with the waist.
    for side,s in zip('LR',[1,-1]):
        key='Belt'+side
        for r,lo,hi,col in [(.007,.572,.57635,'IS Brass'),(.0044,.561,.57225,'IS Graphite'),(.0022,.552,.5611,'IS Black ceramic')]:
            vs=[];fs=[]
            for rad,y in ((r,lo),(r,hi),(.0009,hi),(.0009,lo)):
                for j in range(12):
                    t=j*np.pi/6
                    vs.append([s*.010+rad*np.cos(t),y,s*.049+rad*np.sin(t)])
            for i in range(4):
                for j in range(12):
                    a=i*12+j;b=i*12+(j+1)%12;c=(a+12)%48;d=(b+12)%48
                    fs.extend([[a,c,d],[a,d,b]])
            shape(key,col,vs,fs)

def linkage(paths):
    if (here3/'links.py').exists() and '--links' in sys.argv:
        from links import folds
        bars=folds(paths)
        for mode,p in paths.items():bars[mode].update(belt(mode,p))
        return bars
    return rails(paths,belt)

if __name__=='__main__':
    if '--pocket' in sys.argv:
        from pocket import recess
        recess(model)
        bushing()
    asm.build(reroute,linkage)
    # Set the same rest for non-deploying clips and for the player before the first tick.
    clip=model.doc['animations'][-1]
    for c in clip['channels']:
        target=c['target']
        node=model.nodes[target['node']]
        if node['name'] in names:
            node[target['path']]=model.get(clip['samplers'][c['sampler']]['output'])[0].tolist()
    model.write(out/src.name)

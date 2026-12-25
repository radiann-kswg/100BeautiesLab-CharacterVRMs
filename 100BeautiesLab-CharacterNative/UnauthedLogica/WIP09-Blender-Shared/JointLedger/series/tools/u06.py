from biped import *
# 06: long bogie with a mudguard.  The two ends of the mudguard fold up against the shin; the lower lip of the helmet (front and rear) opens like a flap while the wheels pass.
YG,ZG=78.,46.;LC={-1:0.,1:10.}
class U(Bip):
    def __init__(s): super().__init__('06',dict(px=122.,dz=22.,legx=90.,fx=36.,wf=0.,shin=84.,collar=25.,pz=21.,ly=1.,hsx=55.6,panel=(-62.,80.,118.,17.),neckz=12.5,chin=(62.8,594.),t=dict(lip_open=(1,8),lip_close=(19,27),guard=(38,50),visor=(8,26))))
    def legb(s,k): return super().legb(k)+[b for b in s.obj if b.startswith('Guard') and b[6]==k]
    def legs(s):
        super().legs();g=s.g;s.gd=[]
        for k in 'LR':
            m=[b for b in g['foot'+k] if 'mudguard' in s.lab[b]][0]
            for q,sy in(('F',-1),('B',1)): n='Guard %s%s'%(k,q);s.carve([m],[((0,-sy,0),-YG)],new=n);s.gd.append((n,k,sy))
    def lips(s):
        s.lip=[];hm=s.g['helmet'][0]
        for q,sy in(('F',-1),('B',1)):
            z=(606 if sy<0 else 612)+s.p['zh']
            n='Lip '+q;s.carve([hm],box((-62.8,-200 if sy<0 else 60,500),(62.8,-60 if sy<0 else 200,z)),new=n)
            if n in s.obj:
                P=s.verts(n);y=sy*(np.abs(P[P[:,2]>z-6][:,1]).max()-3) if len(P) else sy*88;s.lip.append((n,sy,y,z))
    def extraD(s,D,f,u):
        t=s.c['t'];hm=s.g['helmet'][0]
        for n,k,sy in getattr(s,'gd',[]): D[n]=D[s.g['foot'+k][0]]@rot([0,sy*YG,ZG],(1,0,0),sy*88*u('guard'))
        for n,sy,y,z in getattr(s,'lip',[]): D[n]=D[hm]@rot([0,y,z],(1,0,0),sy*(LC[sy]+(95-LC[sy])*pr(*t['lip_open'],f))*(1-pr(*t['lip_close'],f)))
    def extraM(s):
        hm=s.g['helmet'][0]
        for n,k,sy in s.gd:
            m=[b for b in s.g['foot'+k] if 'mudguard' in s.lab[b]][0];sg=s.lft(k);lo,hi=s.bnd([n]);s.bpar[n]='leftFoot' if k=='L' else 'rightFoot';s.bhead[n]=(sg*98,sy*YG,ZG)
            for x in(80,115): s.mem(m,'guard hinge %s%d'%(n[6:],x),cy((sg*(x-6),sy*YG,ZG),(sg*(x+6),sy*YG,ZG),2.2),'Pin')
            s.mem(n,'guard knuckle %s'%n[6:],cy((sg*88,sy*YG,ZG),(sg*107,sy*YG,ZG),2.2),'Shoe');s.slide.add(frozenset((n,m)))
        for n,sy,y,z in s.lip:
            s.bpar[n]='head';s.bhead[n]=(0,y,z)
            for x in(-40,40): s.mem(hm,'lip hinge %s%d'%(n[4:],x),cy((x-5,y,z+.5),(x+5,y,z+.5),1.9),'Pin')
            s.mem(n,'lip knuckle '+n[4:],cy((-30,y,z),(30,y,z),1.6),'Shoe');s.slide.add(frozenset((n,hm)))

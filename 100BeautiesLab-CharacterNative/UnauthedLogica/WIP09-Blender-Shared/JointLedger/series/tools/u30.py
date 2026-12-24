from biped import *
# 30: a driven wheel trails behind the legs.  Its strut hangs from the left half of the lower rail's rear gate: root link, telescope in three stages, hinged and swivelling fork.
# It folds up flat behind the legs; while the legs swing through, the gate carries it out to the side.
A=np.array([0,53.2,274.]);U_=np.array([0,.395,-.919]);U_/=np.linalg.norm(U_);A1=np.array([0,53.2,294.]);B1=np.array([0,109.,325.]);K1=np.array([0,125.,368.])
LB=np.linalg.norm(B1-A1);B=A+U_*LB;KZ=100.;K=np.array([0,B[1]+(B[2]-KZ)*U_[1]/-U_[2],KZ]);LK=np.linalg.norm(K-B);LC=np.linalg.norm(K1-B1);FY=134.
ang=lambda v:np.degrees(np.arctan2(v[2],v[1]));a0=ang(U_);TH=dict(link=(ang(B1-A1)-a0,-20-a0,0.),strut=(ang(K1-B1)-a0,-8-a0,0.),fork=(180.,95.,0.))
ST=['Strut link','Strut 1','Strut 2','Strut 3','Wheel stem']
class U(Bip):
    def __init__(s): super().__init__('30',dict(dz=36.,legx=90.,fx=17.,wf=0.,shin=107.,collar=25.,pz=30.,ly=6.,hkey='V2_octagon',panel=(-62.,80.,118.,19.),neckz=12.5,chin=(38.,594.),
        t=dict(w_out=(16,28),gate_open=(25,35),swing=(33,58),shin=(38,49),foot=(40,52),dx=(54,63),gate_close=(59,69),w_down=(65,82),w_tele=(66,84),w_turn=(67,80),door_close=(54,66),drop=(56,68),lid=(58,68))))
    def extra(s):
        r={s.lab[b]:b for b in s.rest};s.wb=[r[k] for k in('output bubble','output drive cap','output drive rim','output drive tyre','output fork')];b=r['output strut'];nm=s.obj[b][0][0];P=np.vstack([t.reshape(-1,3) for _,t in s.obj[b]])
        v=np.cross([1,0,0],U_);M=np.array([[1,0,0],v,U_]).T;Q=(P-A)@M;q=Q[(Q[:,2]>20)&(Q[:,2]<150)][:,:2];M4=np.column_stack([M,A]);tube=lambda o,w0,w1,wall:(poly(prism(q,o,w0,w1))-(poly(prism(q,o-wall,w0-1,w1+1)) if wall else m3.Manifold())).transform(M4)
        n=LK/3;del s.obj[b];s.rest=[x for x in s.rest if x!=b]
        for name,m in(('Strut link',tube(0.,-9,LB-10,0)),('Strut 1',tube(0.,LB+10,LB+n+4,2.6)),('Strut 2',tube(-3.,LB+n-4,LB+2*n+4,2.4)),('Strut 3',tube(-5.8,LB+2*n-6,LB+LK-7,0))): s.obj[name]=[];s.body[name]=b;s.sol[name]=[(nm,m)]
        s.obj['Wheel stem']=[];s.body['Wheel stem']=b
        for x in s.g['pelvis']: s.carve([x],box((-25,38,250),(25,70,313)))
    def extraD(s,D,f,u):
        for b in s.rest:
            if s.lab[b] in('gate node','summing lines'): D[b]=D[s.g['pelvis'][0]]
        if not hasattr(s,'wb'): return
        u1,u2=u('w_out'),u('w_down');th={k:c+(b-c)*u2+(a-b)*u1 for k,(a,b,c) in TH.items()};G=D['Gate L'];X=(1,0,0);L=G@rot(A,X,th['link']);D['Strut link']=L;Bp=ap(rot(A,X,th['link']),B);S=G@T(Bp-B)@rot(B,X,th['strut']);t_=(LK-LC)*u('w_tele')
        for i in(1,2,3): D['Strut %d'%i]=S@T(-U_*t_*(i-1)/2)
        Kp=ap(T(Bp-B)@rot(B,X,th['strut']),K-U_*t_);W=G@T(Kp-K)@rot(K,X,th['fork']);D['Wheel stem']=W;W=W@rot((0,FY,0),(0,0,1),90*u('w_turn'))
        for b in s.wb: D[b]=W
    def extraM(s):
        for n,p_,h in zip(ST,['Gate L']+ST[:-1],(A,B,B,B,K)): s.bpar[n]=p_;s.bhead[n]=tuple(h)
        g='Gate L';X=np.array([1.,0,0]);sl=lambda *x:s.slide.update(frozenset(q) for q in x)
        for sg in(1,-1): s.mem(g,'strut lug %+d'%sg,bx((sg*18.6,46,263),(sg*22,64,311)),'Shoe')
        s.mem(g,'strut bracket',bx((-22,46,305.5),(22,95,310.5)),'Shoe');s.mem(g,'strut pin',cy(A-X*24,A+X*24,3.2),'Pin')
        for sg in(1,-1): s.mem('Strut link','link ear %+d'%sg,bx(B+[sg*9,-8,-9],B+[sg*13,8,13]),'Shoe')
        [s.mem('Strut link','link pin %+d'%q,cy(B+X*q*8.5,B+X*q*15,3.2),'Pin') for q in(1,-1)];s.mem('Strut 1','strut eye',cy(B-X*8,B+X*8,8),'Shoe');s.mem('Strut 1','strut neck',cy(B,B+U_*14,6),'Rail')
        s.mem('Strut 3','fork eye',cy(K-X*7,K+X*7,7),'Shoe')
        for sg in(1,-1): s.mem('Wheel stem','stem ear %+d'%sg,bx(K+[sg*8,-7,-9],K+[sg*12,9,8]),'Shoe')
        s.mem('Wheel stem','stem pin',cy(K-X*14,K+X*14,2.8),'Pin');s.mem('Wheel stem','swivel',cy((0,FY,86),(0,FY,93),12),'Shoe');fk=s.wb[-1]
        sl(*[(a,b) for a,b in zip([g]+ST,ST+[fk])],('Strut 1','Strut 3'),(g,'Strut 1'))

"""ID1 design study. Build static replacement shells, never touch an input asset."""
from parts import *
from functools import lru_cache

@lru_cache(None)
def model(pick):
    assert pick in ('r3','A','B')
    b = pick=='B'
    drop=56 if b else 36
    pieces=[]
    # Slot pins, digit stacks, louvres and their optical enclosure move in groups.
    for i,n,j,v,norm,t,c in sections():
        changed=False
        if pick!='r3':
            if i in (0,1,2,41,42):
                def replace(l,h):
                    width,height,depth=h-l
                    if i==0:return width>1700 or (500<width<520 and 420<depth<427)
                    if i==1:return width>1480 or (518<width<522 and 415<depth<425) or (max(abs(l[0]),abs(h[0]))>860 and 265<depth<270)
                    if i==2:return width>1600
                    return width>490 and h[1]<=723
                t=np.vstack([f for f,l,h in islands(v,t) if not replace(l,h)])
            if i in range(41,48) or ' Digit' in n or ' Readout' in n:
                v=v.copy()
                v[:,1]-=drop
                changed=True
        if len(t):
            ix,rev=np.unique(t.ravel(),return_inverse=True)
            pieces.append((n,j,c,v[ix],norm[ix],rev.reshape(-1,3),changed))
    if pick=='r3':return pieces
    chest=bones.index('chest')

    def plate(name,c,axis,poly,l,h,cut=3,mirror=False,shift=(0.,0.)):
        # Convex side/plan profiles, cut back both rims. Offset high end for rake.
        a=np.array(poly,dtype=float)
        e=np.roll(a,-1,axis=0)-a
        cross=e[:,0]*np.roll(e[:,1],-1)-e[:,1]*np.roll(e[:,0],-1)
        if cross.sum()<0:a=a[::-1]
        e=np.roll(a,-1,axis=0)-a
        u=np.c_[-e[:,1],e[:,0]]/np.linalg.norm(e,axis=1)[:,None]
        p=np.roll(u,1,axis=0)
        inset=a+cut*(u+p)/(1+(u*p).sum(1))[:,None]
        assert h-l>cut*2
        rings=[]
        for z,ring in ((l,inset),(l+cut,a),(h-cut,a),(h,inset)):
            biased=ring+np.asarray(shift)*(z-l)/(h-l)
            rings.append(np.c_[biased,np.full(len(a),z)])
        # (z,y,x) for side and (x,z,y) for plan are both reflected.
        pts=np.vstack(rings)[:,(2,1,0) if axis==0 else (0,2,1)]
        faces=[];N=len(a)
        for k in range(1,N-1):
            faces.extend([(0,k+1,k),(3*N,3*N+k,3*N+k+1)])
        for k in range(3*N):
            t=k+1 if (k+1)%N else k+1-N
            faces.extend([(k,t,t+N),(k,t+N,k+N)])
        for s in ([1,-1] if mirror else [1]):
            tv=(pts*np.array([s,1,1]))[np.asarray(faces)[:,::-s]]
            normal=np.cross(tv[:,1]-tv[:,0],tv[:,2]-tv[:,0])
            length=np.linalg.norm(normal,axis=1)
            assert length.min()>.01,name
            assert np.einsum('ij,ij->i',normal,tv.mean(1)-tv.mean((0,1))).min()>0,name
            normal=np.repeat(normal/length[:,None],3,axis=0)
            pieces.append((name+str(s),chest,c,tv.reshape(-1,3),normal,
                           np.arange(tv.shape[0]*3).reshape(-1,3),True))

    def side(n,c,poly,l,h,cut=4,shift=(0,0)):
        plate(n,c,0,poly,l,h,cut,True,shift)
    def plan(n,c,poly,l,h,cut=4,mirror=False,shift=(0,0)):
        plate(n,c,1,poly,l,h,cut,mirror,shift)
    def outline(w,tail,nose,back,front):
        return [(-w,-tail+back),(-w+back,-tail),(w-back,-tail),(w,-tail+back),
                (w,nose-front),(w-front,nose),(-w+front,nose),(-w,nose-front)]
    # Plinth under the four-bit indicator. The glass housing and all wires stay rigid.
    plan('Socket',3,[(-250,54),(250,54),(250,690),(211,764),(-211,764),(-250,690)],648,719-drop,2)
    plan('Keel',1,outline(738,1178,1270,245,160),478,567,7)
    plan('Seam',2,outline(775,1190,1290,270,173),556,584,4)
    plan('Deck',0,outline(862,1220,1320,296,90),574,654,6)
    # Re-cut the five steps as sloping webs with a thin silver cap.
    for i in range(5):
        z=1090-i*426
        top=668+74*i
        side('Step'+str(i),0,[(z-210,top-4),(z-210,620),(z+142,620),(z+210,top-18),(z+210,top-4)],348,854,3)
        side('Lip'+str(i),1,[(z-210,top-12),(z+198,top-12),(z+210,top+6),(z-210,top+6)],342,862,3)
    # A pair of rails flank the registration plate. Ends sit below both front pots.
    if not b:
        side('Leading',0,[(1230,645),(1178,535),(1260,462),(1460,510),(1504,556),(1408,623)],282,835,7,(-88,4))
        side('Edge',1,[(1174,478),(1342,515),(1384,557),(1302,550),(1162,508)],831,849,3)
        side('Ramp',0,[(-917,698),(-784,546),(468,536),(1102,574),(1115,606),(-756,915)],867,944,7,(-50,0))
        side('Sill',0,[(-823,630),(1086,568),(1092,630),(-816,652)],835,902,3)
        for z in (-515,-89,337):
            y=round(630-.145*z)
            side('Vent',3,[(z-122,y+12),(z+124,y-24),(z+97,y-8),(z-98,y+23)],942,953,2)
        side('Rim',1,[(-796,856),(1010,597),(1026,620),(-780,917)],941,956,3)
        side('Rear',0,[(-1188,833),(-885,667),(-636,835),(-615,964),(-1070,1074)],686,814,7)
        side('RearTip',1,[(-1110,1008),(-1072,1074),(-725,988),(-709,958)],808,828,3)
    else:
        side('Beak',0,[(1086,540),(1318,458),(1664,464),(1680,499),(1362,651),(1040,639)],269,862,8,(-149,0))
        side('Chine',1,[(1318,463),(1664,465),(1673,489),(1290,512)],270,864,5,(-149,0))
        side('Sill',0,[(-811,574),(1234,572),(1278,599),(1142,642),(-870,636)],835,934,5)
        side('Fender',0,[(735,569),(1170,480),(1390,511),(1154,641),(884,652)],826,1005,7,(-105,0))
        side('FenderEdge',1,[(864,523),(1068,483),(1280,510),(1080,531)],1001,1016,3)
        # Two interrupted sweeps expose the five separate steps, with the bottom
        # of the front support open to the suspension at the track.
        side('Swell',0,[(391,727),(557,529),(716,551),(884,609),(791,647)],870,973,5,(-45,0))
        side('SwellEdge',1,[(351,719),(400,672),(721,650)],967,981,3)
        side('Sweep',0,[(-451,876),(-297,535),(-135,519),(453,616),(391,683)],868,1003,7,(-65,0))
        side('SweepEdge',1,[(-512,872),(-477,806),(277,695)],998,1012,3)
        side('Haunch',0,[(-1048,928),(-853,512),(-640,521),(-375,674),(-452,803)],866,1026,7)
        side('HaunchEdge',1,[(-987,833),(-684,574),(-527,680),(-621,782)],1020,1038,5)
        side('Insert',3,[(-893,801),(-678,617),(-602,673),(-675,760)],1032,1046,3)
        side('Bastion',0,[(-1324,882),(-970,572),(-688,600),(-603,934),(-1150,1174)],683,946,9,(-126,0))
        side('BastionEdge',1,[(-1345,1090),(-790,944),(-734,948),(-1272,1177)],938,963,4)
    return pieces

if __name__=='__main__':
    for p in ('r3','A','B'):
        mm=model(p)
        print(p,sum(len(q[5]) for q in mm))

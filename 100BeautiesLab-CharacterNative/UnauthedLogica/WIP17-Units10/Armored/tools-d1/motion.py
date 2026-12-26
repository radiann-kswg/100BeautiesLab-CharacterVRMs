from source import *
def motions(poses,bind):
    def extension(f,transfer=False):
        travel=440*smooth(f,1,24 if transfer else 88)
        free=780*smooth(f,24,36) if transfer else 0
        return [(-Y*.001)*(travel*j/3*(1-free/780)+free) for j in range(4)]
    def support(frames,transfer=False):
        return {(k,'translation'):[extension(f,transfer)[j] for f in frames]
            for j,k in enumerate(('BaseRail','SlideA','SlideB','Tray'))}
    tray=support([min(f,206-f) for f in range(1,206)])
    cycle={}
    for j in range(8):
        key='Barrel'+'LR'[j//4]+str(1+j%4)
        cycle[key,'translation']=[Z*(.048*smooth(min(u,11-u),0,5)) for u in range(-12*j,96-12*j)]
    return [('CoreTray',205,tray),('ArmsCycle',96,cycle)]+[
        (name,145,transform(poses[0],poses[index],bind,support(range(1,146),True),index==2))
        for index,name in enumerate(['ToGatling','ToTwin'],1)]

def transform(start,end,bind,tracks,twin):
    # Four operations per side. Receiver with folding leg, paired side covers,
    # rotor, locking pylon. Waypoints refer to the centre of each assembly.
    for h,i in [('R',-1),('L',1)]:
        root='GunGrip'+h
        y=150 if twin or i<0 else 450
        spread=i*338
        height=620
        for group,key,pivot,keys in [
            ('Shoe',root,O,[(47,None),(62,(spread,-28,120)),(73,(spread,-28,120)),
                    (82,(spread,-28,height)),(91,(spread,y,height))]),
            ('Shin','Shin'+h,150*Z,[(47,None),(62,(spread,348,393),0),(73,(spread,367,245),1),
                    (82,(spread,367,245),1),(91,(spread,y,height-190),1)]),
            ('Belt','Belt'+h,O,[(36,None),(47,(i*573,174,560),0),(62,(i*573,174,560),0),
                    (73,(i*608,y,651),1),(82,(i*608,y,651),1),(91,(spread+i*185,y,height),1)]),
            ('Hood','Hood'+h,O,[(36,None),(47,(i*151,0,1170),0),(62,(i*151,0,1170),0),
                    (73,(i*146,y,920),1),(82,(i*146,y,920),1),(91,(spread-i*191,y,height),1)]),
            ('Rotor','GunSpin'+h,-250*Y,[(36,None),(47,(i*460,-127,1100),0),
                    (62,(i*411,-449,991),1),(73,(i*411,-449,991),1),
                    (82,(spread-(73*i if twin else 0),-449,height),1),
                    (91,(spread-(73*i if twin else 0),-449,height),1),(98,(spread-(73*i if twin else 0),-250,height),1)]),
            ('Pylon','Latch'+h,O,[(36,None),(47,(i*210,-282,812),0),
                    (54,(i*(282 if twin else 342),-369,534),.44),
                    (62,(i*(338 if twin else 561),-435,435 if twin else 573),1),
                    (73,(i*(338 if twin else 561),-435,435 if twin else 573),1),
                    (82,(spread+(0 if twin else i*215),-435,height-225 if twin else height),1),
                    (91,(spread+(0 if twin else i*215),-435,height-225 if twin else height),1),
                    (98,(spread+(0 if twin else i*215),-242,height-225 if twin else height),1)])]:
            if group in ('Shoe','Shin','Belt','Hood'):
                keys.append((98,*keys[-1][1:]))
            uid=h+'.'+group+'.000'
            rest,goal=start[uid],end[uid]
            pos=rest@pivot
            dest=goal@pivot+712*Z
            q=(goal@rest.inverted()).to_quaternion()
            off=bind[key]*1000-pos
            final=V(dest)
            if group=='Pylon':final+=-46*Z if twin else i*35*X
            keys=keys+[(111,final,1),(121,dest,1),(145,dest,1)]
            loc=[];rots=[]
            for f in range(1,146):
                k=next(j for j in range(1,len(keys)) if f<=keys[j][0])
                a,b=keys[k-1:k+1]
                t=smooth(f,a[0],b[0])
                p=V(a[1] or pos).lerp(V(b[1] or pos),t)
                qa=a[2] if len(a)>2 else 0
                qb=b[2] if len(b)>2 else 0
                r=Q().slerp(q,qa*(1-t)+qb*t)
                delta=(p+(r@off))*.001-bind[key]
                if f<=keys[0][0]:delta=V(O)
                if key!=root:delta-=tracks[root,'translation'][f-1]
                loc.append(delta);rots.append(r)
            # Repeat the actual F121 sample to prevent float jitter when holding.
            loc[121:]=[loc[120]]*24
            rots[121:]=[rots[120]]*24
            tracks[key,'translation']=loc
            if key!=root:tracks[key,'rotation']=rots
    return tracks

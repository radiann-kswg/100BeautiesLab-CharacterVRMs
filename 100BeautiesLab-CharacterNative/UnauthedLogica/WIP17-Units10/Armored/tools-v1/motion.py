from source import *

def rigging(joint):
    joint('hips',(0,0,cz-210),None)
    joint('spine',(0,0,cz-114),'hips')
    joint('chest',center,'spine')
    joint('neck',(0,0,1250))
    joint('head',(0,-50 if unit=='82' else -175,1335),'neck')
    joint('Slide',(0,0,cz-172))
    joint('Tray',(0,0,cz-178))
    joint('Core',center,'Tray')
    frames=[min(f,206-f) for f in range(1,206)]
    tray={}
    cycle={}
    for side,i in sides:
        joint(side+'Door',hinge(i))
        tray[side+'Door','rotation']=[rot(Z,-i*90*smooth(f,1,33)) for f in frames]
        if unit=='82':
            shoulder=(332,0,1091)
            arm=[(448,0,1113),(501,-69,769),(550 if i>0 else 501,-286,769)]
            leg=[(180,0,748),(180,-4,392),(180,-30,122)]
        else:
            shoulder=(206,-89,778)
            front,rear,y=(451,550,392) if unit=='189' else (477,561,361)
            arm=[(231,-131,678),(front,-y,413),(front,-y,148)]
            leg=[(231,131,678),(rear,y,413),(rear,y,148)]
        joint(side+'Shoulder',(i*shoulder[0],*shoulder[1:]))
        for names,root,points in [(('UpperArm','LowerArm','Hand'),side+'Shoulder',arm),
                                  (('UpperLeg','LowerLeg','Foot'),'hips',leg)]:
            for name,(x,y,z) in zip(names,points):
                joint(side+name,(i*x,y,z),root)
                root=side+name
    for key,d in [('Slide',travel*.0005),('Tray',travel*.001)]:
        tray[key,'translation']=[direction*(d*smooth(f,34,88)) for f in frames]
    def pulse(f,a,b,c,d):
        return smooth(f,a,b)-smooth(f,c,d)
    if unit=='82':
        for name,z,start in [('Low',677,1),('High',869,34)]:
            joint(name,(-501,-546,z),'rightHand')
            cycle[name,'translation']=[Y*(.036*pulse(f,start,start+6,start+7,start+17)) for f in range(1,97)]
        joint('Carry',(-701,-426,726),'rightHand')
        cycle['Carry','translation']=[Z*(.081*pulse(f,17,33,36,51)) for f in range(1,97)]
        cycle['leftLowerArm','rotation']=[rot(X,62*pulse(f,51,69,71,96)) for f in range(1,97)]
    else:
        for j in range(4):
            z=1170-j*140
            if unit=='89':
                for k in range(4):
                    name='Port%02d'%(4*j+k)
                    joint(name,(k*140-210,-404,z))
                    a=1+6*(4*j+k)
                    cycle[name,'translation']=[Y*(.015*pulse(f,a,a+2,a+2,a+5)) for f in range(1,97)]
            else:
                rest=[38,77,38,0][j]
                key='Gate'+str(j)
                joint(key,(0,-530,z))
                a=1+24*j
                def angle(f):
                    return ((77-rest)*smooth(f,a,a+4)-39*smooth(f,a+10,a+14)
                            -38*smooth(f,a+15,a+19)+rest*smooth(f,a+19,a+23))
                cycle[key,'rotation']=[rot(X,angle(f)) for f in range(1,97)]
                name='Row'+str(j)
                joint(name,(0,-404,z))
                cycle[name,'translation']=[Y*(.015*pulse(f,a+4,a+7,a+7,a+10)) for f in range(1,97)]
    return [('CoreTray',205,tray),('ArmsCycle',96,cycle)]

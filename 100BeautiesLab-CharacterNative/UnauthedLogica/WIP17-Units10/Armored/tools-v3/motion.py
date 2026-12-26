"""24 fps. Translations are offsets in Blender metres. All rest axes are parallel."""
from source import *

def rigging(joint):
    joint('hips',(0,0,cz-170),None)
    joint('spine',(0,0,cz-114),'hips')
    joint('chest',center,'spine')
    joint('neck',(0,0,cz+190))
    joint('head',(0,-35,height-130),'neck')
    frames=[min(f,206-f) for f in range(1,206)]
    tray={}
    for side,i in sides:
        key=side+'Hatch'
        joint(key,hinge(i))
        tray[key,'rotation']=[rot(Z,-i*90*smooth(f,1,33)) for f in frames]
    joint('CoreGuide',(0,0,cz-172))
    joint('Tray',(0,0,cz-178))
    joint('Core',center,'Tray')
    for key,d in [('CoreGuide',travel*.0005),('Tray',travel*.001)]:
        tray[key,'translation']=[direction*(d*smooth(f,34,88)) for f in frames]
    def chain(side,parent,parts,positions):
        for part,p in zip(parts,positions):
            joint(side+part,p,parent)
            parent=side+part
    for side,i in sides:
        if unit=='00':
            arm=[(i*428,-263,867),(i*523,-309,791),(i*730,-478,476),(i*749,-546,188)]
            leg=[(x,-y,z) for x,y,z in arm[1:]]
        elif unit=='07':
            arm=[(i*x,0,1172) for x in (90,131,393,655)]
            leg=[(i*440,0,z) for z in (730,503,243)]
        else:
            q=rot(Z,i*60)
            leg=[q@V((0,-y,z)) for y,z in [(238,612),(488,386),(593,149)]]
            arm=[rot(Z,i*120)@V((0,-y,896)) for y in (205,312,429,538)]
        chain(side,'hips',['UpperLeg','LowerLeg','Foot'],leg)
        chain(side,'chest',['Shoulder','UpperArm','LowerArm','Hand'],arm)
    cycle={}
    def phase(a,b,c,d):
        return [smooth(f,a,b)-smooth(f,c,d) for f in range(96)]
    if unit=='00':
        for j in range(4):
            p,q=station(j)
            a=24*[0,3,1,2][j]
            aim='Aim'+str(j)
            joint(aim,p)
            cycle[aim,'rotation']=[rot(Z,(1 if j<2 else -1)*5*u) for u in phase(a,a+5,a+18,a+23)]
            ring='Ring'+str(j)
            joint(ring,p)
            cycle[ring,'rotation']=[rot(Z,180*u) for u in phase(a+12,a+17,a+17,a+23)]
            for k,i in enumerate((-1,1)):
                key='Recoil'+str(j)+str(k)
                joint(key,p+q@V((84*i,-280,185)),aim)
                b=a+4+5*k
                cycle[key,'translation']=[q@Y*(.024*u) for u in phase(b,b+2,b+2,b+6)]
    elif unit=='07':
        for j in range(6):
            x=655-262*j
            key='Recoil'+str(j)
            joint(key,(x,-355,1172),('left' if x>0 else 'right')+['UpperArm','LowerArm','Hand'][round((abs(x)-131)/262)])
            a=16*j
            cycle[key,'translation']=[Y*(.056*u) for u in phase(a,a+5,a+5,a+15)]
    else:
        chain('Rear','hips',['Upper','Lower','Foot'],[(0,238,612),(0,488,386),(0,593,149)])
        for j in range(3):
            key='Bundle'+str(j)
            q=rot(Z,j*120)
            joint(key,q@V((0,-560,896)),['chest','leftHand','rightHand'][j])
            a=32*j
            cycle[key,'translation']=[q@(-Y)*(.036*u) for u in phase(a,a+6,a+25,a+31)]
            cycle[key,'rotation']=[rot(q@Y,120*u) for u in phase(a+6,a+15,a+16,a+25)]
    return [('CoreTray',205,tray),('ArmsCycle',96,cycle)]

from source import *
def rigging(joint):
    joint('hips',(0,0,cz-170),None)
    joint('spine',(0,0,cz-114),'hips')
    joint('chest',center,'spine')
    joint('Hatch',pivot)
    joint('neck',(0,-232,cz+168),'chest' if unit=='06' else 'Hatch')
    joint('head',{'05':(0,-431,1055),'06':(0,-387,986),'14':(0,-632,875)}[unit],'neck')
    joint('Slide',(0,0,cz-172))
    joint('Tray',(0,0,cz-178))
    joint('Core',center,'Tray')
    frames=[min(f,206-f) for f in range(1,206)]
    tray={('Hatch','rotation'):[rot(X,-90*smooth(f,1,33)) for f in frames]}
    for key,d in [('Slide',travel*.0005),('Tray',travel*.001)]:
        tray[key,'translation']=[direction*(d*smooth(f,34,88)) for f in frames]
    cycle={}
    for side,i in sides:
        if unit=='06':
            joint(side+'Shoulder',(i*310,0,816))
            for j,part in enumerate(('UpperLeg','LowerLeg','Foot')):
                joint(side+part,(i*(170+75*j),0,540-125*j),['hips',side+'UpperLeg',side+'LowerLeg'][j])
            for j,part in enumerate(('UpperArm','LowerArm','Hand')):
                y=(j-1)*598
                joint(side+part,(i*490,y,739),[side+'Shoulder',side+'UpperArm',side+'LowerArm'][j])
                key=side+'Wheel'+str(j)
                joint(key,(i*490,y,285),side+'Foot')
                cycle[key,'rotation']=[spin(f) for f in range(96)]
                axis=rot(Z,i*(14+j*56))@Y
                key=side+'Recoil'+str(j)
                joint(key,(i*490,y,896),side+part)
                a=16*(2*j+int(i<0))
                cycle[key,'translation']=[axis*(.029*(smooth(f,a,a+6)-smooth(f,a+6,a+15))) for f in range(96)]
            continue
        if unit=='14':
            joint(side+'Shoulder',(i*230,78,988))
            for j,(part,y,z) in enumerate([('UpperLeg',72,864),('LowerLeg',-209,518),('Foot',104,224)]):
                joint(side+part,(i*310,y,z),['hips',side+'UpperLeg',side+'LowerLeg'][j])
            joint(side+'Wheel',(i*310,286,174),side+'Foot')
            cycle[side+'Wheel','rotation']=[spin(f) for f in range(96)]
            for j,part in enumerate(('UpperArm','LowerArm','Hand')):
                x=i*(384+j*111)
                root=(x,134+88*j,988-104*j)
                joint(side+part,root,[side+'Shoulder',side+'UpperArm',side+'LowerArm'][j])
                first=side+'Blade'+str(j)
                tip=side+'Tip'+str(j)
                joint(first,root,side+part)
                joint(tip,(x,547+71*j,1242-164*j),first)
                # Inner, middle and outer pairs. The distal joint follows the root on opening.
                a=32*j
                cycle[first,'rotation']=[rot(X,12*(smooth(f,a,a+10)-smooth(f,a+21,a+31))) for f in range(96)]
                cycle[tip,'rotation']=[rot(X,24*(smooth(f,a+6,a+15)-smooth(f,a+16,a+25))) for f in range(96)]
            continue
        joint(side+'Shoulder',(i*232,159,1025))
        for k,(name,p) in enumerate(zip(['UpperLeg','LowerLeg','Foot'],[(302,-35,824),(302,257,523),(302,-27,164)])):
            joint(side+name,(i*p[0],*p[1:]),['hips',side+'UpperLeg',side+'LowerLeg'][k])
        for j in range(3):
            key=side+'Wing'+str(j)
            joint(key,(i*377,186+j*105,1108-j*80),side+'Shoulder')
            # Stagger left/right, from the highest hinge down. Each return overlaps the next closure.
            a=14*(2*j+int(i<0))
            cycle[key,'rotation']=[rot(Y,i*[23,16,17][j]*(smooth(f,a,a+8)-smooth(f,a+8,a+23))) for f in range(96)]
        for j,name in enumerate(['UpperArm','LowerArm','Hand']):
            joint(side+name,(i*(295+135*j),186,1108+88*j),[side+'Shoulder',side+'UpperArm',side+'LowerArm'][j])
    return [('CoreTray',205,tray),('ArmsCycle',96,cycle)]

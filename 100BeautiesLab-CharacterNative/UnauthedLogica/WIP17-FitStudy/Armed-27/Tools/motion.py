"""Rigid deployment cues, millimetres in Blender's front -Y space."""
from source import *
def rigging(joint):
    if series==4:
        from rack import rigging as r4
        return r4(joint)
    joint('hips',(0,0,cz-214),None)
    joint('spine',(0,0,cz-120),'hips')
    joint('chest',center,'spine')
    joint('neck',(0,0,cz+120))
    joint('head',(0,-100,cz+185),'neck')
    joint('Slide',(0,0,cz-172))
    joint('Tray',(0,0,cz-178))
    joint('Core',center,'Tray')
    frames=[min(f,206-f) for f in range(1,206)]
    tray={};cycle={}
    for side,i in sides:
        joint(side+'Door',hinge(i))
        tray[side+'Door','rotation']=[rot(Z,-i*90*smooth(f,1 if unit!='27' else 30,52 if unit=='27' else 33)) for f in frames]
        for suffix,xyz,parent in [('Shoulder',(215,0,cz+90),'chest'),('UpperArm',(300,-20,cz+70),'Shoulder'),('LowerArm',(405,-150,cz),'UpperArm'),('Hand',(490,-300,cz-50),'LowerArm'),('UpperLeg',(156,0,cz-212),'hips'),('LowerLeg',(180,20,(cz-212)*.52),'UpperLeg'),('Foot',(180,0,95),'LowerLeg')]:
            joint(side+suffix,(i*xyz[0],*xyz[1:]),parent if parent in ('chest','hips') else side+parent)
    for key,d in [('Slide',travel*.0005),('Tray',travel*.001)]:
        tray[key,'translation']=[direction*(d*smooth(f,53 if unit=='27' else 34,88)) for f in frames]
    def pulse(f,a,b,c,d):return smooth(f,a,b)-smooth(f,c,d)
    def swivel(name,p,axis,fn,parent='chest'):
        joint(name,p,parent)
        cycle[name,'rotation']=[rot(axis,fn(f)) for f in range(96)]
    def slide(name,p,axis,fn,parent='chest'):
        joint(name,p,parent)
        cycle[name,'translation']=[axis*(.001*fn(f)) for f in range(96)]
    if unit=='93':
        for count,name,p in [(2,'Divide2',(453,-300,1235)),(8,'Divide8',(0,-456,807))]:
            swivel(name,p,Y,lambda f:sum(360/count*smooth(f,j*96/count,(j+1)*96/count-1) for j in range(count)))
    if unit=='124':
        for side,i in sides:
            swivel(side+'Knife',(i*526,-159,717),X,lambda f:2*sin(2*pi*f*(4 if i>0 else 6)/95),side+'LowerArm')
    if unit=='225':
        for j in range(PALLETS):
            p,a=link(j)
            k='Pallet%02d'%j
            joint(k,p)
            steps=[link(j+smooth(f,2,72)) for f in range(96)]
            cycle[k,'translation']=[(pt-p)*.001 for pt,b in steps]
            cycle[k,'rotation']=[Q(X,(b-a+pi)%(2*pi)-pi) for pt,b in steps]
        slide('Outlet',(0,-562,1245),Y,lambda f:9*pulse(f,72,77,79,94))
    if unit=='280':
        for j in range(9):
            slide('Port'+str(j),((j%3-1)*143,-397,960-j//3*143),-Y,lambda f:24*pulse(f,j*9,j*9+6,80,94))
        for side,i in sides:
            swivel(side+'Fan',(i*390,67,843),Y,lambda f:-i*4*sum(pulse(f,j*9,j*9+4,j*9+4,j*9+9) for j in range(0 if i<0 else 1,9,2)))
    if unit=='20':
        for side,i in sides:
            start=0 if i>0 else 48
            swivel(side+'Shield',(i*628,71,901),Y,lambda f:i*3*pulse(f,start,start+9,start+38,start+47))
            swivel(side+'Wrist',(i*447,-383,817),Y,lambda f:i*180*pulse(f,start+18,start+29,start+35,start+47))
            for j in range(4):
                q=rot(Y,90*j+37)
                swivel(side+'Jaw'+str(j),X*(447*i)+Z*817+q@V((0,-393,191)),q@X,
                       lambda f:11*pulse(f,start+j*4,start+j*4+5,start+30,start+36),side+'Wrist')
    if unit=='27':
        for k in range(3):
            a=(-60,60,180)[k]
            q=rot(Z,a)
            parent='chest'
            if k==2:
                parent='Elevator'
                for j in range(4):
                    key='Rack'+str(j) if j<3 else parent
                    joint(key,(0,300,588))
                    tray[key,'translation']=[Z*(.25*(j+1)*smooth(f,1,29)) for f in frames]
            for j in range(3):
                p=q@V(((j-1)*151,(-575 if k==2 else -540)-(96 if j==1 else 0),(1480 if k==2 else 1140)-abs(j-1)*146))
                b=k*32+2+j*7
                swivel('Inlet'+str(k*3+j),p+q@(Y*62+Z*4),q@X,lambda f:-72*pulse(f,b,b+5,b+6,b+12),parent)
    if unit=='30':
        for j in range(8):
            q=rot(Y,45*j+22.5)
            slide('Feed'+str(j),Z*1107+q@V((0,-463,258)),q@(-Z),lambda f:23*pulse(f,9*j,9*j+6,9*j+6,9*j+13))
        slide('Breech',(0,-539,1107),Y,lambda f:27*pulse(f,70,78,79,95))
    if unit=='112':
        for side,i in sides:
            b=0 if i>0 else 48
            swivel(side+'Scythe',(i*391,318,1324),X,lambda f:-23*smooth(f,b,b+29)+39.5*smooth(f,b+29,b+36)-16.5*smooth(f,b+37,b+47),side+'UpperArm')
    if unit=='273':
        for j in range(8):
            swivel('Lid'+str(j),((j-3.5)*145,-546,1344),X,lambda f:-78*pulse(f,j*8,j*8+9,69,79))
        slide('Clear',(0,-573,1452),-Z,lambda f:52*pulse(f,64,76,79,95))
    return [('CoreTray',205,tray),('ArmsCycle',96,cycle)]

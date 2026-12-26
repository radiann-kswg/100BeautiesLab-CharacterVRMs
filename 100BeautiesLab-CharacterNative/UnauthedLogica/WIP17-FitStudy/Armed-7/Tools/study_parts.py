from source import *
from parts import primitives

def preview(add):
    # Use the same bone frames for the stills and the independent intersection probe.
    def attach(key,mat,label,v,f):
        x,y,z=np.mean(v,axis=0)
        if key=='Fork':joint='Fork'+str(1 if x>0 else -1)
        elif key=='Shutter':joint='Shutter'+str(round((1210-z)/140))
        elif key=='Cassette':joint='Magazine'
        else:joint='chest'
        add(joint,mat,'B '+label,v,f)
    box,pin,tube,screw,turned=primitives(attach)

    D,S,A,B,W='Frame','Steel','Armor','Input','Plate'
    if unit=='124':
        for i in [-1,1]:
            p=V((492*i,-62,639))
            pin('Fork','Pivot cap',p-108*Y,56,18,Y,D,32)
            tube('Fork','Bearing face',p-118*Y,-Y,6,31,49,W)
            pin('Fork','Spindle',p-124*Y,26,10,Y,S,12)
            for a in range(0,360,90):screw('Fork',p+V((40*cos(rad(a)),-125,40*sin(rad(a)))),-Y,4)
            for j in [-1,1]:
                box('Fork','Clamp',(492*i+j*72,-129,693),(16,10,44),S,2,rot(Y,i*20))
            for z in (548,566,584):
                box('Fork','Slot',(502*i,-147,z+31),(48,6,4),S,.8)
            for y in (-78,73):
                screw('Shell',(460*i,y,942),i*X,6)
                box('Shell','Split',(459*i,y,879),(3,4,91),D,1)
    if unit=='189':
        for i in [-1,1]:
            x=i*290
            box('Matrix','Recess',(x,-364,1000),(26,51,556),D,4)
            box('Matrix','Guide',(x,-392,1000),(16,12,552),S,2)
            for j in range(4):
                z=1210-j*140
                box('Shutter','Carriage',(x,-412,z),(25,12,56),D,3)
                box('Shutter','Edge',(i*278,-420,z),(43,8,25),S,2)
                screw('Shutter',(x,-425,z),-Y,6)
            for z in (737,1263):screw('Matrix',(x,-396,z),-Y,6)
        for j in range(4):
            for k in range(4):
                x=140*k-210;z=1210-140*j
                box('Shutter','Fold',(x,-431,z+17),(76,3.2,4),D,.9)
                for i in (-1,1):screw('Shutter',(x+i*46,-431,z-4),-Y,3.5)
    if unit=='225':
        for i in [-1,1]:
            for y,z in [(-471,1275),(-471,1042),(-533,963),(-683,963),(-158,1489)]:
                a=V((i*217,y,z))
                pin('Cassette','Outer seat',a,31,13,X,D,24)
                pin('Cassette','Axle',a+X*i*8,21,8,X,S,16)
                screw('Cassette',a+X*i*13,X*i,8)
            box('Cassette','End cap',(i*218,-684,953),(30,114,106),W,8)
            box('Cassette','Front pad',(i*218,-745,951),(29,14,74),D,4)
            for z in (929,973):screw('Cassette',(i*218,-754,z),-Y,6)
            box('Outlet','Socket',(i*202,-673,888),(47,117,12),D,2)
            for j in range(3):
                box('Outlet','Cooling slot',(i*288,-624+j*27,796),(4,12,77),D,1)
        box('Cassette','Retainer',(0,-748,987),(421,29,31),D,5)
        for i in range(-2,3):
            box('Cassette','Channel',(i*82,-764,987),(59,6,16),S,2)

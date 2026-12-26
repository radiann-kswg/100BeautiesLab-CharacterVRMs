"""82: enclosing the fixed root without carrying a shield across the transfer link."""
import numpy as np
TITLE=('上下の筒を別々に受け、左の手元に短い返し','後ろから上下に開く装甲と外へ流れる鍔')
SHOTS=[(1,0,0),(1,-90,0),(1,60,18),(69,60,18)]
PLATE,FRAME,STEEL,ARMOR=range(4)
def build(s,option):
    b=option=='B'
    h='rightHand'
    def section(key,material,ribs):
        # z, centre x, centre y, x/y half dimensions, corner
        pts=[]
        for z,x,y,w,t,c in ribs:
            for a in (-1,1):
                for d in (-1,1):
                    pts.extend([(x+a*(w-c),y+d*t,z),(x+a*w,y+d*(t-c),z)])
        s.hull(key,material,pts)
    # Both saddles lead back to the frame behind the vertical carry path.
    for d in (-1,1):
        y=773+96*d
        section(h,PLATE,[(130,-594,y,34,64,13),(240,-650,y,40,62,12),(345,-654,y,29,53,8)])
        section(h,ARMOR,[(110,-625,y,28,47,13),(204,-667,y,38,63,12),(355,-674,y,26,44,10)])
        s.pin(h,FRAME,(-690,y,235),(-712,y,235),36,16)
        s.pin(h,STEEL,(-709,y,235),(-720,y,235),23,12)
        s.pin(h,PLATE,(-716,y,235),(-724,y,235),11,6)
        # Forward stop before the sliding muzzle. No part covers the carry scale.
        section(h,FRAME,[(212,-521,y+d*77,76,18,10),(316,-521,y+d*95,90,21,9),
                          (448,-509,y+d*106,58,10,6)])
        if b:
            section(h,ARMOR,[(105,-636,y+d*89,49,33,16),(208,-665,y+d*105,58,54,15),
                              (344,-650,y+d*86,59,38,15),(446,-634,y+d*83,26,17,6)])
            section(h,PLATE,[(142,-694,y+d*106,18,17,7),(205,-719,y+d*116,20,27,10),
                              (358,-690,y+d*92,15,22,6)])
            section(h,ARMOR,[(259,-567,y+d*107,76,30,14),(339,-566,y+d*117,87,34,13),
                              (567,-518,y+d*107,54,12,8)])
        else:
            section(h,ARMOR,[(229,-546,y+d*98,58,22,9),(337,-545,y+d*111,82,26,11),
                              (490,-519,y+d*110,59,13,6)])
    if b or option=='mix':
        # Broad rear fork leaves the gap between its horns open from the side.
        for d in (-1,1):
            section(h,ARMOR,[(-83,-630,773+d*236,34,18,8),(30,-657,773+d*202,62,57,18),
                            (188,-674,773+d*153,61,54,18),(241,-665,773+d*126,33,24,8)])
            section(h,FRAME,[(-47,-632,773+d*207,37,12,6),(31,-667,773+d*164,48,48,18),
                            (155,-667,773+d*126,37,30,12)])
    # Hilt and lock follow the hand. Keep the 830 mm foil and its full lit edge.
    l='leftHand'
    section(l,FRAME,[(188,601,753,39,34,8),(272,648,766,31,51,12),(345,629,764,38,37,12)])
    s.pin(l,PLATE,(646,763,262),(686,763,262),36,16)
    s.pin(l,STEEL,(685,763,262),(693,763,262),23,12)
    s.pin(l,FRAME,(692,763,262),(699,763,262),11,6)
    top=[(606,741,210),(641,741,217),(633,785,339),(610,805,295)]
    if b:
        top.extend([(814,831,220),(842,863,235),(845,871,269),(760,809,309)])
    else:
        top.extend([(721,784,223),(719,817,284)])
    s.hull(l,ARMOR,top)
    s.beam(l,PLATE,(605,706,272),(800,806,251) if b else (686,741,246),33,50,6,axis=(0,0,1))
    if b:
        # Low toe protects the grip. Keep the front plate clear.
        section(l,PLATE,[(175,573,713,31,27,12),(252,601,697,54,43,12),(310,597,704,44,25,8)])
        section(l,ARMOR,[(211,637,702,23,22,8),(258,655,706,59,37,15),(343,708,681,41,23,9),
                         (410,789,640,12,9,4)])

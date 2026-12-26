"""ID1: one stationary spherical hull, eight opening collar panels and four BCD legs."""
from factory import *


def hull(c):
    c.ring('hub',-Z*19,39,11,38,D)
    c.pin('turntable',-Z*7,52,9,A)
    c.pin('mast guide',-Z*10,9,74,D)
    for j in range(8):
        a=-90+45*j
        sector=(a-22.15,a+22.15)
        for bottom,top,mat in [(-42.8,-14,D),(-13.6,13.6,A),(14,24,D),(24.4,46,A)]:
            c.plate('casting',sector,(bottom,top),mat)
        for h in (-42,-14,12,25,43):
            c.plate('flange',sector,(h,h+1.35),D if h>0 else A,167,3)
        for k in (-18,18):
            for h in (-34,20,32):
                v=point(a+k,h)
                c.bolt(v,v.normalized(),3.6,A if h<24 else D)
        # Roll each lip over the rim first, so that the ears can clear the aperture.
        axis=polar(a+90)
        pivot=point(a,46.25,173.5)
        c.pin('collar seat',pivot,5,48,B,axis)
        c.pin('collar mount',point(a,46.25,167),7,12,A,pivot.normalized())
        lid=Carrier('Collar'+str(j),pivot,finish=rot(axis,143),t=(1,17),parent='chest')
        lid.plate('lip',sector,(46.6,59.65),A,thick=2.3)
        lid.plate('return',sector,(57.4,59.2),D,167,4)
        for s in (-1,1):
            lid.pin('hinge tab',axis*s*18-pivot.normalized()*5,4,9,D,pivot.normalized())
            lid.ring('hinge',axis*s*18,6,2.1,11,D,axis)
            v=point(a+s*15,51)
            lid.bolt(v-pivot,v.normalized(),3.1)
        # Recessed carriage across the equator.
        c.pin('spoke',polar(a)*98-Z*34,6,128,D,polar(a))
    for j in range(10):
        a=-90+(j+.5)*36
        v=polar(a)
        c.pin('output seat',v*165,21,7,D,v)
        c.ring('output rim',v*168,17,6,6,A,v)
        c.pin('output lamp',v*170,10.6,5,T,v)
        for k in (-1,1):
            c.bolt(v*167+polar(a+90)*k*28,v,3.3)
    c.pin('collector',-Y*167,17,7,P,Y)
    c.ring('collector lip',-Y*170,13,4,4,D,Y)
    c.pin('gate',-Y*171,8,3,P,Y,8)
    c.plate('legend',(-105,-75),(13,23.8),A,168,4)
    textmesh(c,cyr,58,21,lambda x,y,z:point(-90+x*.36,18+y*.34,168.15+z))
    textmesh(c,'AM-LG 755IU.'+n,72,10,lambda x,y,z:point(x*.45,32+y*.34,166.2+z))
    for j in range(5):
        c.plate('rear vent',(75,105),(-35+j*4,-33+j*4),A,168,4)
    for s in (-1,1):
        for j in (-1,1):
            a=45*j if s>0 else 180-45*j
            c.plate('input channel',(a-5,a+5),(-42,-15),A,167,4)
            c.plate('BCD input',(a-2,a+2),(-42,-15),B,169,4)
            for h in (-37,-21):
                c.plate('clamp',(a-4,a+4),(h,h+2),D,169.3,4)
            c.line('BCD feed',[point(a,-41,162),(s*110,j*53,-86),(s*97,j*64,-32)],5,B)
            c.pin('hip socket',(s*97,j*64,-32),12,29,A,X)


def suspension(side,upper,s,j):
    # Telescoping drive from the hub to the moving hip. The four inputs
    # occupy distinct quadrants, including while the assembly is stowed.
    root=V((s*97,j*64,-32))
    for k in range(3):
        frames=[]
        for f in range(88):
            v=upper.at(f,Y*j*24)-root
            frames.append(tr(root+v*(k*.32+.17),Z.rotation_difference(v)))
        drive=Carrier(side+'Drive'+str(k),poses=frames,parent='chest')
        drive.ring('slide',O,12-3*k,2,34,A if k==0 else D)
        drive.ring('stop',Z*14,13-3*k,3,6,B)
    upper.pin('coupling',Y*j*20,12,13,P,Y)
    upper.ring('clamp',Y*j*22,13,3,5,D,Y)

"""Static blockouts only. Additions are projected, never exported into the approved rigs."""
import numpy as np

def candidate(n,model):
    pts=[]
    for obj in model.nodes:
        if 'mesh' not in obj:continue
        for p in model.doc['meshes'][obj['mesh']]['primitives']:
            xyz=model.get(p['attributes']['POSITION'])
            pts.append(xyz[model.get(p['indices']).ravel()])
    def strip(a,b,width,depth):
        a,b=np.asarray(a,float),np.asarray(b,float)
        axis=b-a;axis/=np.linalg.norm(axis)
        normal=np.cross(axis,[0.,0.,1.] if abs(axis[2])<.9 else [0.,1.,0.])
        normal/=np.linalg.norm(normal)
        v=np.cross(axis,normal)
        corners=np.array([p+i*width*normal*.5+j*depth*v*.5 for p in (a,b) for i in (-1,1) for j in (-1,1)])
        idx=np.array([[0,1,3,2],[4,6,7,5],[0,4,5,1],[1,5,7,3],[2,3,7,6],[0,2,6,4]])[:,[0,1,2,0,2,3]]
        pts.append(corners[idx.ravel()]*.001)
    def line(s,coords,w,d):
        for a,b in zip(coords,coords[1:]):
            strip(np.multiply(a,[s,1,1]),np.multiply(b,[s,1,1]),w,d)
    for s in (-1,1):
        if n=='07':
            # Three open channels per side. Foot stroke is kept clear.
            for y in (406,456,506):
                line(s,[(89,y,114),(164,y,114),(203,y+15,114)],18,33)
                strip([89*s,y,112],[89*s,y,158],15,22)
            line(s,[(142,248,38),(159,230,38),(159,62,38),(142,48,38)],14,39)
            note='左右3段の開放端を胸の外へ','6つの独立した流れを段端で追う'
        elif n=='82':
            if s>0:continue
            line(s,[(81,346,104),(164,346,104),(164,417,104),(81,417,104)],18,23)
            for y in (346,417):strip([-88,y,102],[-88,y,131],23,20)
            note='右側の桁上げ管を角形に回す','上下の加算段の間だけをつなぐ'
        elif n=='225':
            line(s,[(77,314,98),(148,314,98),(148,430,98),(77,430,98)],13,37)
            strip([148*s,314,99],[148*s,314,141],16,23)
            note='FIFOの両縁を平行に折り返す','上の書込口と下の読出口を分ける'
        elif n=='30':
            line(s,[(106,485,109),(180,485,109),(180,450,109),(48,384,109)],14,23)
            strip([s*48,384,109],[0,412,157],20,18)
            note='両側から中央へ集まる受け','8入力を1つの出力に集める'
        elif n=='124':
            # Part of the outer dial guard stands clear of the front plate.
            for y in (414,506):strip([s*62,y,125],[s*62,y,165],15,14)
            a=np.linspace(-np.pi/2,np.pi/2,13)
            line(s,[(62+114*np.cos(t),460+46*np.sin(t),160) for t in a],11,15)
            note='左右の計器を囲む弓形の支え','二つの独立した調整部を表す'
        elif n=='14':
            for y in (373,419,465):
                line(s,[(95,y,110),(152,y,110),(152,y+19,110),(178,y+19,110)],11,26)
            note='3対の二段の折り返し','入力の上りと下りの差を段で示す'
        elif n=='LE2':
            line(s,[(137,466,-22),(137,551,-22),(198,551,-22),(198,451,-22)],14,22)
            strip([137*s,545,-77],[137*s,545,82],14,13)
            strip([137*s,545,82],[137*s,446,60],14,13)
            note='肩の門枠に四角い空きを残す','横断する門と左右のまとまりを見せる'
        elif n=='LR1':
            for dx in (-1,1):
                line(s,[(155,456,-24),(155,491,-24),(155+dx*48,548,-24)],17,22)
                strip([155*s,470,-22],[155*s,548,dx*101],15,17)
            note='二股管の上にV字の空き','肩の合流点に視線を集める'
        else:raise KeyError(n)
    return (np.vstack(pts).astype('f4'),*note)

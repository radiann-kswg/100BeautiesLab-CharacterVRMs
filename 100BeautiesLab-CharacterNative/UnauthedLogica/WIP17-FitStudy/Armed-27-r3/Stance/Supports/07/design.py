"""07 — maintain the six horizontal axes and leave the full 56 mm stroke clear.
Millimetres, glTF +Z forward. The rear hatch, marks and signal surfaces stay intact.
"""
TITLE=('固定梁から六つの受けを一列に出す','両端の受けを太く下げ、脚の外で踏ん張る')

PLATE,FRAME,STEEL,IVORY=0,1,2,3

def build(s,option):
    wide=option=='B'
    def wedge(bone,material,x,profile):
        # Section rows are Z, half-width, bottom, top, corner.
        pts=[]
        for z,w,b,t,c in profile:
            for a in (-1,1):
                pts.extend([(x+a*(w-c),b,z),(x+a*w,b+c,z),
                            (x+a*w,t-c,z),(x+a*(w-c),t,z)])
        s.hull(bone,material,pts)

    # The existing cross beam spans X +/-785, Z +/-238, Y 1046..1092.
    # New hardware directly below the sliding masses ends below Y 1079.
    s.box('chest',FRAME,(0,1049,280),(1564,41,110),8)
    s.box('chest',STEEL,(0,1028,286),(1528,15,71),4)
    for side,d in [('left',1),('right',-1)]:
        for i,position in enumerate((131,393,655)):
            x=d*position
            extend=(0,0,222)[i] if wide else 0
            end=523+extend
            drop=70 if wide and i==2 else 0
            lip=25 if drop else 0
            # A dark bearing block and a narrow steel bearing strip sit on
            # each white bracket. Leave air between neighbouring brackets.
            wedge('chest',IVORY,x,[(253,74,1002,1048,9),
                    (369,92+lip,971-drop*.36,1053,13),
                    (end-34,85+lip,954-drop,1044,15),
                    (end,70+lip,970-drop,1037,10)])
            wedge('chest',FRAME,x,[(332,58,1041,1061,5),
                                  (end-3,62,1023,1061,7),(end+22,46,1016,1047,7)])
            s.box('chest',STEEL,(x,1063,(335+end)*.5),(76,10,end-335),3)
            s.box('chest',PLATE,(x,993-drop*.62,end),(94+lip*2,30+lip,13),5)
            if i==2:
                # Small end cap on the outside wall, not on a moving shaft.
                zh=end-75
                yh=997-drop*.38
                s.pin('chest',FRAME,(d*(710+lip),yh,zh),(d*(753+lip),yh,zh),29,16)
                s.pin('chest',STEEL,(d*(751+lip),yh,zh),(d*(759+lip),yh,zh),17,12)
        if not wide:continue
        # Independent outboard guards; do not extend into the six sliding
        # lanes or over the nameplate on the side of the upper leg.
        s.box('chest',FRAME,(d*807,1054,139),(76,54,177),9)
        s.hull('chest',PLATE,[(d*x,y,z) for x in (823,891) for y,z in
            [(1092,76),(1180,-89),(1313,-184),(1287,130),(963,594),(929,543)]])
        s.hull('chest',IVORY,[(d*x,y,z) for x in (876,928) for y,z in
            [(1120,33),(1311,-190),(1327,-157),(1303,122),(998,478),(959,457)]])
        s.beam('chest',FRAME,(d*861,1107,176),(d*757,967,595),65,55,10)
        s.pin('chest',FRAME,(d*899,1171,183),(d*941,1171,183),54,16)
        s.pin('chest',STEEL,(d*937,1171,183),(d*947,1171,183),31,12)
        # A separated, planted mass on each side. The strut belongs to the
        # lower-leg rigid group, and the outrigger to the original foot.
        shin=side+'LowerLeg'
        foot=side+'Foot'
        s.box(shin,FRAME,(d*663,642,44),(166,96,94),12)
        s.beam(shin,STEEL,(d*714,646,53),(d*826,197,213),63,65,9)
        s.hull(shin,IVORY,[(d*x,y,z) for x,y in [(672,687),(766,679),(858,318),(776,286)]
                           for z in (18+(687-y)*.31,105+(687-y)*.31)])
        s.pin(shin,FRAME,(d*716,636,64),(d*792,636,64),40,16)
        s.pin(shin,PLATE,(d*785,636,64),(d*798,636,64),24,12)
        s.hull(foot,FRAME,[(d*x,y,z) for x,z in
                [(698,-279),(781,-268),(959,359),(915,506),(744,487),(698,278)] for y in (0,47)])
        s.hull(foot,IVORY,[(d*x,y,z) for x,y,z in
                [(706,42,-264),(756,42,-263),(942,42,379),(896,42,497),(730,42,451),
                 (707,143,-92),(767,144,-81),(822,214,176),(861,204,235),(896,96,401),(734,92,410)]])
        s.beam(foot,PLATE,(d*632,120,314),(d*825,111,330),54,75,7,axis=(0,1,0))

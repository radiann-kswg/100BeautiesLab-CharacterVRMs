"""Compare fixed jaw references and travelling tips. All original geometry remains."""
TITLE=('支点の外に上下の受けを開く','後ろへ引いた肩から二刃を外へ開く')
SHOTS=[(1,0,0),(1,90,0),(1,32,9),(20,32,9)]
PLATE,FRAME,STEEL,WHITE=0,1,2,3

def build(s,option):
    wide = option=='B'
    for d,knife in ((1,'leftKnife'),(-1,'rightKnife')):
        def wedge(bone,material,*sections):
            # Each transverse station is x, y, z, half-width, half-height, corner.
            points=[]
            for x,y,z,w,h,k in sections:
                for i in (-1,1):
                    for j in (-1,1):
                        points.append((d*(x+i*(w-k)),y+j*h,z))
                        points.append((d*(x+i*w),y+j*(h-k),z))
            s.hull(bone,material,points)

        def fixed(material,*sections):
            wedge('chest',material,*sections)

        # Retain the 5 vents below the shoulder. The outside bracket returns
        # behind the axle. The space in front stays open, including the 2° swing.
        fixed(FRAME,(489,1021,-109,89,39,9),(518,1015,155,92,36,12),
                    (565,974,242,99,33,11),(584,907,312,67,22,8))
        fixed(WHITE,(451,1030,-90,57,49,10),(489,1046,161,102,55,12),
                    (548,996,261,91,43,11),(566,921,339,55,29,9))
        fixed(FRAME,(553,862,-141,65,154,16),(600,798,-68,69,210,13),
                    (655,595,50,32,49,9))
        fixed(PLATE,(609,837,-146,37,90,11),(645,771,-62,39,147,10),
                    (666,619,31,28,45,7))
        upper=669 if wide else 594
        reach=661 if wide else 476
        fixed(FRAME,(603,970,201,61,42,9),(624,906,304,63,36,10),
                    (upper,864,reach-35,29,24,6))
        fixed(PLATE,(612,1004,201,61,34,9),(629,933,311,64,40,9),
                    (upper,866,reach,29,17,6))
        fixed(FRAME,(640,581,-37,52,30,11),(623,540,184,57,34,10),
                    (upper,566,reach-29,30,15,6))
        fixed(WHITE,(646,571,-10,43,34,9),(634,524,202,58,37,10),
                    (upper,550,reach,27,13,5))
        # The dark spine and pale edge meet inside the existing steel.
        # Their narrow sections leave the two original heat traces exposed.
        if not wide:
            wedge(knife,FRAME,(598,645,636,35,24,5),(611,660,796,37,42,9),
                              (692,722,1099,25,4,2))
            wedge(knife,STEEL,(609,724,743,36,73,7),(621,720,835,37,69,7),
                              (711,727,1148,19,3,1))
            wedge(knife,WHITE,(611,798,753,38,13,5),(635,795,860,41,12,5),
                              (699,738,1107,22,6,2))
        else:
            # One swept shoulder above the open bracket. Nothing passes behind
            # the hatch or across the twin gauges in the centre.
            fixed(FRAME,(729,1150,-361,34,48,11),(638,1073,-128,95,73,20),
                        (582,1022,183,91,45,13))
            fixed(WHITE,(759,1231,-404,29,26,7),(667,1166,-215,113,87,26),
                        (575,1075,124,139,83,19),(626,951,330,68,46,9))
            fixed(PLATE,(763,1163,-252,23,36,7),(745,1115,-131,47,69,13),
                        (696,1026,177,30,41,10))
            wedge(knife,FRAME,(596,636,641,34,21,6),(629,642,820,38,34,7),
                              (814,707,1211,22,4,2))
            wedge(knife,STEEL,(617,724,817,28,71,9),(639,722,906,36,67,7),
                              (828,713,1244,19,3,1))
            wedge(knife,WHITE,(609,802,753,38,14,6),(663,804,889,51,17,6),
                              (803,725,1199,24,5,2))
            wedge(knife,PLATE,(637,740,908,33,29,8),(695,753,972,48,25,7),
                              (815,721,1212,19,5,2))

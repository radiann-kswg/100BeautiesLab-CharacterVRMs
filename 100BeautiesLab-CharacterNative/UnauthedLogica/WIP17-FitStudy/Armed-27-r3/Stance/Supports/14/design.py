"""14: folded tips settle on three open, staggered shoes per side.
Coordinates are glTF millimetres, right-handed with +Z toward the front.
"""
TITLE=('肘と刃先に独立した受けを設ける','支点を残して前へ張り出す肩装甲')

# Rest axes, blade seat and pitch taken from the deployed bind geometry.
# The stepped seating surfaces open to the rear and upward during deployment.
SEATS=(
    (384,988,-134,639,-890,.54,-485,1128),
    (495,884,-222,525,-854,.59,-563,978),
    (606,780,-310,411,-818,.70,-610,817),
)
PLATE,FRAME,STEEL,ARMOR=0,1,2,3

def build(s,option):
    assert option in ('A','B')
    broad=option=='B'
    for sign in (1,-1):
        def hull(mat,points):
            s.hull('chest',mat,[(sign*x,y,z) for x,y,z in points])

        for x,y,z,h,t,k,ez,ey in SEATS:
            # Run the stay into the underside of the existing bearing, leaving
            # the exposed yellow end and the violet hinge sector unobstructed.
            hull(FRAME,[(x+u,v+dy,w) for v,w in ((y-42,z-3),(h-23,t+49))
                        for u,dy in ((-24,15),(24,15),(0,-24))])
            # The two support faces split immediately below the existing pivot.
            rim=[(z-3,y-60),(ez,ey-3),(ez+38,ey-67)]
            hull(STEEL,[(u,v,w) for u in (x-18,x+18) for w,v in rim])
            rim=[(t-12,h-3-12*k),(t+65,h-3+65*k),(t+45,h-59)]
            hull(PLATE if broad else ARMOR,[(u,v,w) for u in (x-43,x+43) for w,v in rim])
            if not broad:
                # Reinforce the junction without covering the bearing rim.
                s.beam('chest',ARMOR,(sign*x,y-56,z-7),(sign*x,y-85,z-103),68,56)

        if broad:
            # Splayed armour wrapping forward from the lateral hinge beam.
            # The open aft edge stays beyond the full sweep of the third blade.
            hull(ARMOR,[(548,743,-282),(618,752,-286),(733,866,152),
                        (920,912,166),(944,817,219),(826,705,451),
                        (725,634,497),(621,614,254),(536,657,-32)])
            hull(FRAME,[(590,738,-263),(682,586,289),(731,567,460),
                        (787,668,482),(851,723,354),(716,737,160)])
            hull(STEEL,[(800,871,134),(918,922,158),(958,817,224),
                        (862,766,345),(781,815,169),(848,761,303)])
            hull(PLATE,[(651,681,-216),(791,731,67),(808,741,60),
                        (758,715,112),(716,737,160)])

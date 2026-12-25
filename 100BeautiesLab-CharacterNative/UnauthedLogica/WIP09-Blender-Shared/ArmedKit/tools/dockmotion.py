# dockmotion.py: Codex's docking motion (WIP10/dock07.py), read from the source file and fitted to the new arms of 181
#   forearm: already level (15 deg down) at frame 1, so the 67 deg swing is dropped and only the 5 deg toe-in stays
#   rotor:   spins about the forearm's own axis (elbow -> muzzle) instead of the old hanging barrel's vertical axis
OLD_ARM='rotate(-u*67,"X")@rotate(-side*5*u,"Y")';NEW_ARM='rotate(-side*5*u,"Y")'
OLD_ROT='fore@tr((side*.355,0,.58),(side*.355,0,.58),rotate(side*120*ease(f,155,197),"Z"))'
NEW_ROT='fore@T(b)@Matrix.Rotation(math.radians(side*120*ease(f,155,197)),4,V((0,-.9659,-.2588)))@T(-b)'
def code(path,new=True):
    s=open(path,encoding='utf8').read();c=s[s.index('def tr(start'):s.index('study=base/')]
    if new:
        assert OLD_ARM in c and OLD_ROT in c,'dock07.py has changed: check the arm lines'
        c=c.replace(OLD_ARM,NEW_ARM).replace(OLD_ROT,NEW_ROT)
    return c

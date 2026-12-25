from quad import *
class U(Quad):
    def __init__(s): super().__init__('112',dict(dz=-51.6,S=(35.,35.),col=0.,N=(20.,20.),V={'window':12.,'rim':12.,'':22.},d=(18.,14.),tb=20.,yH=(81.,92.),bR=(166.,166.),bH=108.,pz=-5.,sa=.965,neckz=45.,HZ=606.,nape=106.,da=-5.,hy=-121.,hz=516.,zl=95.,px=133.,waist=((5.,92.),),ZZ=(383,473)))
    def regroup(s):          # the rim round the gate output is part of the shin panel: it sinks with the lines, not with the foot
        super().regroup()
        for e in s.q.values(): r=[b for b in e['foot'] if 'rim' in s.lab[b]];e['foot']=[b for b in e['foot'] if b not in r];e['dec']+=r

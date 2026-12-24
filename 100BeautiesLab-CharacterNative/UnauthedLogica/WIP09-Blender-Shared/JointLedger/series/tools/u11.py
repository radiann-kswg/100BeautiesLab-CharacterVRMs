from quad import *
L3=dict(LF=('Third',1,-1),LH=('left',1,1),RH=('right',-1,1))
class U(Quad):
    def __init__(s): super().__init__('11',dict(legs=L3,dz=12.,psi=dict(LF=0.,LH=60.,RH=60.),xm=dict(LF=0.,LH=51.4,RH=51.4),S=(72.,72.),col=50.,w=14.,N=(22.,22.),V=11.,sw=1,hiptrim=1,d=(0.,0.),tb=0.,yH=(66.,60.),th=(4.,4.),da=-7.,bR=(98.,98.),bH=108.,pz=3.,sa=1.,neckz=30.,HZ=626.,visor_r=50.,recw=66.,vx=50.,nape=60.,hy=-121.,hz=530.,zl=80.,px=133.,nx=(-74,-60,60,74),nsh=(-67,67),ZZ=(383,473)))
    def helmet(s):           # the head is an upturned cone: the hinge of the cheeks lies inside its narrowest place at that height
        P=s.pts(s.g['helmet'][0],'V2_helmet');z=s.c['HZ']+s.p['zh'];s.p['xH']=min(np.abs(P[(np.abs(P[:,2]-z)<9)&(np.abs(P[:,1]-y)<12)][:,0]).max() for y in(-40,-20,0,20,40))+2.5;print('head width',s.p['xH']);super().helmet()

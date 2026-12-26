"""Keep the bird and digitizer front hatches and the six-wheeler's top hatch."""
from source import *
def assign(ob,part,mid,v,mat):
    x,y,z=mid
    a=ob.get('assembly','Frame').split()
    if part=='Ceiling seal':return None,mat
    if a[0] in ('Fold','Wheel','Wing','Sleeve'):
        side='left' if a[1]=='1' else 'right'
        key={'Fold':'Tip' if a[-1]=='1' else 'Blade','Wheel':'Wheel','Wing':'Wing','Sleeve':'Recoil'}[a[0]]
        return side+key+('' if unit=='14' and key=='Wheel' else a[2]),mat
    if a[0]=='Hatch':return 'Hatch',mat
    if unit=='14' and part in ('Tyre','Wheel','Wheel rim') and y>140:return ('left' if x>0 else 'right')+'Wheel',mat
    return 'chest',mat
def install(plaque,box,pin,tube):
    for side,i in sides:
        x,y,z={'05':(275,-56,1051),'06':(675,-598,635),'14':(239,-350,891)}[unit]
        plaque(i,(i*x,y,z-9),rot(Z,i*90),'Hatch' if unit=='14' else 'chest')
        if unit=='06':
            box('chest','Lift base',(i*181,131,815),(9,40,350),'Frame',1)
            box('Slide','Lift',(i*170,131,815),(9,34,352),'Steel',1)
            box('Tray','Lift riser',(i*159,131,805),(9,28,338),'Frame',1)
            # Original lid bearing and a bored hinge receive the existing rear shaft.

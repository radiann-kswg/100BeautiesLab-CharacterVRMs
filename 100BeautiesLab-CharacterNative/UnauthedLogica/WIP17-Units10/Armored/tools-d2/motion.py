from source import *

def motions():
    frames=[min(f,206-f) for f in range(1,206)]
    tray={('HatchGuide','translation'):[-Y*.116*smooth(f,1,16) for f in frames],
          ('Hatch','rotation'):[rot(X,-90*smooth(f,16,44)) for f in frames]}
    dock={}
    for i,h in [(-1,'R'),(1,'L')]:
        dock['Door'+h,'translation']=[Y*.069*smooth(f,1,12)+i*X*.199*smooth(f,12,34)
                                    for f in [min(t,146-t) for t in range(1,146)]]
    for j,key in enumerate(('SlideA','SlideB','Tray'),1):
        tray[key,'translation']=[-Y*(.552*j/3*smooth(f,44,88)) for f in frames]
        dock['Guest'+key,'translation']=[Y*(.534*j/3*smooth(min(f,146-f),34,64)) for f in range(1,146)]
    cycle={}
    if unit=='LE2':
        cycle['Shutter','translation']=[Z*.082*(smooth(f,41,56)-smooth(f,81,95)) for f in range(1,97)]
        cycle['Blade','rotation']=[rot(X,-59*(smooth(f,56,69)-smooth(f,69,83))) for f in range(1,97)]
    elif unit=='LR1':
        for h,j in forks.values():
            angle=(1 if h=='L' else -1)*(17 if j<0 else -18)
            cycle[fork(h,j),'rotation']=[rot(Y,angle*(smooth(f,27,49)-smooth(f,66,93))) for f in range(1,97)]
    else:
        # Lighting only. Keep a time sampler for players that require a bone clip.
        cycle['chest','translation']=[O]*96
    return [('CoreTray',205,tray),('ArmsCycle',96,cycle),('GuestDock',145,dock)]
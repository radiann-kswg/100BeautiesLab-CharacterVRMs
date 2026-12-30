lat('Gorget',[(47.5,-16),(48,-13),(43,-9),(35,3),(28,16),(27,25)],U,n=48,be=.8)
lat('Gorget piping',[(47.8,-15.8),(48.7,-14.8),(48.4,-13),(46,-13)],L,n=48,ring=True,be=.3)
lat('Helmet',[(22,21.5),(28,25),(33,30),(37,37),(39.7,46),(40.4,56),(40.3,66),(38.7,78),(34,89),(28,98),(20,105),(11,110),(.1,113)],A,n=56,xy=(.94,1.08))
for m,z0,z1,r,w in [(U,53,72,41.4,85),(B,56,69,41.95,62),(E,60,64.4,42.35,48)]:
    rows=[[polar(270+w*i/20,r1,z) for i in range(-20,21)] for r1,z in [(r-3,z0),(r-.9,z0),(r,z0+.9),(r,z1-.9),(r-.9,z1),(r-3,z1)]]
    vs,fs=grid(rows,False,True)
    for j in [0,40]: fs.append(tuple(range(j,len(vs),41)))
    mesh('Visor',[(x*.96,y*1.10,z) for x,y,z in vs],fs,m,.16,True)
for j in [-1,1]:
    lat('Ear pivot',[(12,0),(13,3),(12,6),(9,8),(6,9)],S,(j*36,3,60),24,.65,V((j,0,0)))
    rod('Boss',(j*44,3,60),(j*46,3,60),5,U)
points=[(-43,76,1.4),(-37,90,3.6),(-26,103,4.5),(-13,112,5.4),(0,115,5.7),(16,111.5,5.1),(30,101,4.6),(41,85,3.8),(45,66,3.1),(43,43,1.5)]
rows=[]
for i,(y,z,r) in enumerate(points):
    t=V((0,*points[min(len(points)-1,i+1)][:2]))-V((0,*points[max(0,i-1)][:2]))
    n=t.normalized().cross(X)
    rows.append([V((r*cos(j*pi/8),y,z))+n*(r*sin(j*pi/8)) for j in range(16)])
mesh('Crest',*grid(rows,True,False,True),U,0,True)
rod('Pin',(0,0,115),(0,0,129),3,S)
ball('Finial',(0,0,129),6.05,G)

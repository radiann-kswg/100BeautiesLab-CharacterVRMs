"""Low-profile milled guard flutes and split bearing collars in true spherical coordinates (mm)."""
from math import radians, cos, sin, pi
def finish_leaf(n,t,j,r,kind):
    az=radians(-60*j)
    batches={}
    def world(u,v,z):
        a=az+radians(v)
        angle=radians(u)
        rr=r+z
        return (rr*sin(angle)*cos(a),rr*sin(angle)*sin(a),-rr*cos(angle))
    def emboss(mat,vertices,faces):
        verts,polys=batches.setdefault(mat,([],[]))
        start=len(verts)
        verts.extend(vertices)
        polys.extend(tuple(start+i for i in f) for f in faces)
    def band(mat,rows,z0=.01,z1=.22):
        vs=[];fs=[]
        for i,(u,a,b) in enumerate(rows):
            assert a<b
            vs.extend((world(u,a,z0),world(u,b,z0),world(u,b,z1),world(u,a,z1)))
            if i:
                ix=4*(i-1)
                fs.extend((ix+h,ix+(h+1)%4,ix+(h+1)%4+4,ix+h+4) for h in range(4))
        fs.extend([(0,3,2,1),tuple(range(len(vs)-4,len(vs)))])
        emboss(mat,vs,fs)
    def hexagon(mat,u,v,rad,low,high):
        verts=[world(u+dr*cos(a)/3,v+dr*sin(a)/(3*sin(radians(u))),z) for z,dr in [(low,rad),(high,rad*.91)] for a in [2*pi*h/6 for h in range(6)]]
        fs=[tuple(reversed(range(6))),tuple(range(6,12))]+[(i,(i+1)%6,(i+1)%6+6,i+6) for i in range(6)]
        emboss(mat,verts,fs)
    if kind=='guard':
        # Twin ribs follow the tapered tip. Two stepped countersinks and a lock index.
        for side in [-1,1]:
            def flute(mat,rows,lo,hi):
                band(mat,[(u,min(side*a,side*b),max(side*a,side*b)) for u,a,b in rows],lo,hi)
            flute(M,[(9,.4,3),(12,6,11),(15,11,15),(18,14,17),(21,15,18),(24,16,19),(27,17,20),(29,17,20),(29.8,18,19)],.03,.19)
            hexagon(N,31,side*22,3.35,.02,.23)
            hexagon(G,31,side*22,1.96,.24,.34)
        band(N,[(20,-1,1),(22,-4,4),(24,-4,4),(26,-4,4),(28,-4,4),(30,-4,4),(31,-2,2)],.02,.19)
        band(E if j%3 else G,[(22,-.5,.5),(24,-1.45,1.45),(26,-1.45,1.45),(28,-1.45,1.45),(29,-.5,.5)],.205,.33)
    elif kind in ('upper','lower'):
        # Split collars never bridge the sliding panel gaps.
        above=kind=='upper'
        def row(mat,values,lo=.01,hi=.22):
            band(mat,[(90+(a if above else -a),b,c) for a,b,c in values],lo,hi)
        # Two independent strips per side; curvatures are sampled at sub-facet intervals.
        for side in (-1,1):
            def detail(mat,values,lo=.01,hi=.22):
                row(mat,[(a,min(b*side,c*side),max(b*side,c*side)) for a,b,c in values],lo,hi)
            detail(M,[(2,4.8,6),(4,5.6,7),(6,6.5,8),(8,6.8,8.4),(10,6.5,8),(12,5.5,7),(14,3.6,5.2),(15,1,4),(15.5,.3,2)],.02,.22)
            detail(M,[(1.4,10,11),(3,10.6,12),(5,11.1,12.2),(6,11.3,12.5),(7,11.5,12.5),(8,11.5,12.5),(10,11.1,12.2),(12,10.5,11.6),(14,9.7,10.8),(16,8,9),(17,7,8)],.03,.22)
            for shift0 in [14,17,20]:
                detail(N,[(2.1,shift0,shift0+.55),(3.4,shift0,shift0+1.05),(5.8,shift0,shift0+1.05),(6.6,shift0+.3,shift0+.8)])
        row(N,[(1,-2.5,2.5),(3,-2.6,2.6),(5,-2.8,2.8),(7,-2.8,2.8),(9,-2.7,2.7),(11,-1.6,1.6),(11.7,-.6,.6)])
        row(E if above else G,[(2,-.7,.7),(4,-.85,.85),(6,-.85,.85),(8,-.6,.6),(9,-.2,.2)],.235,.35)
        for v in [-19,19]:
            hexagon(M,90+(13 if above else -13),v,4.7,.04,.24)
            hexagon(N,90+(13 if above else -13),v,2.7,.25,.36)
    for mat,(verts,faces) in batches.items():
        shell(n+' milling '+mat,mat,verts,faces,t)


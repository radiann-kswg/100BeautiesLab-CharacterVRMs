"""Two rigid shell halves, pad-supported runners. All lengths in mm, Z up."""
import math
import numpy as np

ORIGIN = np.array([0., 0., 174.7])
R_OUT, R_IN, PORT = 174.68, 174., 9.5
N = 18                 # strokes plus one fixed bearing per side
Z0, STEP, HALF = 4., .30, 3.
START, ATTACH = 7.45, 41.5
ANGLE = {'4030':22., '4052':-23., '4060':90.}
THROW = {'4030':252., '4052':272., '4060':320.}
NORMAL_END = 68
def smooth(x):
    x = min(1.,max(0.,x))
    return x*x*(3.-2.*x)
def phase(f):
    """Return the inner test's time, and fraction open. F1/F205 closed."""
    u = max(0., 88.-f, f-118.)
    return min(87.,87.*u/NORMAL_END), 1.-smooth((u-NORMAL_END)/(87.-NORMAL_END))
def frame(k, s=1):
    a = math.radians(ANGLE[k]); x,y = s*math.cos(a),s*math.sin(a)
    return np.array([[x,-y,0],[y,x,0],[0,0,1.]])
def plates(i):
    end = 30.+.55*i if i<N else 45.2
    return np.array([end-START,2*HALF,STEP]),np.array([(end+START)*.5,0.,Z0+(i+.5)*STEP])
def runners(k,openness=0.):
    out=[]
    for s in (-1,1):
        A=frame(k,s)
        for i in range(N+1):
            d,c=plates(i)
            c[0]+=THROW[k]*openness*i/N
            out.append((f'ShellRail/{s}/{i:02}',d,A@c,A,'steel' if i%2 else 'mist','box'))
    return out
def half_mesh():
    """Closed solid with annular drain, integral shoe and meridian joint.
    Equirectangular sectors share their edges, including the welded shoe."""
    points=[]; faces=[]; groups=[]
    def point(x,y,z):
        points.append((x,y,z))
        return len(points)-1
    def tri(a,b,c,slot):
        faces.append((a,b,c));groups.append(slot)
    def quad(a,b,c,d,slot,rev=False):
        if rev:b,d=d,b
        tri(a,b,c,slot);tri(a,c,d,slot)
    rows=[]
    M=64
    for j,R in enumerate((R_OUT,R_IN)):
        # One ring exactly lands on either side of the raised runner seat.
        co=[math.asin(r/R) for r in [PORT,ATTACH,44.5]]
        angles=[*np.linspace(co[0],co[1],6,endpoint=False),co[1],
                *np.linspace(co[2],math.pi,88,endpoint=False)]
        ring=[]
        for a in angles:
            u,z=R*math.sin(a),ORIGIN[2]-R*math.cos(a)
            ring.append([point(0. if i in (0,M) else u*math.cos(b),u*math.sin(b),z)
                         for i,b in enumerate(np.linspace(-math.pi/2,math.pi/2,M+1))])
        tip=point(0.,0.,ORIGIN[2]+R)
        for v,(low,high) in enumerate(zip(ring,ring[1:])):
            for i in range(M):
                if j and v==6 and i in (31,32):continue
                # Increasing latitude then longitude gives inward winding here.
                mat=1 if j else (2 if (v in (0,1,6,47,48,49,88) or i in (0,63)) else (3 if v in (50,89) else 0))
                quad(low[i],high[i],high[i+1],low[i+1],mat,not j)
        for i in range(M):
            if j:tri(ring[-1][i+1],ring[-1][i],tip,1)
            else:tri(ring[-1][i],ring[-1][i+1],tip,2)
        rows.append(ring+[[tip]*(M+1)])
    o,h=rows
    for i in range(M):quad(o[0][i],o[0][i+1],h[0][i+1],h[0][i],2,True)
    for v in range(len(o)-1):
        for i in (0,M):
            quad(o[v][i],h[v][i],h[v+1][i],o[v+1][i],2,i==0)
    ids=[h[6][31],h[7][31],h[7][32],h[7][33],h[6][33],h[6][32]]
    top=[point(*points[w][:2],Z0+STEP*N) for w in ids]
    for i in range(len(ids)):
        a=(i+1)%len(ids)
        quad(ids[i],ids[a],top[a],top[i],4)
    quad(top[0],top[1],top[2],top[5],4);quad(top[5],top[2],top[3],top[4],4)
    return np.array(points),np.array(faces,dtype=np.int32),np.array(groups)
def shell(k, f=1):
    """world-space triangle meshes. Keys +1 and -1 are opposed shells."""
    v,faces,groups=half_mesh()
    return {s:((v+np.array([THROW[k]*phase(f)[1],0.,0.]))@frame(k,s).T,faces,groups) for s in (-1,1)}


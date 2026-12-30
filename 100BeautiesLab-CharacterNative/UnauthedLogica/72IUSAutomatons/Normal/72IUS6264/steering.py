"""Counter-phase steering, positive toward +X, dimensions in mm."""
from math import sqrt, radians, degrees, atan2, cos, sin
from mathutils import Matrix,Vector
CORNERS=(45,135,225,315)
HALF=134/sqrt(2)
TRACK=HALF-16
def signs(a):
    return (1 if a in (45,315) else -1, 1 if a in (45,135) else -1)
def pivot(a):
    j,k=signs(a)
    return Vector((j*TRACK,k*HALF,26))
def yaw(a,angle):
    j,k=signs(a)
    t=radians(abs(angle))
    side=1 if angle>=0 else -1
    return -k*side*atan2(HALF*sin(t),HALF*cos(t)+(1-j*side)*TRACK*sin(t))
def steer(a,angle):
    if not angle: return Matrix.Identity(4)
    p=pivot(a)
    return Matrix.Translation(p)@Matrix.Rotation(yaw(a,angle),4,'Z')@Matrix.Translation(-p)
# Forward steering domain ends when the inner wheels become transverse.
LOCK=90
def command(f):
    def ramp(t):
        u=max(0,min(1,t/20))
        return u*u*(3-2*u)
    return LOCK*(ramp(f-90)-ramp(f-114)-ramp(f-138)+ramp(f-162))
def source(f):
    if f<89 or f>183: return min(f,272-f)
    if f<=90 or 134<=f<=138 or f>=182: return 88
    if f<=134: return min(f,224-f,110)
    return min(f,320-f,158)

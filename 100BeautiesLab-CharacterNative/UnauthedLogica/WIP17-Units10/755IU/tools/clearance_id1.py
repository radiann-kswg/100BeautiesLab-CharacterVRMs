"""ID1 pilot. Dimensions in mm, in carrier coordinates."""
from factory import *


def split_link(name, a, p, b, h, length, guide, radius, mat):
    # The two bars sit on opposite cheeks of the joint. Use the same
    # transverse axis on both sides and let only the centre pin span the gap.
    poses = [[], []]
    for k in range(88):
        start, end = a.at(k, p), b.at(k, h)
        delta = end - start
        assert 0 < delta.length < 2*length, (name, k, delta.length)
        side = guide - delta * (guide.dot(delta) / delta.length_squared)
        assert side.length > .01
        elbow = (start + end)/2 + side.normalized()*sqrt(length**2 - delta.length_squared/4)
        normal = delta.cross(side).normalized()
        for row, (u, v) in zip(poses, ((start, elbow), (elbow, end))):
            axis = (v-u).normalized()
            rotation = M((normal, axis.cross(normal), axis)).transposed().to_quaternion()
            row.append(tr(u, rotation))
    for j in range(2):
        c = Carrier(name+str(j), parent=a.key, poses=poses[j])
        offset = X*((1 if j else -1)*(radius+1.05))
        # The smaller knuckles sit on opposite sides of the rod.
        c.pin('link', offset+Z*length/2, radius, length-2.66*radius, mat)
        for z in (0, length):
            # The first elbow ear includes a turned boss into the second.
            if not j and z:
                c.lathe('clevis', Z*z+offset, [
                    (-radius, radius*1.34), (.86*radius, radius*1.34),
                    (radius, radius*1.18), (radius, radius*.6),
                    (2*offset.length, radius*.6)], D, X, 16)
            else:
                c.pin('clevis', Z*z+offset, radius*1.35, 2*radius, D, X, 16)
        c.ring('ferrule', offset+Z*(length*.32), radius+.7, 1.1, 2.4, A, Z, 16)


def fan(pet, lower, heading):
    # Move the hinged end out first. Leave the closed and open poses intact.
    start = pet.at(0) - lower.at(0)
    finish = pet.at(87) - lower.at(87)
    rotation = pet.frames[-1].to_quaternion()
    for i in range(88):
        u = smooth(i+1, 34, 70)
        delta = start.lerp(finish, u)
        # Stagger the inner pair to leave room between the two legs.
        radial = polar(heading)
        inner = abs(radial.x) > .8 and radial.x*lower.at(i).x < 0
        delta += radial * ((3 if inner else 10) * 4*u*(1-u))
        pet.frames[i] = tr(lower.at(i) + delta, I.slerp(rotation, u))


def shin(lower, s):
    # Recess for the innermost runner above, and the ankle below.
    lower.lathe('carrier', O, [(-17,10),(-17,19),(-15,22),(7,22),(9,20),
                (9,11),(20,11),(21,10),(21,9.6),(-16,9.6)], D, loop=True)
    for d in (-1,1):
        # Cut back the inside around the outer runner and narrow the root
        # between the two adjacent rocker paths.
        lower.lathe('inner leaf', O, [
            (-13,2,4,d*21,0),(-5,3,7,d*23,0),(9,3,8,d*27,0),
            (17,2,9,d*34,0),(34,2,13,d*36,0),(48,2,15,d*37,0),
            (60,2,13,d*37,0),(69,1,2,d*36,0)], A, N=20)
    lower.ring('seal', -Z*14, 23, 4, 4, B)


def slide(side, k, upper, lower):
    plans = []
    for i in range(88):
        l, r = upper.at(i), lower.at(i)
        v = r-l
        # Keep the lower rim 12 mm above the hinge, even when nested.
        pitch = (v.length-12-43-17)/3
        assert 0 <= pitch < 43, (side, i, pitch)
        plans.append(tr(l+v.normalized()*(38.5+k*pitch), Z.rotation_difference(v)))
    sleeve = Carrier(side+'Slide'+str(k), poses=plans, parent=upper.key)
    r = 26-4*k
    sleeve.ring('runner', O, r, 2.5, 43, A if k<2 else D)
    sleeve.ring('shoulder', Z*18, r+1, 2.7, 6, D)
    if not k:
        sleeve.lathe('thigh', O, [(-21,26),(-16,30),(9,31),(18,30),
                                  (21,27),(20,26),(-19,25.5)], A, loop=True)
    if k==2:
        for i in range(6):
            sleeve.ring('boot', Z*(i*6.5-17), 19, 2.5, 4, D)


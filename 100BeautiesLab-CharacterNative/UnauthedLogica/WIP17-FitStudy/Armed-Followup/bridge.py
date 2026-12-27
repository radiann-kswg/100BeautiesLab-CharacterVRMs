"""Reconstruct LD1 bridge centre lines at subframes. All dimensions in mm."""
from pathlib import Path
import json, sys, shutil
import numpy as np
from scipy.spatial.transform import Rotation
here = Path(__file__).resolve().parent
bf = here.parent/'LD1-fold/BearingFit'
sys.path.insert(0,str(bf))
from kinematics import File, Scene, digest, unit, m, up

base = bf/'755IU-LD1/755IU-LD1-Armored-WIP.vrm'
assert digest(base)=='8d54d4964c3092f351ec11646660c492c53a30095a1e7887fdca3e1a1d6246ef'
dest = here/'755IU-LD1'
dest.mkdir(exist_ok=True)
length = 104.
def dot(a,b): return (a*b).sum(-1,keepdims=True)
def perpendicular(x,z): return unit(x-dot(x,z)*z)
def vec(a,b):
    return (a[:,:3,:3]@b[...,None])[...,0]
def norm(a): return np.linalg.norm(a,axis=-1,keepdims=True)


def solve(s,side):
    # BearingFit changed the Fold links and rotor only. The other 145 source keys agree.
    sign = 1 if side=='L' else -1
    t = s.ts
    belt = s.S['Belt'+side]
    def local(a):
        return vec(belt.transpose(0,2,1),a-belt[:,:3,3])*[sign,1,sign]
    def world(a):
        return vec(belt,a*[sign,1,sign])+belt[:,:3,3]
    bars = [s.S['Bridge'+side+str(i)] for i in range(6)]
    pts = [b[:,:3,3].copy() for b in bars]
    tip = bars[-1][::s.N,:3,3]+length*bars[-1][::s.N,:3,2]
    pts.append(np.array([np.interp(t,np.arange(1,146),v) for v in tip.T]).T)
    pts[0] = world(np.array([10.,553.,49.]))
    if s.clip=='ToGatling':
        # Leave through the open side of the pocket, turning away from the rear lip.
        lo, hi = 59, 66
        ix = (t>=lo)&(t<=hi)
        a = local(pts[0])[ix]
        u = local(pts[1])[ix]-a
        angles = np.arctan2(u[:,2],u[:,0])
        theta = np.interp(t[ix],[lo,hi],[angles[0],angles[-1]-2*np.pi])
        dy = np.interp(t[ix],[lo,61,64,hi],[u[0,1],0.,-3.,u[-1,1]])
        r = np.sqrt(length**2-dy**2)
        j = np.stack([r*np.cos(theta),dy,r*np.sin(theta)],1)
        e = local(pts[2])[ix]-a
        z = unit(j)
        e *= (1.-np.interp(t[ix],[60.5,61.35,61.85,62.4],[0,.31,.22,0]))[:,None]
        h = dot(e,e)/208
        # Keep the second joint away from the belt bearing.
        horizontal = unit(np.cross(np.array([0.,1.,0.]),z))
        vertical = np.cross(z,horizontal)
        alpha = np.arctan2(dot(e,vertical),dot(e,horizontal)).ravel()
        angle = np.interp(t[ix],[lo,61,62.5,64,hi],
                          [alpha[0],-.55,-1.65,alpha[-1]-2*np.pi,alpha[-1]-2*np.pi])
        y = np.cos(angle[:,None])*horizontal+np.sin(angle[:,None])*vertical
        end = z*h+y*np.sqrt(np.maximum(0,dot(e,e)-h*h))
        mask = local(pts[1])
        mask[ix] = a+j
        pts[1] = world(mask)
        mask = local(pts[2])
        mask[ix] = a+end
        pts[2] = world(mask)
    def offset(i, keys, delta):
        shape = np.interp(t, keys, [0,1,1,0])
        pts[i] = world(local(pts[i])+shape[:,None]*delta)
    if s.clip=='ToGatling' and side=='L':
        offset(3,[48.8,49.45,53,54], [0,-21,0])
        offset(4,[48.8,49.45,52,54], [0,-9,0])
        pts[3][:,2] -= np.interp(t,[80,81.5,83],[0,9,0])
        pts[4][:,2] -= np.interp(t,[80,81.5,83],[0,6,0])
    elif s.clip=='ToTwin' and side=='L':
        offset(1,[85,86.3,86.75,87.3], [-9,-6,0])
        offset(5,[50,51,52,53], [-8,6,0])
        offset(3,[129,130,130.6,131], [0,-5,0])
        for j in (2,3,4):
            pts[j][:,1] += np.interp(t,[92,92.5,93,93.5,93.8,94.3,95],[0,-1,0,5,7,2,0])
        pts[2][:,1] += np.interp(t,[92.75,93.17,93.4,93.65,93.95],[0,4.6,5.6,5.8,0])
        w = np.interp(t,[92,92.45,92.55,93],[0,1,1,0])[:,None]
        d = pts[2]-pts[4]
        pts[4] -= unit(d)*(207.85-norm(d))*w
    elif s.clip=='ToTwin':
        offset(5,[49,50,51,52], [-7,10,0])
        offset(3,[128,129,130,131], [0,-7,-14])
    if s.clip=='ToGatling' and side=='L':
        offset(3,[49,50,52,53.5], [0,-4,0])
        offset(5,[49.5,50.5,52,53], [0,-6,0])
        offset(1,[49,50,52,54], [0,8,0])
    elif s.clip=='ToTwin':
        def level(i,frames,target):
            v = local(pts[i])
            w = np.interp(t,frames,[0,1,1,0])
            v[:,1] += (553+target-v[:,1])*w
            pts[i] = world(v)
        level(1,[127,129,131.8,133],14)
        level(2,[128,129.5,131.6,133],-5 if side=='R' else 6)
        level(3,[128,129,131.6,133],-7 if side=='R' else -4)
        level(4,[128,129.5,131.6,133],-5 if side=='R' else -9)
        level(5,[128,129,131.6,133],-14)
        level(6,[128,129.5,131.6,133],-10)
        if side=='R':
            offset(5,[126.5,127,127.7,128.5], [10,0,0])
            a,b,c = [local(pts[j]) for j in (2,3,4)]
            weight = np.interp(t,[128,128.65,132,133.3],[0,1,1,0])
            a[:,1] += weight*(np.interp(t,[129,131,132],[-6,6,7])+553-a[:,1])
            c[:,0] += weight*(a[:,0]-c[:,0])
            c[:,1] += weight*(np.interp(t,[129,131],[-8,-13])+553-c[:,1])
            c[:,2] += weight*(a[:,2]+np.interp(t,[129,130,131,132],[55,32,0,-20])-c[:,2])
            b[:,1] += weight*(np.interp(t,[129,130,131,132],[-11,-10,-5,-5])+553-b[:,1])
            w2 = np.interp(t,[127.9,128.55,132.25,133.5],[0,1,1,0])[:,None]
            c[:,0] += w2[:,0]*np.interp(t,[129,130,131,132,133],[0,0,.45,1.2,.3])
            b = b*(1-w2)+((a+c)/2+[103,3,0])*w2
            pts[2],pts[3],pts[4] = world(a),world(b),world(c)
        else:
            offset(5,[128.1,129.15,129.65,130.5],[14,2,4])
        # F126–135 only. Once separated, fold the free end below the third link.
        q4,q5,q6 = [local(pts[j]) for j in (4,5,6)]
        if side=='R':
            q4[:,1] += np.interp(t,[128,128.4,128.8],[0,10,0])
            pts[4] = world(q4)
            w = np.interp(t,[128.3,129.3,132.9,133.9],[0,1,1,0])
            q5[:,1] += w*(539-q5[:,1])
            q6[:,1] += w*(537-q6[:,1])
        q5 = q4 + length*unit(q5-q4)
        q6 = q5 + length*unit(q6-q5)
        ix = (t>=126)&(t<=135)
        pts[5][ix],pts[6][ix] = world(q5)[ix],world(q6)[ix]
    out = {}
    for i in range(0,6,2):
        a,b,c = pts[i:i+3]
        axis = unit(c-a)
        mid = .5*(a+c)
        d = norm(c-a)*.5
        assert d.max()<length
        radial = perpendicular(b-mid,axis)
        b = mid+radial*np.sqrt(length**2-d*d)
        pin = unit(np.cross(axis,radial))
        for j,x,y in ((i,a,b),(i+1,b,c)):
            z = unit(y-x)
            out['Bridge'+side+str(j)] = x,z,pin
    return out


def animate(model,clip,N):
    s = Scene(clip,N)
    data = {**solve(s,'L'),**solve(s,'R')}
    for side in 'LR':
        for i in range(1,6):
            k = side+str(i)
            p,z,_ = data['Bridge'+k]
            # Coaxial swivels follow the original roll guide around the corrected bar.
            pin = perpendicular(s.S['Clevis'+k][:,:3,0],z)
            data['Clevis'+k] = p,z,pin
    for a,b in [('L1','L2'),('R1','R2'),('L3','L4'),('R3','R4'),('L5','R5')]:
        p,z,g = data['Clevis'+a]
        v,w,h = data['Clevis'+b]
        cross = np.cross(z,w)
        active = norm(cross).ravel()>1.e-5
        if a=='L5' and clip=='ToTwin':
            active &= s.ts<=120
        pin = np.where(active[:,None],unit(cross),g)
        signs = np.where(dot(pin[:-1],pin[1:])<0,-1,1)
        first = 1 if pin[0]@g[0]>=0 else -1
        pin *= np.vstack([[[first]], first*np.cumprod(signs,axis=0)])
        mate = np.where(active[:,None],pin,h)
        flips = np.where(dot(mate[:-1],mate[1:])<0,-1,1)
        mate[1:] *= np.cumprod(flips,axis=0)
        # At rest the two final bars are coaxial. Establish their shared pin
        # direction gradually before the bend, keeping both endpoints fixed.
        if a=='L5':
            start = s.ts<=36
            assert norm(z[start]+w[start]).max()<1.e-5
            goal = perpendicular(pin[np.flatnonzero(~start)[0]], z[start])
            initial = pin[start]
            angle = np.arctan2(dot(z[start],np.cross(initial,goal)),dot(initial,goal))
            t = np.clip((s.ts[start,None]-30.)/6.,0.,1.)
            roll = angle*t*t*(3.-2.*t)
            pin[start] = initial*np.cos(roll)+np.cross(z[start],initial)*np.sin(roll)
            mate[start] = pin[start]
        data['Clevis'+a] = p,z,pin
        data['Clevis'+b] = v,w,mate
    anim = next(a for a in model.doc['animations'] if a['name']==clip)
    sam = {(c['target']['node'],c['target']['path']):anim['samplers'][c['sampler']] for c in anim['channels']}
    key = 'twin' if clip=='ToTwin' else 'gatling'
    path = next(base.parent.glob('*-'+key+'.json'))
    js = json.loads(path.read_bytes())
    track = {(x['bone'],x['rotation']):x for x in js['tracks']}
    # Use extra samples near sharp reversals. Retain each 24 fps key.
    indices = np.arange(len(s.ts))
    keep = (indices%max(1,N//32)==0)
    for lo,hi in [(36,37),(48,54),(58,67),(80,83),(85,95),(118,123),(125,135)]:
        keep |= (s.ts>=lo)&(s.ts<=hi)
    times = model.put((s.ts[keep]-1)/24,bounds=True)
    root = np.linalg.inv(s.W[m.lut['hips']])
    for k,(p,z,x) in data.items():
        i = model.lut[k]
        assert up[i]==m.lut['hips']
        b = np.stack([x,np.cross(z,x),z],axis=2)
        r = Rotation.from_matrix(root[:,:3,:3]@b).as_quat()
        r[1:] *= np.cumprod(np.where(dot(r[1:],r[:-1])<0,-1,1),axis=0)
        v = (vec(root,p)+root[:,:3,3])*.001
        for prop,arr,sign in [('rotation',r,[1,-1,-1,1]),('translation',v,[-1,1,1])]:
            sam[i,prop].update(input=times,output=model.put(arr[keep]))
            u = track[k,prop=='rotation']
            arr = arr[::N].astype('f')*sign
            old = np.reshape(u['data'],arr.shape)
            if prop=='rotation': arr = np.where(dot(arr,old)<0,-arr,arr)
            if np.max(abs(arr-old))>1e-6:
                u['data'] = arr.round(9).ravel().tolist()
    (dest/path.name).write_text(json.dumps(js,separators=(',',':')),encoding='utf8')


if __name__=='__main__':
    q = File(base)
    for k in ['tray','cycle','lights']:
        src = next(base.parent.glob('*-'+k+'.json'))
        shutil.copyfile(src,dest/src.name)
    for clip in ['ToGatling','ToTwin']:
        animate(q,clip,int(sys.argv[1]))
    # Draw in the rim of the left shin cap only. Preserve its corner bevel.
    nd = next(n for n in q.nodes if n['name']=='ShinL Ivory')
    pr = q.doc['meshes'][nd['mesh']]['primitives'][0]
    a = pr['attributes']
    v = q.get(a['POSITION']).astype(float)*1000
    mask = (v[:,1]>500)&(v[:,2]<-60)
    v[mask,2] += 7.5
    f = q.get(pr['indices']).reshape(-1,3)
    ns = q.get(a['NORMAL'])
    touched = mask[f].any(1)&(~mask[f]).any(1)
    ids = f[touched]
    new = unit(np.cross(v[ids[:,1]]-v[ids[:,0]],v[ids[:,2]]-v[ids[:,0]]))
    ns[ids] = new[:,None,:]
    a.update(POSITION=q.put(v*.001,bounds=True),NORMAL=q.put(ns))
    q.write(dest/base.name)
    print(digest(dest/base.name))

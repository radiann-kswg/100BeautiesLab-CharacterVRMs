"""Unbuilt crown profiles only. Same glTF reference as CoreRoll/contacts.py."""
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from contacts import C, R, unit, xyz, original, np, ConvexHull, dest

units = ('82', '93', '225', '280')


def profile(doc):
    theta = np.arange(0.,360.,.5)
    axis = np.deg2rad(theta)
    dirs = np.stack((np.sin(axis),-np.cos(axis)))
    limit = min(v[2] for v in doc['A'])
    cap = np.abs(theta-180) <= 180-limit
    base = np.array([r[3:5] for r in doc['base']])
    base = base[ConvexHull(base).vertices]
    for key in ('base','A','B'):
        data = base if key=='base' else np.vstack((base,np.array([r[3:5] for r in doc[key]])))
        height = (data @ dirs).max(axis=0)
        print(key, 'full turn / cap / top (mm)', np.round([np.ptp(height), np.ptp(height[cap]), height[360]],2))


def candidate(n):
    m, poses, parts = unit(n)
    position = {name: xyz(v, poses[0, j]) - C for name,j,v,_ in parts}
    owner = {name: m.nodes[m.joints[j]]['name'] for name,j,_,_ in parts}
    mesh = 'V2_octagon helmet ' if n == '225' else 'V2_helmet '
    # The limits refer to this particular VRM, not a shared opening.
    stamp = np.vstack([position['LTI_' + mesh + suffix] for suffix in 'AB'])
    x_margin = np.abs(stamp[:, 0]).max() + 3
    front = stamp[:, 2].max() + 3
    rear = stamp[:, 2].min() - 3
    half = min(position[mesh+'B'][:, 0].max(), -position[mesh+'A'][:, 0].min())
    degrees = int(np.floor(np.rad2deg(np.arcsin(half / R))))
    doors = {owner[name]: name for name in position if name.startswith('Armour back shell ')}
    P, labels = original(parts, poses)
    assert np.linalg.norm(P, axis=1).max() < R
    ids = ConvexHull(P).vertices
    source = json.loads((dest / (n+'.json')).read_bytes())['normal']
    doc = dict(source=source, center_mm=C.tolist(),
               coordinates='glTF F1 relative to center, x=sin theta, y=-cos theta, axis +Z. '
                           'Add A or B to base separately. Point targets only. Never join across rows, bones or the central seam.',
               fields=['sourceMesh','bone','theta_deg_or_null','x_mm','y_mm','z_mm'],
               base=[[labels[i],owner[labels[i]],None,*P[i].round(7)] for i in ids])
    for option in 'AB':
        rows = doc[option] = []
        for row in ([0] if option=='A' else [10, -10]):
            for angle in range(180-degrees, 181+degrees):
                if angle == 180:
                    continue  # keep the two helmet halves separate
                theta = np.deg2rad(angle)
                # Full bypass of the projected print boxes, then ease back
                # over 20 mm. Reserve room for segment crossings and rounding.
                x_bound = abs(np.sin(theta)) * np.sqrt(R**2 - max(abs(front), abs(rear),10)**2)
                f = np.clip((x_bound - x_margin - 4) / 20, 0, 1)
                ramp = 1 - f*f*(3-2*f)
                z = row + ramp * (max(front-row, 0) if row>=0 else min(rear-row, 0))
                radius = np.sqrt((R-1e-6)**2 - z*z)
                x,y = radius*np.sin(theta), -radius*np.cos(theta)
                assert abs(x)>x_margin or z>=front-1e-6 or z<=rear+1e-6
                if row >= 0:
                    name = mesh + ('B' if x>0 else 'A')
                else:
                    # On 82 B is the upper telescoping panel. On the other
                    # units B is the narrow central door and A is outboard.
                    side = 'L' if x>0 else 'R'
                    mid = doors['Door B ' + side]
                    name = mid if n=='82' or abs(x)<=abs(position[mid][:,0]).max() else doors['Door A ' + side]
                rows.append([name,owner[name],angle,*np.round([x,y,z],7)])
        assert np.linalg.norm(np.array([r[3:] for r in rows]), axis=1).max() <= R
    (here / (n+'.json')).write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    print(n, degrees, [(key,len(doc[key])) for key in ('base','A','B')], flush=True)
    profile(doc)


if __name__ == '__main__':
    for n in units:
        candidate(n)

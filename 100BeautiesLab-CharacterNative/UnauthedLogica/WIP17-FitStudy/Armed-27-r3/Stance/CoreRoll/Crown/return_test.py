"""Endpoint-only return test using the real bind-to-F88 transforms and GPU depth."""
import json
import sys
from pathlib import Path
from collections import defaultdict

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from crown import unit, units, np, C, xyz
import fit
from fit import Capture, repo, ctx, views, zbuffer, errors, span, size


def test(n):
    doc = json.loads((here/(n+'.json')).read_bytes())
    m, t, parts = unit(n)
    p = {name:(j,xyz(v,t[87,j])) for name,j,v,_ in parts}
    capture = Capture(repo/doc['source']['source'],False)
    # Center the full 620 mm body. The default 181 view clips 82's
    # hypothetical rigid crown above 690 mm.
    fit.origin = np.array([0.,310.,0.])
    depth = zbuffer(capture,t[87])
    for item in (capture.raw,capture.skin,capture.ib):
        item.release()
    top = max(v[:,1].max() for _,v in p.values())
    result = dict(sourceSHA256=doc['source']['sha256'],gpu=ctx.info['GL_RENDERER'],
                  frame=88,top_mm=round(float(top),3),origin_mm=fit.origin.tolist(),
                  angles_deg=views,mm_per_pixel=span/size,
                  limits='Points only. Translation into owner F88 bounding box, not a swept clearance or interior-volume test.')
    for k in 'AB':
        groups = defaultdict(list)
        for nm,g,angle,x,y,z in doc[k]:
            groups[nm].append([angle,x,y,z])
        out = result[k] = {'pieces': {}}
        direct, parked = [], []
        for name, rows in groups.items():
            j,mesh = p[name]
            transform = t[87,j] @ np.linalg.inv(t[0,j])
            pts = xyz((np.array(rows)[:,1:]+C)/1000, transform)
            low,high = mesh.min(0),mesh.max(0)
            # Lower bound on the additional translation if the edge returns
            # wholly inside its own part's F88 bounding box, no rotation.
            lim0,lim1 = low-pts.min(0),high-pts.max(0)
            fits = bool(np.all(lim0<=lim1))
            minimum = np.clip(np.zeros(3),lim0,lim1)
            # One rigid resting translation per part. Inset by 10 mm at
            # the sides if space permits, accounting for the curved corners.
            margin = np.minimum((lim1-lim0)*.5, [10.,24.,8.])
            shift = np.clip(np.zeros(3),lim0+margin,lim1-margin)
            home = pts+shift
            direct.extend(pts)
            parked.extend(home)
            out['pieces'][name] = dict(bone=m.nodes[m.joints[j]]['name'],
                ownerBox_mm=np.round([low,high],4).tolist(),
                minTranslation_mm=round(float(np.linalg.norm(minimum)),3) if fits else None,
                excess_mm=np.round(np.maximum(0,lim0-lim1),3).tolist(),
                translationF88_mm=shift.round(4).tolist(),
                F88_theta_xyz_mm=[[r[0],*v.round(5)] for r,v in zip(rows,home)])
        for typ, points in [('direct',direct),('parked',parked)]:
            v = np.array(points)
            assert np.linalg.norm(v-fit.origin,axis=1).max() < span/2
            e = errors(depth,v)
            out[typ]=dict(points=len(v),rays=len(views)*len(v),highest_mm=round(float(v[:,1].max()),4),
                          outside_silhouette=int(e[:,0].sum()),
                          unoccluded_within_silhouette=int(e[:,1].sum()-e[:,0].sum()),
                          outside_by_view=e[:,0].astype(int).tolist())
        print(n,k,'overhead',round(out['direct']['highest_mm']-top,2),
              [(key,obj['minTranslation_mm'],obj['excess_mm']) for key,obj in out['pieces'].items()],
              'out',out['direct']['outside_silhouette'],out['parked']['outside_silhouette'],
              'exposed',out['parked']['unoccluded_within_silhouette'],flush=True)
    (here/(n+'-F88.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    for n in units:
        test(n)

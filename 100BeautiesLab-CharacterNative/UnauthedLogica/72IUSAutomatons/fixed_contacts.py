"""Compare the fixed contacts against source inspections, measure changed pairs on VRM surfaces."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_rig import *
from mathutils.bvhtree import BVHTree
out={}
for num in HEIGHT:
    for armed in (False,True):
        d,model,path,src=info(num,armed)
        v=js(d/'vrm-check.json');old=js(src.parent/'inspection.json')
        assert v['source']==sha(src) and v['files'][path.name]==sha(path)
        if armed:
            candidate=ROOT.parent/'WIP17-FitStudy/72IUS-Dock-r01'/old['candidate']
            assert sha(candidate)==old['candidateSHA256']
            ref=js(candidate.parent/'check.json')
            def canonical(p):return ' / '.join(sorted(p.split(' / ')))
            original={canonical(k):x for k,x in ref['fixed'].items() if 'Core.F1.' not in k}
            v['fixed']={canonical(k):x for k,x in v['fixed'].items()}
        else:original=old.get('fixed',{**old.get('static_mounts',{}),**old.get('internal_fixed_overlaps',{}),**old.get('internal_fixed_containment',{})})
        lost=sorted(set(original)-set(v['fixed']))
        added=sorted(set(v['fixed'])-set(original))
        row=out[model]=dict(before=len(original),after=len(v['fixed']),added=added,missingSampleUpperMm={})
        if not armed:
            sup=js(src.parent/'supports.json')
            assert sup['blend_sha256']==v['source']
            row['supportUpperBoundMm']=sup['max_sampled_upper_mm']+2*v['maxVertexErrorMm']
            row['supportFrames']=sup['frames'];row['supportLinks']=sup['links']
        if not lost:continue
        rig=Rig(num,armed)
        def geom(key):
            m=rig.skin[0,rig.joints[key]];pts=[];tri=[];offset=0
            for p,n,f,_,_ in rig.geom[key]:
                pts.extend(((p@m[:3,:3].T+m[:3,3])*1000@AX).tolist())
                tri.extend((f+offset).tolist());offset+=len(p)
            return pts,BVHTree.FromPolygons(pts,tri,all_triangles=True)
        for pair in lost:
            a,b=pair.split(' / ')
            if not armed:assert rig.joints[a]==rig.joints[b]
            x,xt=geom(a);y,yt=geom(b)
            row['missingSampleUpperMm'][pair]=min(min(yt.find_nearest(p)[3] for p in x),min(xt.find_nearest(p)[3] for p in y))
        print(model,len(lost),max(row['missingSampleUpperMm'].values()),flush=True)
dump(ROOT/'fixed-contacts.json',out,True)

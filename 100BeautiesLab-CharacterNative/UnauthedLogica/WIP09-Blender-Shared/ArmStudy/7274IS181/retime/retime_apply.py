# retime translation-only bones of CoreDeploy: new(f)=baked(a0+(b0-a0)*clip((f-a)/(b-a))) for 1..88, mirrored for 205..118
import bpy,sys,json,re,numpy as np
src,win,out=sys.argv[1:4]
bpy.ops.wm.open_mainfile(filepath=src);a=bpy.data.actions['CoreDeploy']
W={n:tuple(w) for k,w in json.load(open(win))['W'].items() for n in k.split(',')}
fcs=[fc for l in a.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
by={}
for fc in fcs:
    m=re.match(r'pose\.bones\["(.+?)"\]\.location',fc.data_path)
    if m: by.setdefault(m.group(1),{})[fc.array_index]=fc
ch=0
for n,(na,nb) in W.items():
    c=by[n];L=np.stack([[c[k].evaluate(f) for f in range(1,89)] for k in range(3)],1)
    mv=np.where(np.abs(np.diff(L,axis=0)).max(1)>1e-7)[0];a0,b0=int(mv[0])+1,int(mv[-1])+2
    if (a0,b0)==(na,nb): continue
    f=np.arange(1,89);u=np.clip((f-na)/(nb-na),0,1);s=a0+u*(b0-a0)-1
    N=np.stack([np.interp(s,np.arange(88),L[:,k]) for k in range(3)],1)
    full=np.zeros((205,3));full[:88]=N;full[204:116:-1]=N;full[88:117]=N[-1]
    for k in range(3):
        kp=c[k].keyframe_points;assert len(kp)==205
        for i,p in enumerate(kp): p.co[1]=full[i,k];p.handle_left[1]=full[i,k];p.handle_right[1]=full[i,k]
        c[k].update()
    ch+=1
print('retimed bones',ch)
bpy.ops.wm.save_as_mainfile(filepath=out,copy=True,compress=True)

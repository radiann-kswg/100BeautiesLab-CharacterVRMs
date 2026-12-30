"""Compare the original Unity captures in memory. No image outputs."""
from compare import W,np,json,sha
from PIL import Image

def check(run,k):
    def shot(frame):
        return run/(k+'-'+frame+'.png')
    pairs=[('000','804'),('266','538'),('281','523'),('296','508'),('299-core','505-core'),('300-core','504-core'),('334','470')]
    match={a+'/'+b:sha(shot(a))==sha(shot(b)) for a,b in pairs}
    with Image.open(shot('299-core')) as f,Image.open(shot('300-core')) as g:
        a,b=np.asarray(f)[:,:,:3],np.asarray(g)[:,:,:3]
        assert a.shape==b.shape==(1260,1680,3)
        assert np.array_equal(a[0,0],b[0,0])
        y,x=np.nonzero(np.any(a!=a[0,0],axis=2))
        # The centre window contains the ball with only sky around it.
        cx=840
        ix=(abs(x-cx)<280)
        top,bottom=int(y[ix].min()),int(y[ix].max())
        rect=np.s_[max(0,top-10):bottom+11,cx-280:cx+280]
        x,y=a[rect],b[rect]
        diff=np.abs(x.astype('i2')-y).max(2)
        assert (diff>0).sum()==np.any(a!=b,axis=2).sum()
        masks=[]
        boxes=[]
        for rgb in [x,y]:
            m=np.any(rgb!=a[0,0],axis=2)
            iy,ix=np.nonzero(m)
            boxes.append([int(ix.min()),int(iy.min()),int(ix.max()),int(iy.max())])
            masks.append(m)
        use=masks[0]|masks[1]
        return dict(reversed_png_equal=match,region=[cx-280,top-10,cx+280,bottom+11],
            local_boxes=boxes,ball_pixels=int(use.sum()),mask_xor=int((masks[0]^masks[1]).sum()),
            pixels_changed=int((diff>0).sum()),max_rgb_change=int(diff.max()),
            pixels_over_16=int((diff>16).sum()),mean_max_rgb_change=float(diff[use].mean()))

if __name__=='__main__':
    root=W/'72TS-Unity-r13'
    print(json.dumps({run:{k:check(root/run,k) for k in ('4030','4052')} for run in ('full','smooth')},indent=2))

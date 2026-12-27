from supports import *
# Three reversible combinations. Avoid changing the launch contact patch.
def localized(ctx,n,src,protected,skip):
    m,P,who=geometry(n,src[0]['phi'])
    Q=down(np.arange(0,360,.5),np.r_[-88:89:4,0,1,-1,5,-5])
    H,I=sample(ctx,P,Q)
    d=Q[:,1]>-np.cos(np.deg2rad(skip))
    if n=='273' and protected:d&=(np.abs(Q[:,2])>.35)
    good=np.zeros(len(P),bool)
    good[I[d]]=True
    good&=P[:,1]>P[:,1].min()+.01
    if n=='273' and protected:good &= np.abs(P[:,2])>45
    Q=Q[d];H=H[d];I=I[d]
    score=np.array([any(key in m.parts[who[k]]['name'].lower() for key in ['connector','pin0','cap','bed','cell','visor']) for k in I])
    vals=[]
    for h in src:
        fit=sample(ctx,values(h),Q)[0]
        pts=[]
        for step in range(120):
            delta=(H-fit)*good[I]*(1.+score*1.)
            j=I[np.argmax(delta)]
            if delta.max()<.002:break
            pts.append(j)
            fit=np.maximum(fit,Q@P[j])
        vals.append(dict(h,sourceSha=m.sha,id=h['id']+('_3' if protected else '_4'),extra=[poly(P[pts])],budget=120+len(pts)))
    return vals
if __name__=='__main__':
    src=units();pool=[];ctx=moderngl.create_standalone_context(require=430)
    for n in ('273','11','280','30','27'):
        inputs=[src[n+'_'+tag] for tag in 'AB']
        pool+=localized(ctx,n,inputs,True,27)
        if n in ('273','11','280'):pool+=localized(ctx,n,inputs,False,46)
    save(RUN/'Edges/hulls.json',dict(hulls=pool))
    ctx.release()

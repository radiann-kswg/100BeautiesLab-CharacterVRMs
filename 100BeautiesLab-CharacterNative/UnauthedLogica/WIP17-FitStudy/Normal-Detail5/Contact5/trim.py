"""30. Keep profile 305, test two coverage angles for auxiliary contacts."""
from edges import localized
from supports import *
if __name__=='__main__':
    ctx=moderngl.create_standalone_context(require=430)
    refs=[units()['30_'+tag] for tag in 'AB']
    variants=[*localized(ctx,'30',refs,True,27),*localized(ctx,'30',refs,False,46)]
    save(RUN/'Trim/hulls.json',dict(hulls=[dict(h,specified=True,forwardCode=305,reverseCode=305) for h in variants]))
    ctx.release()

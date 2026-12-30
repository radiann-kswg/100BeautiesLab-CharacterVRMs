from carrier import *

def build(k,out):
    updated=False
    if k=='4060':
        ball=ar.carrier(k) # palette and serial atlas only
    else:
        filename=f'72TS{k}-SeatRelease.glb'
        ball=W/'72TS-ArmorCore-r11'/k/'ball.glb'
        source=W/'72TS-NormalVRM-r11'/k/filename
        if ball.exists() and not source.exists() and (ball.parent/'study.json').exists():
            # Stage a private seat from the exact same fitting procedure used by the main editor.
            sys.path.insert(0,str(W/'72TS-NormalVRM-r11'))
            import export
            tmp=out/'contact'/k
            tmp.mkdir(parents=True)
            export.make_seat(k,ball,tmp,False)
            source=tmp/filename
        updated=ball.exists() and source.exists()
        if updated:
            assert h.read(source.parent/f'{k}-seat.json')['ball']==h.sha(ball)
            assert h.read(ball.parent/'study.json')['ball']==h.sha(ball)
        if not updated:
            source=W/'72TS-Review-r10'/filename
            ball=W/'72TS-ArmorCore-r10'/k/('ball.glb' if k=='4030' else 'rolling/CoreDeploy.glb')
    S=Scene(k,ball)
    armor(S)
    if k=='4060':
        import ramp
        ramp.door(S)
    else:
        side_doors(S)
        seat(S,source)
    dest=out/k
    g=dest/'dock.glb'
    save(g,S.finish())
    info=vrm(k,g,dest/f'72TS{k}-Armored-WIP.vrm')
    info.update(glb=h.sha(g),inputs=S.inputs,ballSource=str(ball.relative_to(W)).replace(chr(92),'/'),
                stage='proxy' if k=='4060' else ('r11' if updated else 'r10'))
    print(k,info,flush=True)
    dump(dest/'build.json',info)
if __name__=='__main__':
    for k in sys.argv[2:]:build(k,Path(sys.argv[1]))

"""Document otherwise viable gates for failed geometry, without delivering a failed model."""
from verify import *
from routes import evaluate,sweep
from sections_fixed import render
def test(n):
    if n=='30':
        folder=CACHE/n/'caps'
    elif n=='11':
        evaluate(n)
        folder=CACHE/n/'through'
        a=source(n)
        mods={}
        for s in 'LR':
            for key in ['Rail door post '+s, 'Armour core frame '+('B G006' if s=='L' else 'A G005')]:
                q,tool=sweep(a,'Shoe hinge arm '+s+' 383',key)
                mods[key]=q
        build(a,mods,folder)
    else:folder=CACHE/n/read(HERE/(n+'-stress.json')).get('label','shoes')
    render(n)
    validate(n,folder,diagnostic=True)
    contacts(n,folder,diagnostic=True)
    for f in ('fit','verify','walls','gpu','contacts','engagement','views'):
        record=read(folder/f'{n}-{f}.json')
        log(HERE/'Trials'/f'{n}-{f}.json',record)
if __name__=='__main__':test(sys.argv[1])

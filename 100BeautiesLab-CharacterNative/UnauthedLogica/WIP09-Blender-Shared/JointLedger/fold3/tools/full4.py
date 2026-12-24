# full.py + the parts that were floating: carrier rides the back plate, the chest centre pieces wait on the frame and slide out when the breast comes back.
exec(open('bl/jnt/full.py').read());q=json.load(open(os.environ.get('FQ','bl/jnt/fq4.json')))['q'];TK=json.loads(os.environ.get('TK','[77,83,83,87]'))
_X0,_P0=full(q,1);_Q0={b:(np.linalg.inv(_P0['frame'])@_X0[b]@np.linalg.inv(Xc[88][b]))[:3,3]*[0,1,1] for b in('Guide013','Guide014')};_full=full
def full(q,f):
    X,P=_full(q,f);o=X['chest'].copy();X['chest']=P['back']@Xc[88]['chest'];X['Carrier0']=X['chest']@np.linalg.inv(o)@X['Carrier0']
    u=1-pr(TK[0],TK[1],f);v=1-pr(TK[2],TK[3],f);dc=_Q0['Guide014'];df=_Q0['Guide013']-dc
    X['Guide014']=P['frame']@T(dc*u)@Xc[88]['Guide014'];X['Guide013']=P['frame']@T(dc*u+df*v)@Xc[88]['Guide013'];return X,P

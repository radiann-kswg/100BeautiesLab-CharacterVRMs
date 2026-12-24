# cr.py <unit> <frame> [n] [thr]: clashes at one frame that standing does not have (armour and members apart)
import sys,importlib;sys.path[:0]=['bl','bl/bi'];from model import *
u,f=sys.argv[1],int(sys.argv[2]);n=int(sys.argv[3]) if len(sys.argv)>3 else 40;th=float(sys.argv[4]) if len(sys.argv)>4 else 1.
m=importlib.import_module('u'+u).U();m.members();m.cm();nm=lambda b:m.lab.get(b.rstrip('#'),b.rstrip('#'))[:18]+('#' if b[-1]=='#' else '')
B=m.hits(m.D(88),.3);h={k:v for k,v in m.hits(m.D(f),th).items() if v>B.get(k,0)+1.}
for t,sel in(('ARMOUR',lambda k:'#' not in k[0]+k[1]),('MEMBERS',lambda k:'#' in k[0]+k[1])):
    q=sorted(((round(v,1),nm(a),nm(b)) for (a,b),v in h.items() if sel((a,b))),reverse=True);print(t,len(q),round(sum(x[0] for x in q)));print('\n'.join('  %5.1f %-19s %s'%x for x in q[:n]))

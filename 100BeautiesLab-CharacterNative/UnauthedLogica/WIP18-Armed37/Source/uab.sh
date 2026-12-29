for d in ua ub uc; do bash unityd.sh $d > $d.txt 2>&1; echo "$d $(grep -c 'error mm 0.000' $d.txt) ok, $(grep -c ERR $d.txt) err, $(grep RESULT $d.txt)"; done
/c/Users/s-chi/AppData/Local/Programs/Python/Python312/python.exe - <<'P'
import glob,os,numpy as np
from PIL import Image
W=[]
for f in sorted(glob.glob("u[abc]-result/*o-Armored-*.png")):
    g=f.replace("o-Armored","-Armored"); a,b=(np.asarray(Image.open(x).convert("RGB")).astype(int) for x in (f,g)); d=abs(a-b).max(2); W.append((int((d>24).sum()),int(d.max()),os.path.basename(g)))
W.sort(reverse=True); print(len(W),"pairs"); [print(*w) for w in W[:12]]
P

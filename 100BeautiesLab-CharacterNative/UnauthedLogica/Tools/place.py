# 最新の VRM・動き・Blender 原本を <系列>/<Normal|Armed>/<機番>/ へ並べる。元の WIP は残す。
import shutil,hashlib,json,glob,os
N='100BeautiesLab-CharacterNative/UnauthedLogica/'; A='Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/'
F=N+'WIP17-FitStudy/'; U=N+'WIP17-Units10/'
old='00 05 06 07 11 14 20 27 30 112 273'.split()
r2='20 280 112 30 27'.split()  # 直した版（交差0、URP の再生も合格）ができた機番
sel='00 07 14 124 82 89 189 225 06 LE2 LR1 ID1'.split()  # 作者がラフを選んで作り直した版。VRM・動き・原本が Stance/Selected/ に揃っている
r3='00 05 06 07 11 82 89 93 189 225 273 181 381 182 382 LE2 LR1 LR3'.split()  # 軸や合図の部品を足した版。原本は Armed-27-r3/Blender/ にある
units=[(f'7274IS{n}',n) for n in old+'181 182 381 382 82 89 93 124 189 225 280'.split()]+[(f'755IU-{n}',n) for n in 'LD1 LE2 LR1 LR3 ID1'.split()]
sha=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest()
rows=[]
def at(root,u,form): return f"{root}{'7274Automatons' if u.startswith('7274') else '755IUAutomatons'}/{form}/{u}/"
def put(src,dst):
    assert os.path.getsize(src)>2000 or not src.endswith(('.vrm','.blend')),src
    os.makedirs(os.path.dirname(dst),exist_ok=True); shutil.copyfile(src,dst); h=sha(dst); assert h==sha(src)
    rows.append({'file':dst,'source':src,'sha256':h})
for u,n in units:
    if n in old or n=='181': d=N+f'WIP16/series16/{u}/'
    elif n in('182','382'): d=F+f'Lukka-A/Models/{u}/'
    elif n=='381': d=F+f'Pilot-381/{u}/'
    elif u.startswith('755'): d=U+f'755IU/{n}/'
    else: d=F+f'Normal-7B/Models/{u}/'
    put(d+f'{u}-WIP.vrm',at(A,u,'Normal')+f'{u}-WIP.vrm'); put(d+f'{u}-motion.json',at(A,u,'Normal')+f'{u}-motion.json')
    b=N+f'WIP09-Blender-Shared/JointLedger/series/{n}/{u}-jointed.blend' if n in old else d+f'{u}-jointed.blend'
    put(b,at(N,u,'Normal')+f'{u}-jointed.blend')
    mine=n in('00','07','11','82','89','189'); a=f'{u}-Armored'
    d=(U+'Armored/' if mine else F+'Armed-27/Models/')+u+'/'
    if n in r2: d=F+f'Armed-27-r2/{u}/'
    base=d
    if n in r3: base=glob.glob(F+f'Armed-27-r3/Blender/*/{u}/')[0].replace('\\','/'); d=glob.glob(F+f'Armed-27-r3/*/{u}/')[0].replace('\\','/')
    if n in sel: base=d=F+f'Armed-27-r3/Stance/Selected/{u}/'
    put(d+f'{a}-WIP.vrm',at(A,u,'Armed')+f'{a}-WIP.vrm')
    for j in sorted(glob.glob(d+a+'-*.json')): j=j.replace('\\','/'); put(j,at(A,u,'Armed')+os.path.basename(j))
    if n not in r2+r3+sel and (n in('181','182','381','382') or u.startswith('755')):  # 直した版は、足した部品まで1つの原本に入っている
        b=(U+f'755IU/Armored/{n}/' if u.startswith('755') else U+f'Armored/{u}/')+f'{a}-jointed.blend'
        s=json.load(open(base+'service.json'))['study']; assert sha(b)==s['hash'],('base blend',u)
        put(b,at(N,u,'Armed')+f'{a}-jointed.blend'); put(F+f'Armed-Detail/Fit/{n}/{n}-service.blend',at(N,u,'Armed')+f'{a}-fittings.blend')
    else: put(base+f'{a}-jointed.blend',at(N,u,'Armed')+f'{a}-jointed.blend')
json.dump(rows,open(N+'models.json','w',encoding='utf-8',newline='\n'),ensure_ascii=False,indent=1)
print(len(units),'units',len(rows),'files',round(sum(os.path.getsize(r['file']) for r in rows)/1e6),'MB')

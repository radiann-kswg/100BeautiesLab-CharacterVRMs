from common5 import *
from shutil import copyfile
proj=ROOT/'.cache/pr8-core35/Project'
assert not (proj/'Temp/UnityLockfile').exists()
dest=proj/'Assets/ParentTrial'
stage=proj.parent/'ParentResults'
dest.mkdir(exist_ok=True)
stage.mkdir(exist_ok=True)
trial=OUT
models=trial/'Models'
p=path('280',models)
assert digest(p)==read(trial/'check-280.json')['vrm']==read(trial/'support-280.json')['trial']
assert digest(p).startswith('0f76dc874272')
copyfile(p,dest/p.name)
for k in ['balance','motion']:
    j=p.with_name('7274IS280-'+k+'.json')
    copyfile(j,stage/j.name)
s=(OUT/'DetailPlay.cs').read_text(encoding='utf-8')
changes=[
('DetailPlay','FusedPlay'),('Detail5.Play','Fused.Play'),('DetailResults','ParentResults'),
('Assets/DetailTrial/','Assets/ParentTrial/'),('7274IS11-WIP.vrm','7274IS280-WIP.vrm'),
('for(int i=0;i<ids.Length;i++)models.Add(new Instance(i,models.Count));','models.Add(new Instance(4,0));'),
('                if(f==0 || f==3 || f==5 || f==9)Photograph(models[2],f,"-Slide");',''),
('report.screens==69&&report.results.Count==5','report.screens==13&&report.results.Count==1')]
for a,b in changes:
    assert a in s,a
    s=s.replace(a,b)
(proj/'Assets/FusedPlay.cs').write_text(s,encoding='utf-8')
print('280 ready')
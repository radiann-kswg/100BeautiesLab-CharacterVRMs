import json,re,subprocess,os
from concurrent.futures import ThreadPoolExecutor
T=json.load(open('project/tokens.json',encoding='utf8'));v=lambda x:re.sub(r'^\{(.+)\}$',r'var(--\1)',x)
c="@font-face{font-family:'Penchant Manufacture';src:url(../../fonts/PenchantManufacture-zero-numeral.otf)}"
for k,t in enumerate(T['color']['themes']):
    c+=('%s[data-theme="%s"]{'%(':root,' if k==0 else '',t['id']))+''.join('--%s:%s;'%(x['name'],v(x['value'][t['id']])) for x in T['color']['tokens'] if t['id'] in x['value'])+'}'
c+=':root{'+''.join('--font-%s:%s;'%i for i in T['type']['families'].items())+''.join('--%s:%s;'%(x['name'],x['value']) for f in('radius','spacing') for x in T[f]['tokens'])+'}'
J=[]
for n,h in(('Cover',300),('SeriesContrast',580),('DetailZones',330),('Nameplate',300),('Lights',270),('Units',1100),('Motions',900),('Silhouettes',900)):
    s=open('project/components/%s/preview.html'%n,encoding='utf8').read().replace('<style>','<style>'+c+'</style><style>',1).replace('<html lang','<html data-theme="us7274" lang').replace('loading="lazy"','')
    p='project/components/%s/_t.html'%n;open(p,'w',encoding='utf8').write(s);J.append((n,h,os.path.abspath(p)))
E="C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
def go(j): subprocess.run([E,'--headless','--disable-gpu','--user-data-dir='+os.path.abspath('edge-'+j[0]),'--virtual-time-budget=4000','--window-size=960,%d'%j[1],'--screenshot='+os.path.abspath('v-%s.png'%j[0]),'file:///'+j[2].replace('\\','/')],capture_output=True,timeout=60);os.remove(j[2])
list(ThreadPoolExecutor(3).map(go,J))
from PIL import Image
I=[Image.open('v-%s.png'%n).convert('RGB') for n,_,_ in J];W=Image.new('RGB',(960*2,1700),'white');y=[0,0]
for k,i in enumerate(I): col=1 if k in(4,5) else 0 if k<6 else 0;W.paste(i,(960*col,y[col]));y[col]+=i.height+10
W.save('views.png')

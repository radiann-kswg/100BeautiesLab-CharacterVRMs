// Local consistency test for the saved viewer, without a Unity editor.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const root=__dirname,read=f=>fs.readFileSync(path.join(root,f),'utf8');
const html=read('index.html'),elements={},nav=[];
function element(value=''){return {value, textContent:'', setAttribute(k,v){this[k]=v}, appendChild(v){nav.push(v)},
 set innerHTML(v){this.raw=v;const m=v.match(/<option value="([^"]+)" selected/)||v.match(/<option value="([^"]+)"/);if(m)this.value=m[1]},get innerHTML(){return this.raw}}}
for (const id of [...html.matchAll(/id="([^"]+)"/g)].map(m=>m[1]).concat('dot0','dot1')) elements[id]=element(({dir:'1',mu:'0.50',hull:'A',time:'120'})[id]);
const document={getElementById:id=>elements[id], createElement:()=>element(), querySelector:()=>element(), querySelectorAll:()=>nav};
function check(){
 assert.equal(nav.length,5);
 let count=0;
 for(const id of ids){
  select(id);
  assert.ok(fs.existsSync(path.join(root,el('vrm').href)));
  for(const f of unit[id].shots){el('all').value=f;gallery();
    for(const m of el('photos').innerHTML.matchAll(/src="([^"]+)"/g)){assert.ok(fs.existsSync(path.join(root,m[1])),m[1])}
  }
  for(const mu of ['0.45','0.50','0.55']){
    el('mu').value=mu;table();assert.ok(!/NaN|undefined/.test(el('matrix').innerHTML));
    assert.equal(el('matrix').innerHTML.split('<tr ').length,7);
  }
  for(const hull of ['A','B'])for(const d of [1,-1]){
    el('hull').value=hull;el('dir').value=d;chart();
    assert.ok(!/NaN|undefined/.test(el('plot').innerHTML+el('desc').textContent+el('metrics').innerHTML));
    for(let i=0;i<=120;i++){el('time').value=i;frame();
      for(let j of [0,1])for(let k of ['cx','cy'])assert.ok(Number.isFinite(el('dot'+j)[k]));
      count++;
    }
  }
 }
 console.log('Checked '+count+' trajectory samples, both directions, three friction settings and all pictures.');
}
vm.runInNewContext(read('comparison.js')+'\n'+html.split('<script>')[1].split('</script>')[0]+'\n('+check.toString()+')()',{assert,document,nav,clearInterval,setInterval,console,fs,path,root});
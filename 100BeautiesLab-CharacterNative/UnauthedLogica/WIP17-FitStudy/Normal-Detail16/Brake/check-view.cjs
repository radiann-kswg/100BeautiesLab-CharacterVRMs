// Exercise all selectors without requesting any remote assets.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const path = require('node:path');
const src = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const js = src.split('<script>')[1].split('</script>')[0];
const nodes = {};
for(const [,id] of src.matchAll(/id="([^"]+)"/g))nodes[id]={
  value:'',innerHTML:'',options:[],add(option){this.options.push(option.value)},
  insertAdjacentHTML(_,html){this.innerHTML+=html}
};
const get=id=>nodes[id];
const ctx=vm.createContext({document:{getElementById:get},Option:class{constructor(label,value){this.value=value}}});
get('subject').value='189/-1';
get('rate').value='240';
get('hull').value='Current';
get('tick').value='160';
vm.runInContext(js,ctx);
assert.equal(nodes.unit.options.length,16);
for(const id of nodes.unit.options){
  nodes.unit.value=id;nodes.unit.onchange();
  const targets=Array.from((nodes.model.innerHTML+nodes.images.innerHTML).matchAll(/href="([^"]+)"/g),m=>m[1]);
  assert.equal(targets.length,5);
  for(const rel of targets)assert.ok(fs.existsSync(path.resolve(__dirname,rel)),rel);
}
let pairs=0;
for(const subject of ['189/-1','06/-1','06/1']){
  for(const rate of ['180','240','300','360','420','480','540','200','400','500','220','320','440','600','260','280','340','380','460','520']){
    for(const hull of ['Current','Alt']){
      nodes.subject.value=subject;nodes.rate.value=rate;nodes.hull.value=hull;
      for(const tick of [0,45,100,160]){
        nodes.tick.value=String(tick);nodes.tick.oninput();
        assert.equal(nodes.seconds.textContent,(tick/20).toFixed(2));
        assert.equal((nodes.plot.innerHTML.match(/<polyline/g)||[]).length,2);
        assert.equal((nodes.metrics.innerHTML.match(/<tr>/g)||[]).length,2);
        assert.doesNotMatch(nodes.plot.innerHTML+nodes.metrics.innerHTML,/NaN|undefined|Infinity/);
      }
      pairs++;
    }
  }
}
console.log('Checked',pairs,'pairs, 4 timestamps each and 16 model entries');

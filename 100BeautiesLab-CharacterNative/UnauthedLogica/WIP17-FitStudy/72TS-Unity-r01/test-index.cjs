// Node-only offline smoke test. No browser or network required.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict')
const html=fs.readFileSync(path.join(__dirname,'index.html'),'utf8')
const buttons=[]
function element(){return {append(b){buttons.push(b)},setAttribute(){},options:[{},{},{},{}],dataset:{},value:''}}
const els=Object.fromEntries(['#normal','#armed','#units','#summary','#modes','main'].map(k=>[k,element()]))
const document={createElement:element,querySelector:s=>els[s],querySelectorAll:s=>buttons}
els['#normal'].value='-A';els['#armed'].value='-F'
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],{document})
const files=new Set()
function check(markup){
 for(const found of markup.matchAll(/(?:href|src)="([^"]+)"/g)){
  const f=found[1];files.add(f)
  assert(fs.existsSync(path.join(__dirname,f)),f)
 }
}
check(html.split('<script>')[0])
let count=0
for(const u of buttons.slice(0,3)){
 u.onclick()
 for(const a of ['','-C','-B2','-F']){
  if(a==='-B2'&&u.dataset.id!=='4030')continue
  els['#armed'].value=a
  for(const n of ['','-A']){
   els['#normal'].value=n;els['#normal'].onchange()
   for(const b of buttons.slice(3)){
    if(b.disabled)continue
    b.onclick();let target=els.main.innerHTML
    assert(!target.includes('undefined'));assert.equal(target.split('<article>').length,4)
    check(target);count++
   }
  }
 }
}
console.log('Checked',count,'gallery states and',files.size,'paths')

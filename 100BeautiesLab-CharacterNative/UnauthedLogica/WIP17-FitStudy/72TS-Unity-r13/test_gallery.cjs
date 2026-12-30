const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm"),assert=require("node:assert/strict");
const base=process.argv[2],source=fs.readFileSync(path.join(base,'index.html'),'utf8').split("<script>")[1].split("</script>")[0];
class Element {
 constructor(label=""){this.textContent=label;this.nodes={};this.value=""}
 setAttribute(k,v){this[k]=v}
 replaceChildren(...nodes){this.list=nodes;this.value=nodes[0].value}
 querySelector(s){return this.nodes[s]??=new Element();}
}
const tabs=['4030','4052','4060'].map(n=>new Element(n)),figs=[new Element(),new Element()],ids={},el=n=>ids[n]??=new Element();
el('type').value="axis";
const ctx={document:{getElementById:el,createElement:()=>new Element(),querySelectorAll:s=>s==='nav button'?tabs:figs},Option:class{constructor(txt,val){this.value=val;this.text=txt}}};
vm.runInNewContext(source,ctx);
const seen=new Set();
for (const b of tabs) {
 b.onclick();
 for (const option of el('mode').list) {
  el('mode').value=option.value;el('mode').onchange();
  for(const a of el('links').list)assert(fs.statSync(path.join(base,a.href)).isFile());
  for(const t of ["axis","rotation"]){el("type").value=t;el("type").onchange();assert(!/NaN|undefined|Infinity/.test(el('plot').innerHTML))}
  for(let i=0;i<el("where").list.length;i++){
   el('where').selectedIndex=i;el('where').onchange();
   assert(!el("where").list[i].text.includes('undefined'));
   for(const fig of figs){
    const file=fig.nodes.img.src;
    assert.equal(file,fig.nodes.a.href);assert(fs.statSync(path.join(base,file)).isFile());seen.add(file)
   }
  }
  el("next").onclick();assert.equal(el('where').selectedIndex,0);
  el("prev").onclick();assert.equal(el('where').selectedIndex,el('where').list.length-1);
 }
}
console.log("Unique frames",seen.size);
assert.equal(seen.size,502);

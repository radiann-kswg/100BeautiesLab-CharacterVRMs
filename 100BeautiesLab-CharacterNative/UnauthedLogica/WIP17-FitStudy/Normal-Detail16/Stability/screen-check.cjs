// Offline smoke test of the file viewer, including every available input and plot.
const fs=require('node:fs'), vm=require('node:vm'), path=require('node:path');
const read=f=>fs.readFileSync(path.join(__dirname,f),'utf8');
const items={}, elem=()=>({append(){},replaceChildren(){},setAttribute(){}});
for(const m of read('index.html').matchAll(/ id="([a-zA-Z0-9]+)"/g))items[m[1]]=elem();
const get=n=>{if(!items[n])throw Error(n);return items[n]};
const document={getElementById:get,querySelectorAll(){return []},createElement:elem};
for(const [id,value]of Object.entries({rate:"360",direction:"1",graph:"xz",hull:"trials",time:"100",view:"088"}))get(id).value=value;
const ctx=vm.createContext({window:{},document,location:{hash:'#189'}});
vm.runInContext(read('records.js')+'\n'+read('display.js'),ctx);
const check=file=>{if(!fs.existsSync(path.join(__dirname,file)))throw Error(file)};
let count=0;
for(const [n,u]of Object.entries(ctx.window.units)){
    ctx.select(n);
    for(const block of [items.files,items.paths]){
        for(const m of block.innerHTML.matchAll(/href="([^"]+)"/g))check(m[1]);
    }
    for(const frame of ["088","163","205"]){
        items.view.value=frame;items.view.onchange();check(items.frame.src);
    }
    for(const set of ["trials","alt","linked"].filter(k=>u[k].length)){
        items.hull.value=set;items.hull.onchange();check(items.frame.src);for(const m of items.files.innerHTML.matchAll(/href="([^"]+)"/g))check(m[1]);
        for(const sign of ["0","1","-1"])for(const hz of sign==="0"?["240"]:["240","360","480"]){
            items.direction.value=sign;items.rate.value=hz;ctx.compare();
            for(const graph of ["xz","v","z"])for(const t of [0,45,80,100]){
                items.graph.value=graph;items.time.value=t;ctx.plot();
                if(/NaN|undefined|Infinity/.test(items.plot.innerHTML+items.readout.textContent+items.scores.innerHTML))
                    throw Error(n+' '+set+' '+graph+' '+t);
                count++;
            }
        }
    }
    items.hull.value="trials";
}
if(count!==2100)throw Error('case count');
console.log(count,'plot states, 48 playback images and local model links OK');

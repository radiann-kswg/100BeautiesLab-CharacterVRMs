// Use the locally installed Playwright and Chrome. No downloads or network.
const fs=require("node:fs"),path=require("node:path"),{pathToFileURL}=require("node:url")
const assert=require("node:assert/strict")
const {chromium}=require(path.join(process.argv[2],"node_modules","playwright"))
const results=JSON.parse(fs.readFileSync(path.join(__dirname,"results.json"),"utf8"))
;(async()=>{
 const b=await chromium.launch({executablePath:process.argv[3],headless:true,args:["--disable-background-networking","--disable-sync","--disable-extensions","--no-first-run","--enable-gpu","--use-angle=d3d11","--renderer-process-limit=1"]})
 try{
  const p=await b.newPage({viewport:{width:1216,height:780}})
  const errors=[]
  await p.route(/^https?:/,r=>r.abort())
  p.on("pageerror",err=>errors.push(err.message))
  await p.goto(pathToFileURL(path.join(__dirname,"index.html")).href)
  await p.waitForFunction(()=>typeof gpu!=="undefined" && gpu)
  const device=await p.evaluate(()=>gpu.getParameter(gpu.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL))
  console.log(device);assert.match(device,/NVIDIA/)
  const keys=["4030","4052","4060","4060-drive"]
  for(const [j,k] of keys.entries()){
   if(j)await p.locator('[data-k="'+k+'"]').click()
   await p.waitForFunction(k=>key===k&&count&&!document.querySelector("#error").offsetHeight,k)
   assert.equal(await p.evaluate(()=>count/3),results[j].triangles)
   for(const f of j===3?[0,173,335,696]:[0,38,76,215,424,544,775,892,968]){
    const result=await p.evaluate(f=>{
     bar.value=f;bar.oninput()
     const gl=gpu
     const data=new Uint8Array(canvas.width*canvas.height*4)
     gl.readPixels(0,0,canvas.width,canvas.height,gl.RGBA,gl.UNSIGNED_BYTE,data)
     let pixels=0,edge=Infinity
     for(let i=0;i<data.length;i+=32)if(data[i+3]>0){
       pixels++;const x=(i/4)%canvas.width,y=Math.floor(i/4/canvas.width)
       edge=Math.min(edge,x,y,canvas.width-1-x,canvas.height-1-y)
     }
     return [gl.getError(),pixels,edge]
    },f)
    assert(result[0]===0&&result[1]>80&&result[2]>=2,JSON.stringify([k,f,result]))
    if(process.argv[4]&&f===(j===3?173:424))await p.screenshot({path:path.join(process.argv[4],k+"-shell.png")})
   }
   for(const mode of [1,2,3,0])await p.locator('[data-v="'+mode+'"]').click()
   await p.locator('#go').click()
   await p.waitForFunction(()=>+bar.value>0&&+bar.value<+bar.max)
   await p.locator('#go').click()
   assert.equal(await p.evaluate(()=>anim===0&&gpu.getError()===gpu.NO_ERROR),true)
   console.log(k,"ok",results[j].triangles)
  }
  assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})

const {chromium}=require('D:/VisualStudio Code Userfile/100BeautiesLab_CreationsDB/node_modules/playwright');
(async()=>{const b=await chromium.launch({channel:'chrome',headless:true});
try{const p=await b.newPage({viewport:{width:800,height:500}});await p.goto(require('url').pathToFileURL(require('path').resolve('series09/DockStudy/181-182-dock.mp4')).href);
await p.waitForFunction(()=>document.querySelector('video')?.readyState>=2);console.log(await p.locator('video').evaluate(v=>[v.duration,v.videoWidth,v.videoHeight]));
for(let f of [1,63,119,160,204]){await p.locator('video').evaluate((v,f)=>{v.controls=false;v.pause();v.currentTime=f/24},f);await p.waitForFunction(()=>!document.querySelector('video').seeking);await p.waitForTimeout(240);await p.screenshot({path:'movie'+f+'.png'})}}finally{await b.close()}})()

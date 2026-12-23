const {chromium}=require('D:/VisualStudio Code Userfile/100BeautiesLab_CreationsDB/node_modules/playwright');
const {pathToFileURL}=require('url');
const assert=require('assert/strict');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-unsafe-swiftshader']});
 try {
 const p=await browser.newPage({viewport:{width:1320,height:840}});const errors=[];
 p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)});
 p.on('console',m=>{if(m.type()==='error') errors.push(m.text().slice(0,200))});
 await p.goto(pathToFileURL(require('path').resolve('7274-viewer.html')).href,{timeout:90000});
 const ready=()=>p.waitForFunction(()=>document.querySelector('#status').textContent.includes('ドラッグ'),null,{timeout:25000});
 await ready();
 await p.locator('[data-f="1"]').click();
 await p.waitForTimeout(550);
 await p.screenshot({path:'UI-core.png'});
 await p.locator('#top').click();await p.waitForTimeout(700);
 assert.equal(await p.locator('#top').getAttribute('aria-pressed'),'true');
 await p.screenshot({path:'UI-top.png'});
 await p.locator('#top').click();
 await p.locator('#guards').click();await p.waitForTimeout(600);
 assert.equal(await p.locator('#guards').getAttribute('aria-pressed'),'true');
 await p.screenshot({path:'UI-guards.png'});
 await p.selectOption('#model','7274IS181');await ready();
 await p.locator('#plate').click();await ready();
 assert.equal(await p.locator('#plate').getAttribute('aria-pressed'),'true');
 await p.locator('[data-f="88"]').click();await p.waitForTimeout(500);await p.screenshot({path:'UI-plate.png'});
 await p.locator('#plate').click();await ready();
 for(let form of ['dock','armed','standard']){
  await p.selectOption('#form',form);await ready();
  if(form!=='dock'){await p.selectOption('#model','7274IS181');await ready()}
  await p.locator('[data-f="88"]').click();
  await p.waitForTimeout(450);
  console.log(form,await p.locator('#frame').textContent(),await p.locator('#phase').textContent());
  await p.screenshot({path:'UI-'+form+'.png'});
  if(form==='standard'){
   await p.locator('#cut').click();await p.waitForTimeout(500);
   assert.equal(await p.locator('#cut').getAttribute('aria-pressed'),'true');
   await p.screenshot({path:'UI-cut.png'});await p.locator('#cut').click();
  }
  await p.locator('[data-f="1"]').click();await p.locator('#run').click();
  await p.waitForTimeout(600);await p.locator('#run').click();
  assert(+await p.locator('#seek').inputValue()>1);
 }
 console.log(errors.slice(0,3));assert(!errors.length)
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})

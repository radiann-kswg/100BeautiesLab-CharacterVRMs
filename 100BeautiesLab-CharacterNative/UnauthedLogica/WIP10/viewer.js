import * as T from 'three';
import {GLTFLoader} from '@three/loaders/GLTFLoader.js';
import {OrbitControls} from '@three/controls/OrbitControls.js';
const el=id=>document.getElementById(id), status=el('status'), selector=el('model');
const stage=el('stage'), canvas=el('scene');
const hint='ドラッグで回転　／　ホイールで拡大　／　← → でコマ送り';
status.textContent='3D を表示するには WebGL 2 に対応したブラウザが必要です。';
const render=new T.WebGLRenderer({canvas,antialias:true,alpha:true});
render.setPixelRatio(Math.min(2,devicePixelRatio));
const world=new T.Scene(), cam=new T.OrthographicCamera(-1,1,1,-1,.01,10);
const orbit=new OrbitControls(cam,canvas);
orbit.minZoom=.55; orbit.maxZoom=5; orbit.enablePan=false;
world.add(new T.HemisphereLight(0xf8ffff,0xbccdd5,1.52));
function light(x,y,z,power,color){const sun=new T.DirectionalLight(color,power);sun.position.set(x,y,z);world.add(sun)}
light(-3,5,4,1.72,0xfff8e9);light(4,1,3,.87,0xd7efff);light(.8,3,-3,2.8,0xf5fffe);
const map=document.createElement('canvas');map.width=map.height=256;
const ctx=map.getContext('2d'), grad=ctx.createRadialGradient(128,128,0,128,128,128);
grad.addColorStop(0,'rgba(28,57,61,.19)');grad.addColorStop(1,'rgba(28,57,61,0)');
ctx.fillStyle=grad;ctx.fillRect(0,0,256,256);
const shade=new T.Mesh(new T.PlaneGeometry(.78,.64),new T.MeshBasicMaterial({map:new T.CanvasTexture(map),transparent:true,depthWrite:false}));
shade.rotation.x=-Math.PI/2;shade.position.y=-.003;world.add(shade);
let guards=false,plate=false,drive=false,dock=false,armed=false, panels=false, pads=false;
let dirty=true, active, mixer, action, frame=88, run=0, generation=0;
canvas.addEventListener('webglcontextlost',()=>{play(0);status.textContent='描画を復旧中…　表示が戻らない場合は再読み込みしてください。'});
canvas.addEventListener('webglcontextrestored',()=>{resize();dirty=true;status.textContent=hint});
const fmt=n=>Math.round(n).toString().padStart(3,'0');
function resize(){
  const w=stage.clientWidth,h=stage.clientHeight;
  const unit=robots[selector.selectedIndex]||robots[0];
  const half=dock?Math.max(1.49*h/w,w<630?1.29:1.17):armed?Math.max(.9*h/w,w<630?1.18:1.01):Math.max(.47*h/w,(unit.height_mm*.0005+(unit.hover||0)*.0005+.107)*(w<630?1.20:1));
  cam.top=half;cam.bottom=-half;cam.right=half*w/h;cam.left=-cam.right;
  cam.updateProjectionMatrix();render.setSize(w,h,false);dirty=true
}
new ResizeObserver(resize).observe(stage);resize();
function legFocus(){
 const tag=selector.value.slice(6);
 const center=armed?.325:.152;
 orbit.target.set(0,center,0);
 cam.position.set(...(tag==='181'||tag==='30'?[2,.34,.72]:tag==='27'?[1.15,-.32,1.97]:[1.1,.42,1.9])).add(orbit.target);
 cam.zoom=armed?1.90:1.66;cam.updateProjectionMatrix();orbit.update();dirty=true;
}
function setDrive(on){
 drive=on&&!dock;
 el('drive').setAttribute('aria-pressed',String(drive));
 el('chooser').hidden=!drive;
 el('drive').textContent=drive?'全身に戻る':'駆動を比較';
}
function note(r){
 el('detail').textContent=plate?'アリス　／　前腕板を90°回転、肩当てを97°起こす比較案。通常の腕に戻すには同じボタンを押す。':r.info;
 document.querySelectorAll('[data-drive]').forEach(b=>b.setAttribute('aria-pressed',String(armed&&r.id==='7274IS'+b.dataset.drive)));
}
let closeup=false, topPose=null;
function endTop(){
 if(topPose===null)return;
 const r=robots[selector.selectedIndex];
 el('art').src='data:image/png;base64,'+(plate?robots[0].trialArt:armed?r.armedArt:r.art);
 el('art').alt=armed?'武装形態の機構図':'通常VRMから撮影した変形と四面図';
 el('date').textContent=r.jp+(plate?'　／　前腕板と肩の比較試作':armed?'　／　武装・等倍コアの出し入れ':'　／　コア展開・四面図');
 topPose=null;
 el('top').setAttribute('aria-pressed','false');
}
el('top').onclick=()=>{
 if(topPose!==null){look(3);return}
 const r=robots[selector.selectedIndex];
 const core=!armed&&(frame<=1.1||frame>=204.9);
 sliceView(false);setDrive(false);pads=panels=false;paint();
 jump(armed||core?1:88);look(0);
 topPose=frame;
 orbit.target.set(0,armed?r.armedH*.00081:core?.1747:r.height_mm*.00078,0);
 cam.position.set(0,2.6,.0001).add(orbit.target);
 cam.zoom=Math.min(cam.top,cam.right)/(core?.21:armed?.48:.282);
 cam.updateProjectionMatrix();orbit.update();dirty=true;
 el('top').setAttribute('aria-pressed','true');
 el('art').src='data:image/png;base64,'+r.topArt;
 el('art').alt='コア、頭部、左肩、武装頭部と型番の比較';
 el('date').textContent=r.jp+'　／　上面と肩の刻印'+(plate?'　標準腕の資料':'');
 compare(true);
};
function focusCore(){
  look(0);
  closeup=true;
  orbit.target.set(0,.1747,0);cam.position.set(0,.1747,2);
  cam.zoom=Math.min(cam.top,cam.right)/.21;cam.updateProjectionMatrix();orbit.update();dirty=true;
}
function look(i){
  endTop();
  closeup=false;
  const unit=robots[selector.selectedIndex]||robots[0];
  orbit.target.set(0,dock?.801:armed?.78:unit.height_mm/2000+(unit.hover||0)/2000,dock?-.35:0);
  cam.position.set(...[[0,0,2],[2,0,0],[0,0,-2],(dock?[1.45,.52,1.8]:unit.feet===4?[1.39,.58,1.49]:[.72,.35,2]),[0,-2,.001]][i]).add(orbit.target);
  cam.zoom=i===4?1.32:1;if(armed)cam.position.sub(orbit.target).multiplyScalar(1.5).add(orbit.target);cam.updateProjectionMatrix();orbit.update();dirty=true
}
look(3);orbit.addEventListener('change',()=>dirty=true);
function play(v){
 run=v;
 el('run').textContent=v?'Ⅱ 停止':'▶ 再生';el('rev').textContent=v<0?'順再生':'逆再生'
}
function pose(f){
 if(topPose!==null&&Math.abs(f-topPose)>.01)look(3);
 if(closeup&&f>1.1)look(0);
 
 frame=Math.max(1,Math.min(205,f));el('seek').value=frame;
 el('frame').textContent=fmt(frame)+' / 205';
 el('phase').textContent=dock?(frame<8?'分離':frame<72?'展開':frame<147?'背面接続':frame<195?'腰下固定':'六腕合体'):armed?(frame<=4||frame>=202?'閉鎖':frame<42?'扉開放':frame<87?'引出':frame<=119?'等倍コア':frame<=164?'格納':'閉鎖中'):frame===1||frame===205?'コア':frame<88?'展開':frame<=(122)?'通常':'収納';
 if(action){action.paused=false;mixer.setTime((frame-1)/24)}
 dirty=true
}
let firstPlay=true;
function jump(f){firstPlay=false;play(0);pose(f)}
function step(i){jump(Math.round(frame)+i)}
robots.forEach(r=>selector.add(new Option(r.id+'　'+r.jp,r.id)));
function compare(enabled){
  el('field').classList.toggle('solo',!enabled);el('compare').setAttribute('aria-pressed',String(enabled));
}
compare(innerWidth>740);
el('compare').onclick=()=>compare(el('field').classList.contains('solo'));
const loader=new GLTFLoader();
async function load(){
 if(topPose!==null)look(3);
 el('top').hidden=dock;
 const me=++generation, r=robots[selector.selectedIndex];
 status.textContent='読み込み中…';play(0);
 guards=false;
 el('guards').hidden=armed||r.id==='7274IS181';
 el('plate').hidden=armed||r.id!=='7274IS181';
 if(el('plate').hidden)plate=false;
 el('plate').setAttribute('aria-pressed',String(plate));
 el('plate').textContent=plate?'通常の腕に戻す':'板腕と比較';
 const b64=plate?robots[0].trialSrc:dock?robots[0].dockSrc:armed?r.armedSrc:r.src;
 const bytes=Uint8Array.fromBase64 ? Uint8Array.fromBase64(b64) : Uint8Array.from(atob(b64),ch=>ch.charCodeAt(0));
 const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
 const gltf=await loader.parseAsync(await new Response(stream).arrayBuffer(),'');
 if(me!==generation)return;
 if(active){
  mixer?.stopAllAction();mixer?.uncacheRoot(active);world.remove(active);
  const trash=new Set();active.traverse(o=>{if(o.isMesh){trash.add(o.geometry);trash.add(o.material);if(o.skeleton)trash.add(o.skeleton)}});
  trash.forEach(o=>o.dispose())
 }
 active=gltf.scene;world.add(active);
 const y=dock?.801:armed?.78:r.height_mm/2000+(r.hover||0)/2000;
 cam.position.y+=y-orbit.target.y;orbit.target.y=y;resize();orbit.update();
 if(dock){
   mixer=new T.AnimationMixer(active);
   action=mixer.clipAction(gltf.animations[0]);action.setLoop(T.LoopOnce,1);action.clampWhenFinished=true;action.play();
   pose(1);look(3);
   el('id').innerHTML='181 × 182<br>六腕合体';
   el('stats').innerHTML='上・中段　ルッカの四肢<br>下段　アリスの主腕';
   el('art').src='data:image/png;base64,'+robots[0].dockArt;
   el('art').alt='六腕合体の正面と側面';el('date').textContent='六腕合体　／　合体動作 10';
   el('detail').textContent='ルッカの四肢を上・中段の腕へ。アリスのガトリング前腕と履帯はそのまま使う。両機のコアを内蔵。両胴の背面を合わせ、腰下に支持ピンを差し込む。';
   status.textContent='ドラッグで回転　／　ホイールで拡大';
   dirty=true;return;
 }
 note(r);
 el('art').src='data:image/png;base64,'+(plate?robots[0].trialArt:armed?r.armedArt:r.art);
 el('art').alt=armed?'武装形態の機構図':'通常VRMから撮影した変形と四面図';
 el('date').textContent=r.jp+(plate?'　／　前腕板と肩の比較試作':armed?'　／　武装・等倍コアの出し入れ':'　／　コア展開・四面図');
 active.traverse(o=>{if(o.isMesh){
   o.frustumCulled=false;
   const contact=/tyre|sole|_jet|_foot$|_jaw.*bumper|toe$|_tread|_lug|_halo|_flare/i.test(o.name)?0x00c99c:null;
   o.userData.shin=!armed&&/Rguard|Calf|Fastener10|Rshoe/i.test(o.name);
   o.userData.panel=o.userData.shin||!armed&&/(mantle|guard|belt|V2_[LR].*(tyre|wheel|hub|bit_lamp|carry_ring))/i.test(o.name);
   if(contact||o.userData.panel){
    o.userData.pad=contact;
    o.material=o.material.clone();
    o.userData.finish=o.material.color.clone()
   }
 }});
 paint();
 mixer=new T.AnimationMixer(active);
 action=mixer.clipAction(gltf.animations[0]);action.setLoop(T.LoopOnce,1);action.clampWhenFinished=true;action.play();
 el('stats').innerHTML='<strong>'+(armed?r.armedH:r.height_mm.toFixed(1))+'</strong> mm　'+(armed?(r.trial?'武装仮寸':'武装全高'):'通常全高')+'<br><strong>'+r.diameter_mm.toFixed(1)+'</strong> mm　収納外径<br>'+(r.hover?'ホバー 3 基':r.feet+' 脚')+'　／　'+(plate?'前腕板 2枚':r.pins+' 接点')+'<br>'+ (armed?'武装単体 '+r.shell:'本体 '+r.main)+' kg';
 el('id').innerHTML='UAL-74x'+r.id.slice(6)+'<br>WIP　/　'+String(selector.selectedIndex+1).padStart(2,'0')+' of 13';
 status.textContent=hint;
 pose(frame);
 if(drive)legFocus();
 else if(!armed&&!dock&&frame===1)focusCore();
}
function show(){load().catch(e=>{status.textContent='読込エラー　'+e.message;console.error(e)})}
function paint(){
 let count=0;
 if(active)active.traverse(o=>{
  if(!o.userData.finish)return;
  if(o.userData.panel)count++;
  if(guards&&o.userData.shin)o.material.color.set(0xf59e2d);
  else if(pads&&o.userData.pad)o.material.color.set(o.userData.pad);
  else if(panels&&o.userData.panel)o.material.color.set(/Lmantle|Lbelt/i.test(o.name)?0x12a7ba:/Rmantle|Rbelt/i.test(o.name)?0xba72e4:0xfca321);
  else o.material.color.copy(o.userData.finish)
 });
 el('guards').setAttribute('aria-pressed',String(guards));
 el('pads').setAttribute('aria-pressed',String(pads));
 el('panels').setAttribute('aria-pressed',String(panels));

 dirty=true
}
el('guards').onclick=()=>{guards=!guards;pads=panels=false;setDrive(false);paint();if(guards){jump(62);look(3)}};
el('panels').onclick=()=>{guards=false;panels=!panels;pads=false;paint();if(panels)look(2)};
el('pads').onclick=()=>{guards=false;pads=!pads;panels=false;paint();if(pads){jump(armed?1:88);look(4)}else look(3)};
let section=false;
const plane=new T.Plane(new T.Vector3(-1,0,0),0);
function sliceView(on){
 section=on;
 render.clippingPlanes=section?[plane]:[];
 el('cut').setAttribute('aria-pressed',String(section));
 if(section)look(1);
 dirty=true
}
el('cut').onclick=()=>sliceView(!section);
function changeForm(inspect=false){
 sliceView(false);
 dock=el('form').value==='dock';armed=dock||el('form').value==='armed';
 document.body.classList.toggle('dock',dock);
 el('drive').hidden=dock;setDrive(inspect);
 el('pads').hidden=dock;
 el('fineText').textContent=dock?'181 + 182　六腕合体　／　24 fps　／　GLB':'剛体試作 10　／　24 fps　／　通常形態の展開途中に内部干渉あり';
 pads=false;panels=false;el('panels').hidden=armed;
 shade.scale.setScalar(armed?2.1:1);
 document.querySelector('[data-f="1"]').textContent=dock?'分離':armed?'閉鎖':'コア';
 document.querySelector('[data-f="88"]').textContent=dock?'合体':armed?'引出':'通常';
 document.querySelector('[data-f="42"]').textContent=dock?'接続':'途中';
 firstPlay=true;frame=armed?1:88;resize();look(3);show()
};
el('form').onchange=()=>changeForm(false);
el('drive').onclick=()=>{
 if(topPose!==null)look(3);
 setDrive(!drive);
 note(robots[selector.selectedIndex]);
 if(drive){guards=panels=pads=false;paint();jump(armed?1:88);legFocus()}else look(3)
};
for(const b of document.querySelectorAll('[data-drive]'))b.onclick=()=>{
 selector.value='7274IS'+b.dataset.drive;el('form').value='armed';changeForm(true)
};
function selectModel(){if(!pads&&!panels)look(3);if(drive)jump(armed?1:88);show()}
el('plate').onclick=()=>{plate=!plate;show()};
selector.onchange=selectModel;
const start=location.hash.slice(1);
if(robots.some(r=>r.id===start))selector.value=start;
for(const [id,sign] of [['prev',-1],['next',1]])el(id).onclick=()=>{selector.selectedIndex=(selector.selectedIndex+sign+robots.length)%robots.length;selectModel()};
for(const b of document.querySelectorAll('[data-view]'))b.onclick=()=>look(+b.dataset.view);
for(const b of document.querySelectorAll('[data-f]'))b.onclick=()=>{
 jump(dock&&b.dataset.f==='88'?205:dock&&b.dataset.f==='42'?147:+b.dataset.f);
 if(!dock&&!armed&&b.dataset.f==='1')focusCore()
};
el('run').onclick=()=>{if(!run&&(frame===205||firstPlay&&frame===88))pose(1);firstPlay=false;play(run?0:1)};
el('rev').onclick=()=>{firstPlay=false;if(!run&&frame===1)pose(205);play(run<0?1:-1)};
el('back').onclick=()=>step(-1);el('step').onclick=()=>step(1);
el('seek').oninput=e=>jump(+e.target.value);
addEventListener('keydown',e=>{
 if(e.target.matches('select,input,button'))return;
 if(e.code==='Space'){e.preventDefault();el('run').click()}
 if(e.code==='ArrowLeft'||e.code==='ArrowRight'){e.preventDefault();step(e.code==='ArrowLeft'?-1:1)}
});
let last=0;
function tick(t){
 if(run){const f=frame+Math.min(90,t-last)*.024*run*Number(el('speed').value);if(dock&&(f>=205||f<=1)){pose(f>=205?205:1);play(0)}else pose(f>205?f-204:f<1?f+204:f)}
 last=t;
 if(dirty&&!render.getContext().isContextLost()){render.render(world,cam);dirty=false}
 requestAnimationFrame(tick)
}
if(start==='dock'){el('form').value='dock';el('form').onchange()}else if(start==='drive'){selector.value='7274IS30';el('form').value='armed';changeForm(true)}else {if(!start){selector.value='7274IS182'; frame=1}selectModel()}
requestAnimationFrame(tick)

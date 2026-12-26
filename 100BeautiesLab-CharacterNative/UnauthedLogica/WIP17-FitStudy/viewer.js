'use strict';
// File-only glTF preview for the seven included, unskinned, sampled 24 fps clips.
const notes={
 A:['二段レール','152 mm の引き出し','中段が先に動き、手前のトレイが追いかける。各段は最大に伸ばしても36 mmが案内面に残る。','76 mm × 2 段','60の入力管、225の5列レーンをまとめて収納。',18],
 B:['平行リンク','水平を保つ持ち上げ','等長の2本の腕が同じ角度で回る。上板が傾かないので、表示窓やダイヤルを起こす動きに使える。','軸間 88 mm ／ 23° → 107°','82の上下段、89と189の記憶窓、124のダイヤル。',-25],
 C:['三つ折り','互い違いの二つの軸','山折りと谷折りの軸を板の反対側に置いた。先に根元を開き、次に先端を伸ばす。','180° × 2 軸','93の3段、225の折り返し、382の腰側の桁上げ経路。',-24],
 D:['三方向展開','三つの支点から放射状に','中央の穴を残し、3本の支持腕が同じ方向に回る。先端は各3口。9入力を三つのまとまりで表現できる。','120° 配置 ／ 各 126°','280のホバー部。93の三脚にも配置を応用できる。',-26],
 E:['車輪反転','車輪を上から下へ返す','支持腕を半回転させ、車軸は反対向きに半回転。スポークの向きを保ったまま車輪の位置を変える。','半径 77 mm ／ 180°','381の左右大輪を優先。124の踵輪、189と225の補助輪にも。',36],
 F:['両開き装甲','装甲が球面の一部になる','左右の外板そのものを球面に沿わせた。閉じたときは中央の割れ目を残し、開くと胸の接続部が現れる。','左右各 110° ／ 8 コマ差','60の左右接続口、381の胸板、382の前面ブロック。',-27],
 G:['合体ロック','ガイドに沿わせてから固定','F1で連結済み。橙のピンが上がり、2本のガイドから接続部が離れる。復路では差し込み後にピンが下りる。','差し込み 112 mm ／ ピン 22 mm','181・182の接合検討用。381・382の合体設定は未定。',-35]
};
const $=s=>document.querySelector(s),can=$('canvas'),ui=$('#timeline');
const gl=can.getContext('webgl2',{antialias:true,alpha:false});
let sel,frame=42,playing=false,last=0,sub=0,pitch,yaw,zoom=1,models={},prg;
const pi=Math.PI/180;
function shader(type,src){
 const sh=gl.createShader(type);gl.shaderSource(sh,'#version 300 es\n'+src);gl.compileShader(sh);
 if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));gl.attachShader(prg,sh);
}
function setup(){
 prg=gl.createProgram();
 shader(gl.VERTEX_SHADER,'layout(location=0) in vec3 P;layout(location=1) in vec3 N;uniform mat4 M;uniform vec3 Scale;out vec3 n;void main(){vec3 v=(M*vec4(P,1.)).xyz;gl_Position=vec4(Scale*v,1.);n=mat3(M)*N;}');
 shader(gl.FRAGMENT_SHADER,'precision highp float;in vec3 n;uniform vec3 Albedo;out vec4 frag;void main(){vec3 q=normalize(n);vec3 l=normalize(vec3(-.38,.79,.61));float d=max(dot(q,l),0.);float fill=max(dot(q,normalize(vec3(.85,.4,-.4))),0.);vec3 h=normalize(l+vec3(0,0,1));float s=pow(max(dot(h,q),0.),38.);vec3 c=Albedo*(vec3(.51,.56,.62)+d*vec3(.67,.65,.59)+fill*.34)+.27*s;frag=vec4(pow(c,vec3(.4545)),1.);}');
 gl.linkProgram(prg);if(!gl.getProgramParameter(prg,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prg));
 gl.useProgram(prg);gl.enable(gl.DEPTH_TEST);gl.clearColor(.86,.9,.92,1);
}
function mul(a,b){
 const v=new Float32Array(16);
 for(let k=0;k<4;k++)for(let l=0;l<4;l++)for(let j=0;j<4;j++)v[k*4+l]+=a[j*4+l]*b[k*4+j];
 return v;
}
function pose([x,y,z,w],[a,b,c]){
 return [1-2*(y*y+z*z),2*(x*y+z*w),2*(x*z-y*w),0,2*(x*y-z*w),1-2*(x*x+z*z),2*(y*z+x*w),0,
 2*(x*z+y*w),2*(y*z-x*w),1-2*(x*x+y*y),0,a,b,c,1];
}
function build(k){
 const raw=Uint8Array.from(atob(clips[k].glb),c=>c.charCodeAt(0)),len=new DataView(raw.buffer).getUint32(12,true);
 const d=JSON.parse(new TextDecoder().decode(raw.subarray(20,len+20))),anim=d.animations[0];
 function data(i){
  const a=d.accessors[i],v=d.bufferViews[a.bufferView],cls=({5126:Float32Array,5125:Uint32Array,5123:Uint16Array,5121:Uint8Array})[a.componentType];
  return new cls(raw.buffer,len+28+(v.byteOffset||0)+(a.byteOffset||0),a.count*({VEC3:3,VEC4:4,SCALAR:1})[a.type]);
 }
 const nodes=d.nodes;
 for(const ch of anim.channels){const t=ch.target;nodes[t.node][t.path+'Track']=data(anim.samplers[ch.sampler].output)}
 for(const n of nodes){
  if(n.mesh===undefined)continue;
  const p=d.meshes[n.mesh].primitives[0];n.color=d.materials[p.material].pbrMetallicRoughness?.baseColorFactor||[1,1,1,1];
  n.vao=gl.createVertexArray();gl.bindVertexArray(n.vao);
  for(const [i,a] of [p.attributes.POSITION,p.attributes.NORMAL].entries()){
   gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,data(a),gl.STATIC_DRAW);
   gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,3,gl.FLOAT,false,0,0)
  }
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,data(p.indices),gl.STATIC_DRAW);
  n.idx=d.accessors[p.indices];
 }
 return {nodes,roots:d.scenes[d.scene||0].nodes};
}
function render(){
 $('output').textContent='F '+String(frame).padStart(3,'0');
 $('#phase').textContent=frame===1||frame===205?(sel==='G'?'連結':'収納'):frame<88?(sel==='G'?'分離中':'展開中'):frame<=118?(sel==='G'?'分離':'展開保持'):(sel==='G'?'接続中':'収納中');
 ui.value=frame;
 if(!gl)return;
 const dpr=Math.min(devicePixelRatio,2),w=Math.floor(can.clientWidth*dpr),h=Math.floor(can.clientHeight*dpr);
 if(!w||!h)return;
 if(can.width!==w||can.height!==h){can.width=w;can.height=h}
 gl.viewport(0,0,w,h);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 const {nodes,roots}=models[sel]??=build(sel),zero=[0,0,0];
 const [lo,hi]=clips[sel].check.box_mm,cen=lo.map((a,i)=>-(a+hi[i])/2000);
 const view=mul(pose([Math.sin(pitch/2),0,0,Math.cos(pitch/2)],zero),mul(pose([0,Math.sin(yaw/2),0,Math.cos(yaw/2)],zero),pose([0,0,0,1],cen)));
 const ext=[0,1,2].map(i=>[0,1,2].reduce((v,j)=>v+Math.abs(view[j*4+i])*(hi[j]-lo[j])/1000,0));
 const s=zoom*1.69/Math.max(ext[0]/w,ext[1]/h);
 gl.uniform3f(gl.getUniformLocation(prg,'Scale'),s/w,s/h,-1);
 function node(i,m){
  const a=nodes[i],j=frame-1,t=a.translationTrack?.subarray(j*3,j*3+3)||a.translation||zero,q=a.rotationTrack?.subarray(j*4,j*4+4)||a.rotation||[0,0,0,1];
  const v=mul(m,pose(q,t));
  if(a.vao){
   gl.uniformMatrix4fv(gl.getUniformLocation(prg,'M'),false,v);
   gl.uniform3fv(gl.getUniformLocation(prg,'Albedo'),a.color.slice(0,3));
   gl.bindVertexArray(a.vao);gl.drawElements(gl.TRIANGLES,a.idx.count,a.idx.componentType,0)
  }
  for(const c of a.children||[])node(c,v)
 }
 for(const r of roots)node(r,view);
}
function reset(){pitch=.34;yaw=notes[sel][5]*pi;zoom=1;render()}
function choose(k){
 sel=k;const [title,subhead,desc,size,use]=notes[k],m=clips[k].check;
 $('#serial').textContent=k+'　 /　'+title;$('h2').textContent=subhead;$('#desc').textContent=desc;
 $('dl').replaceChildren();
 for(const [label,val] of [['可動量',size],['部品構成',m.parts+'点 ／ 剛体 '+m.groups+'組'],['収納半径',m.closed_radius_mm.toFixed(2)+' mm'],['剛体間の交差',Object.keys(m.intersections).length+' 件 ／ '+m.samples+' 姿勢'],['用途案',use]]){
  const a=document.createElement('dt'),b=document.createElement('dd');a.textContent=label;b.textContent=val;$('dl').append(a,b)
 }
 for(const [id,file] of [['blend',k+'.blend'],['glb',k+'.glb'],['check','check.json']])$('#'+id).href='Modules/'+k+'/'+file;
 for(const b of $('nav').children)b.setAttribute('aria-pressed',b.dataset.key===k);
 reset();
}
for(const [k,[title]] of Object.entries(notes)){
 const b=document.createElement('button');b.innerHTML='<b>'+k+'</b>'+title;b.dataset.key=k;b.onclick=()=>choose(k);$('nav').append(b)
}
function play(on){
 playing=on;$('#play').textContent=on?'停止':'再生';sub=0;last=performance.now();
 if(on)requestAnimationFrame(tick)
}
function tick(t){
 if(!playing)return;
 sub+=Math.min(200,t-last)*.024*Number($('#speed').value);last=t;
 if(sub>=1){frame=1+(frame-1+Math.floor(sub))%204;sub%=1;render()}
 requestAnimationFrame(tick)
}
$('#play').onclick=()=>play(!playing);
document.querySelectorAll('[data-f]').forEach(b=>b.onclick=()=>{play(false);frame=Number(b.dataset.f);render()});
ui.oninput=()=>{play(false);frame=Number(ui.value);render()};
$('#reset').onclick=reset;
$('#front').onclick=()=>{yaw=0;pitch=0;zoom=1;render()};
$('#back').onclick=()=>{yaw=Math.PI;pitch=0;zoom=1;render()};
let px,py;
can.onpointerdown=e=>{can.setPointerCapture(e.pointerId);px=e.clientX;py=e.clientY};
can.onpointermove=e=>{if(can.hasPointerCapture(e.pointerId)){
 yaw+=(e.clientX-px)*.012;pitch=Math.max(-1.55,Math.min(1.55,pitch+(e.clientY-py)*.012));px=e.clientX;py=e.clientY;render()
}};
can.onwheel=e=>{e.preventDefault();zoom=Math.max(.45,Math.min(4,zoom*Math.exp(-e.deltaY*.001)));render()};
if(gl){setup();new ResizeObserver(render).observe(can)}
else{$('.stage').hidden=true;$('figcaption').hidden=true;$('#fallback').hidden=false}
const query=new URLSearchParams(location.search);
const initial=query.get('kit');frame=Math.min(205,Math.max(1,Number(query.get('frame'))||42));
choose(Object.hasOwn(notes,initial)?initial:'F');

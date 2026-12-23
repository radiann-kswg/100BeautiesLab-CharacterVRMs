import {gzipSync} from 'node:zlib';
import {readFileSync,writeFileSync} from 'node:fs';
import {rolldown} from 'file:///D:/VisualStudio Code Userfile/100BeautiesLab_CreationsDB/node_modules/rolldown/dist/index.mjs';
const three='D:/VisualStudio Code Userfile/100BeautiesLab_CreationsDB/pages/vendor/three';
let b=await rolldown({input:'viewer.js',resolve:{alias:{'@three':three+'/addons',three:three+'/build/three.module.min.js'}}});
let {output:[{code}]}=await b.generate({format:'iife',minify:true});
const spec=JSON.parse(readFileSync('series09/Armored/7274-armored-wip.json','utf8').replace(/^\uFEFF/,''));
const names={"11":"トラインアンド","14":"シュミッツ","20":"クオンタナ","27":"トリーノア","30":"オクタナ","112":"フリップロ","181":"アリス","182":"ルッカ","273":"オクトフリッパー","00":"ノアンド","05":"インベルト","06":"インヴァ","07":"バッファロ"};
const notes={
'00':'4組の2入力 NAND に対応する独立四脚。左右の入力線を脚ごとに1点へ集める。',
'05':'6系統の開放端と、ふくらはぎのばねを組み合わせた二脚。',
'06':'6灯と両肩の放熱板。片側3輪ずつの台車を使う。',
'07':'6系統を上下に通す直動二脚。接地面を広く取る。',
'11':'3入力 AND を3組。三脚の先端にそれぞれ全方向車輪を置く。',
'14':'シュミット入力の2つのしきい値を、二重の目と胸の段差で示す。つま先と踵輪を併用。',
'20':'左右独立の二脚。2組の4入力 NAND の入力線はそれぞれの脚に集まる。',
'27':'3系統の NOR と3基のホバー。通常時の浮上は16 mm、武装時は60 mm。',
'30':'中央に集めた両脚に各4輪。後部中央に駆動輪を1輪置く。',
'112':'2組の JK。前後の脚を対にした四脚と、橙・水色の2灯。',
'181':'通常は左右の球殻が大型車輪。武装は履帯と中央1本・周囲6本のガトリング前腕。',
'182':'先行桁上げの項を胸の端子列で表現。通常は四脚、合体で前方の補助腕4本を担当。',
'273':'8組の記憶セルを4本の脚に振り分ける。各脚は2輪。'
};
const base='series09/',file=p=>(p.endsWith('.png')?readFileSync(base+p):gzipSync(readFileSync(base+p),{level:4})).toString('base64');
const robots=spec.models.map(m=>{
 const id=m.id,n=id.slice(6),a='Armored/'+id+'-Armored/',s=id+'/';
 const audit=JSON.parse(readFileSync(base+s+'export-audit.json','utf8'));
 return {id,jp:names[n],height_mm:m.standard_mm,diameter_mm:audit.diameter_mm,feet:m.legs,hover:n=='27'?16:0,
 main:m.main_kg,shell:m.armament_kg,pins:m.pins,info:notes[n],armedH:m.height_mm,
 src:file(s+id+'-WIP.vrm'),armedSrc:file(a+id+'-Armored-WIP.vrm'),
 topArt:file(s+'vrm-top-20261223.png'),art:file(s+'vrm-transformation-20261223.png'),armedArt:file(a+'vrm-armored-mechanism-20261223.png')};
});
Object.assign(robots[0],{trialSrc:file('../ArmStudy/7274IS181/7274IS181-WIP.vrm'),trialArt:file('../ArmStudy/7274IS181/vrm-transformation-20261223.png'),dockSrc:file("DockStudy/181-182-dock.glb"),dockArt:file("DockStudy/181-182-fit.png")});
const html=readFileSync("template.html","utf8").replace('/*LICENSE*/',()=>'/*\n'+readFileSync(three+'/LICENSE','utf8')+'\n*/').replace('/*ROBOTS*/',()=>JSON.stringify(robots)).replace('/*ENTRY*/',()=>code);
writeFileSync('7274-viewer.html',html);
console.log(html.length);

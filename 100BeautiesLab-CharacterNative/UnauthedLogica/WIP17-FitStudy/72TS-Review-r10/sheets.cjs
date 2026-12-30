// Contact sheets of already rendered meshes. The input files stay unchanged.
'use strict';
const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
const {createCanvas,loadImage}=require("@napi-rs/canvas");
const base=path.dirname(__dirname),ref=process.argv[3]||__dirname;
const pad=i=>String(i).padStart(2,"0");
const p=(...args)=>path.join(...args);
const machines=["8214","8216","6264","62256"];
const site=(k,i)=>p(base,i<7?"72TS-ArmorCore-r10":"72TS-BodyDock-r10",k,pad(i)+".png");
const photo=(k,i)=>p(base,"72IUS-Dock-r01",k.startsWith("8")?"8214-pair/candidate":"6264-pair",k,
    "F"+(k.startsWith("8")?["001","033","088"]:["001","040","091"])[i]+".png");
const ink="#1b2733",secondary="#526371";
const captions={
 "4030":["交差脚の外板と足の甲が、球の側面と下側を形づくる。","肩と脚の外板を起こし、交差軸を伸ばして四足で立つ。","腰を下げ、脚の間から受け輪を下ろす。接地後に爪を畳む。"],
 "4052":["頭の天板と端子の外板、四輪の泥よけで球面をつくる。","上下二段の端子を開き、四輪が接地するまで脚を伸ばす。","後方の端子と羽根を45°回し、受け輪を600 mm後ろへ送って下ろす。"]
};
const step=["閉球　正面","閉球　斜め","閉球　上面","展開の分解図（仮ガイド付き）","通常姿　正面","通常姿　斜め","ドック　収納","開放・送り出し","接地・爪の解放"];
const io=["後陣を左右に開く","裾と受け輪を開く","上蓋を起こす","二枚窓の上蓋を起こす"];
const sha=x=>crypto.createHash("sha256").update(x).digest("hex");
async function page(k){
 const ius=k==="IUS",rows=ius?4:3,W=2152,cw=660,h=ius?448:646,left=62,dy=h+145,
  H=196+dy*rows+94,accent=ius?"#325791":"#A73947",paper="#f8f8f6";
 const canvas=createCanvas(W,H),c=canvas.getContext("2d"),files=[];
 function rect(x,y,w,h,color){c.fillStyle=color;c.fillRect(x,y,w,h)}
 function label(s,x,y,size,bold=true,color=ink,end=false,latin=false){
    c.fillStyle=color;c.textAlign=end?"right":"left";
    c.font=(bold?"bold ":"")+size+"px "+(latin?"Arial":"\"Yu Gothic\", Meiryo, Arial");
    c.fillText(s,x,y);
 }
 rect(0,0,W,H,paper);
 rect(left,48,68,8,accent);
 label("AUTOMATONS     /     "+(ius?"DOCK STUDY     01":"MECHANISM STUDY     10"),left+88,62,23,true,accent,false,true);
 label(ius?"72IUS":"72TS "+k,left,151,80,true,ink,false,true);
 label(ius?"武装姿の格納機構":"球面装甲と機内ドック",ius?360:536,145,48);
 label(ius?"収納　 →　 開口　 →　 引き出し":"コア径 350 mm 以内　　通常全高の目標 "+(k==="4030"?610:600)+" mm",W-left,140,30,true,secondary,true);
 for(let r=0;r<rows;r++){
    const y=192+dy*r;
    rect(left,y,W-left*2,2,"#c9cfd1");
    const title=ius?"72IUS"+machines[r]:["球面の構成","通常姿への展開","武装姿からの取り出し"][r];
    label(title,left,y+51,34,true,ink,false,ius);
    label(ius?io[r]+"　 ／　 送り量 "+[432,540,288,288][r]+" mm":captions[k][r],W-left,y+50,27,true,secondary,true);
    for(let j=0;j<3;j++){
        const n=r*3+j+1,f=ius?photo(machines[r],j):site(k,n);
        const raw=fs.readFileSync(f),im=await loadImage(raw);files.push({name:path.relative(base,f).split(path.sep).join("/"),sha:sha(raw)});
        const x=left+j*(cw+24),z=y+75,sz=Math.min(cw/im.width,h/im.height);
        rect(x,z,cw,h,"#ffffff");
        const iw=Math.round(im.width*sz),ih=Math.round(im.height*sz);
        c.drawImage(im,x+Math.round((cw-iw)/2),z+Math.round((h-ih)/2),iw,ih);
        label(ius?(j===0?"01":(r<2?["","33","88"]:["","40","91"])[j]).padStart(3,'0'):pad(n),x+3,z+h+42,24,true,accent,false,true);
        label(ius?["収納","開口","引き出し"][j]:(k==="4030"&&n===8?"脚を開いて降下":step[n-1]),x+73,z+h+42,26);
    }
 }
 const y=H-78;
 rect(left,y,W-2*left,2,"#c9cfd1");
 label(ius?"各図の数字は動作のコマ番号。閉殻を載せた検証版。":"形状検討用　　各図は個別に拡大。寸法の比較には使用しない。",left,y+48,24,true,secondary);
 label(ius?"72IUS     /     DOCK r01":"72TS"+k+"     /     r10",W-left,y+48,24,true,accent,true,true);
 const name=ius?"72IUS-Dock":"72TS"+k,filename=p(ref,name+".png");
 const bytes=canvas.toBuffer("image/png");
 fs.writeFileSync(filename,bytes);
 fs.writeFileSync(p(ref,name+".json"),JSON.stringify({files,sha:sha(bytes)},null,2)+"\n");
 console.log(name,W,H,sha(bytes).slice(0,12));
}
(async()=>{for(const k of process.argv[2].split(","))await page(k)})().catch(e=>{console.error(e);process.exitCode=1});

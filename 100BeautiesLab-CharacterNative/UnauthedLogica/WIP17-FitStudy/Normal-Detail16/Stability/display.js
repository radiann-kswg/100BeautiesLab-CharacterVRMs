"use strict";
const $ = id => document.getElementById(id);
const ids = "89 124 189 05 06 82 93 181 381 182 382 ID1 LD1 LE2 LR1 LR3".split(" ");
const unitsById = window.units;
let current = ids.includes(location.hash.slice(1)) ? location.hash.slice(1) : "189";
const mm = value => (1000*value).toFixed(1);
const a = (link,text) => '<a href="'+link+'">'+text+'</a>';
const button = id => '<button type="button" data-unit="'+id+'">'+id+'</button>';
const names = {shove:"逆振り始動",buzz:"4 Hz 旋回始動",pump:"3 Hz 旋回始動",burst:"長い押し出し",snap:"短い押し出し",glide:"連続制御",hold:"原位置保持"};
let pair;
function cells(values) {
    return '<tr>'+values.map(x=>'<td>'+x+'</td>').join('')+'</tr>';
}
function summary(n) {
    const u = unitsById[n];
    const runs = (u.fixed?u.linked:u.trials).filter(r=>r.direction);
    const old = runs.filter(r=>r.method==="old"), now = runs.filter(r=>r.method==="active");
    const compare = fn => [old,now].map(fn).join(" → ");
    const mean = k => compare(arr=>mm(arr.reduce((s,r)=>s+r[k],0)/arr.length));
    return cells([button(n),u.c.coarse.transientBefore+" → "+(u.fixed?u.fixed.transient[2]:u.c.coarse.transientAfter),
        compare(arr=>arr.filter(r=>r.forward>=.5).length+"/6"),mm(Math.min(...now.map(r=>r.forward))),mean("maxZ"),mean("tailTravel")]);
}
function frame() {
    const src=($("hull").value==="linked"?"Locked/":"")+"Playback/"+current+"-F"+$("view").value+".png";
    $("photo").href=src;
    $("frame").src=src;
    $("frame").alt=current+"　Unity F"+$("view").value;
}
function select(id) {
    current=id;
    document.querySelectorAll("[data-unit]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.unit===id)));
    const u=unitsById[id], c=u.c, p=u.p, m="Models/"+id+"/";
    $("name").textContent=id;
    $("sha").textContent=c.sha.slice(0,12);
    $("files").innerHTML=u.models.map(f=>a(m+f,f.endsWith(".vrm")?"VRM":f.endsWith("-roll.json")?"転動":"変形")).join(" ");
    $("checks").textContent="通常姿の外周差 "+p.normalContourPixelsChanged+" px、色差 "+p.normalPixelsChanged+" px。変形往復の頂点復帰差 "+p.restoredVertexMm+" mm。既存の転動キーは最大 "+p.rollMaxMm.toFixed(2)+" mm 浮く。";
    $("store").innerHTML="動かした骨 "+c.joints.length+" 本、退避 "+c.windows+" 区間。<br>局所 1/32 刻み　<strong>"+c.fine.before+" → "+c.fine.after+" 組</strong><br>延べ "+c.fine.samplesBefore.toLocaleString()+" → "+c.fine.samplesAfter.toLocaleString()+" 件。<br>全体 1/4 刻み　"+c.coarse.before+" → "+c.coarse.after+" 組。";
    $("detail").replaceChildren();
    const items=["退避した骨　"+c.joints.join("、"),"全区間で解消した組数　"+c.coarse.cleared.length,
        ...c.coarse.cleared.map(k=>k.join(" × "))];
    for (const text of items) {
        const li=document.createElement("li");
        li.textContent=text;
        $("detail").append(li);
    }
    $("paths").innerHTML=a("Paths/"+id+".json","経路")+"　"+a(m+"audit.json","局所の記録")+"　"+a("Survey/"+id+".json","全区間");
    $("condition").textContent="総質量 "+u.mass+" kg　重り 6 kg　方位 "+u.phi+"°";
    $("lockedChoice").hidden=!u.linked.length;
    $("otherChoice").hidden=!u.alt.length;
    $("variant").hidden=!u.linked.length && !u.alt.length;
    if(!u[$("hull").value].length) $("hull").value="trials";
    if($("hull").value==="linked"){
        const r=u.fixed;
        $("sha").textContent=r.sha.slice(0,12);
        $("files").innerHTML=u.models.map(f=>a("Locked/"+id+"/"+f,f.endsWith(".vrm")?"VRM":f.endsWith("-roll.json")?"転動":"変形")).join(" ");
        $("checks").textContent="固定優先　外周差 "+r.contourDelta+" px。頂点復帰差 "+r.returnMm+" mm。変形時の最低点 "+r.low.toFixed(5)+" mm。";
        $("store").innerHTML="従来の固定組の最大ずれ<br><strong>"+r.before.toFixed(5)+" → "+r.after.toFixed(5)+" mm</strong><br>途中だけの交差　"+r.transient[0]+" → "+r.transient[2]+" 組<br>位置補正　最大 "+r.peakLift.toFixed(3)+" mm";
        $("detail").replaceChildren();
        for(const text of ["親を変更した骨　"+r.reparent+" 本","個別退避の取り消し　"+(r.restore.join("、")||"なし"),...r.mechanics.removed.map(t=>t.join(" × "))]){
            const li=document.createElement("li");li.textContent=text;$("detail").append(li);
        }
        $("paths").innerHTML=a("Locked/"+id+"/model.json","固定関係")+"　"+a("Locked/Survey/"+id+".json","全区間");
    }
    frame();
    compare();
}
function compare() {
    const sign=+$("direction").value, hz=sign ? +$("rate").value : 240;
    $("rate").disabled=!sign;
    if(!sign) $("rate").value="240";
    const alt=$("hull").value==="alt";
    const runs=unitsById[current][alt?"alt":"trials"].filter(r=>r.direction===sign && r.hz===hz);
    pair=["old",sign?"active":"hold"].map(m=>runs.find(r=>r.method===m));
    $("hint").textContent=alt?"前版と閉姿勢が一致する2機の別入力。120点の選び方で結果が変わるよ。":"";
    if($("hull").value==="linked")$("hint").textContent="骨の固定を優先した別版。接点を取り直し、同じ制御で再試験。";
    $("mode").textContent="改訂　"+names[pair[1].mode];
    const keys=sign ? [["x","5秒時点の前後変位　mm"],["maxZ","最大横ずれ　mm"],["brakeV","2.25秒の水平速度　mm/s"],["stopTravel","2.25〜5秒の道のり　mm"],["tailTravel","最後1秒の道のり　mm"],["tailSpeed","最後1秒の最高速度　mm/s"],["endSpeed","終了時の速度　mm/s"]] :
        [["peakX","前後の最大ずれ　mm"],["maxZ","最大横ずれ　mm"],["tailTravel","最後1秒の道のり　mm"],["endSpeed","終了時の速度　mm/s"]];
    $("scores").innerHTML=keys.map(([k,label])=>cells([label,...pair.map(r=>mm(r[k]))])).join("");
    $("note").textContent=sign?"横ずれは始動地点からの最大値。2.25秒は改訂制御が減速を強める時刻。5秒までの累積移動には微小な往復も含むよ。":"無指令で位置制御を切った対照の最大横ずれは "+mm(runs.find(r=>r.method==="neutral").maxZ)+" mm。原位置保持は走行後のブレーキとは別の試験だよ。";
    plot();
}
function plot() {
    const graph=$("graph").value, index=+$("time").value;
    const xy=graph==="xz", vel=graph==="v";
    const data=pair.map(r=>r.points.map(([x,z,s],i)=>[xy?x:i/20,vel?s:z]));
    const xs=data.flat().map(p=>p[0]), ys=data.flat().map(p=>Math.abs(p[1]));
    const grid=xy?Math.max(10,Math.ceil((Math.max(...xs)-Math.min(...xs))/50)*10):1;
    const l=xy?Math.floor(Math.min(...xs)/grid)*grid:0;
    const h=xy?Math.max(l+grid,Math.ceil(Math.max(...xs)/grid)*grid):5;
    const v=Math.max(10,Math.ceil(Math.max(...ys)/10)*10);
    const x=a=>65+(a-l)/(h-l)*568;
    const y=a=>vel?228-188*a/v:134-94*a/v;
    const line=(x1,y1,x2,y2,c)=>'<line x1="'+x1+'" x2="'+x2+'" y1="'+y1+'" y2="'+y2+'" stroke="'+c+'"/>';
    const text=(x,y,s,anchor="middle")=>'<text x="'+x+'" y="'+y+'" text-anchor="'+anchor+'" fill="#445e69" font-size="13">'+s+'</text>';
    let svg=text(6,18,vel?"水平速度　mm/s":"横変位　mm","start")+text(629,272,xy?"前後変位　mm":"経過時間　秒","end");
    for (let i=l;i<=h;i+=grid)svg+=line(x(i),32,x(i),228,i?"#dce4ea":"#92a8b3")+text(x(i),246,i);
    for (let i=vel?0:-2;i<=2;i++)svg+=line(65,y(i*v/2),633,y(i*v/2),i?"#dce4ea":"#92a8b3")+text(53,y(i*v/2)+4,i*v/2,"end");
    if(!xy && pair[1].direction)svg+=line(x(2.25),31,x(2.25),228,"#9b6809")+text(x(2.25),19,"減速強化");
    data.forEach((t,j)=>{
        const ink=j?"#067670":"#b05024", pts=t.map(p=>x(p[0]).toFixed(1)+","+y(p[1]).toFixed(1)).join(" ");
        svg+='<polyline fill="none" stroke="'+ink+'" stroke-width="2.6" stroke-linejoin="round" '+(j?"":'stroke-dasharray="6 4"')+' points="'+pts+'"/>';
        svg+='<circle r="5" fill="'+ink+'" stroke="white" cx="'+x(t[index][0])+'" cy="'+y(t[index][1])+'"/>';
    });
    $("plot").innerHTML=svg;
    $("now").textContent=(index/20).toFixed(2)+" 秒";
    $("readout").textContent=pair.map((r,j)=>{
        const [x,z,s]=r.points[index];
        return (j?"改訂 ":"従来 ")+x.toFixed(0)+" / "+z.toFixed(0)+" mm　"+s.toFixed(0)+" mm/s";
    }).join("　｜　");
}
$("list").innerHTML=ids.map(button).join("");
$("all").innerHTML=ids.map(summary).join("");
document.querySelectorAll("[data-unit]").forEach(b=>b.onclick=()=>{
    history.replaceState(null,"","#"+b.dataset.unit);
    $("hull").value=unitsById[b.dataset.unit].fixed?"linked":"trials";
    select(b.dataset.unit);
    if(b.closest("table"))$("list").scrollIntoView();
});
$("view").onchange=frame;
for(const id of ["direction","rate"])$(id).onchange=compare;
$("hull").onchange=()=>select(current);
$("time").oninput=plot;
$("graph").onchange=plot;
$("hull").value=unitsById[current].fixed?"linked":"trials";
select(current);

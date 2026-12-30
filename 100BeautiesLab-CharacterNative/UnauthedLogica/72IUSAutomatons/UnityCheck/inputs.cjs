// Offline, read-only audit. --stage is used only by run-unity.ps1 after acquiring the project.
'use strict';
const fs = require('node:fs'), path = require('node:path'), assert = require('node:assert/strict');
const sha = bytes => require('node:crypto').createHash('sha256').update(bytes).digest('hex');
const base = path.dirname(__dirname);
const root = path.resolve(base, '../../..');
const project = path.join(root, '.cache/pr8-core35/Project');
const common = '100BeautiesLab-CharacterVRM/UnauthedLogica';
const assets = path.join(root, 'Assets', common);
const staging = path.join(project, 'Assets/IUS72Check');
const [scope = 'All', option] = process.argv.slice(2);
assert(!option || option === '--stage');
const raw = fs.readFileSync(path.join(base, 'models.json'));
const release = JSON.parse(fs.readFileSync(path.join(__dirname,'armed-r02.json')));
assert.equal(sha(raw),release.modelsSHA256);
const manifest = JSON.parse(raw);
const versions = {Normal:{8214:'WIP-IUS350-r03',8216:'WIP-IUS350-r03',6264:'WIP-IUS350-r02',62256:'WIP-IUS350-r02'}, Armed:'WIP-IUS350-r02'};
assert.deepEqual(manifest.versions,versions);
assert.equal(manifest.version,'WIP-IUS350-r03');
// Triangles, joints, weighted joints, materials. Independently pinned to the verified release.
const normalCounts = {"8214": [235634, 81, 62, 9], "8216": [270284, 135, 116, 9], "6264": [261698, 148, 129, 9], "62256": [284068, 151, 132, 9]};
const heights = {8214:[610,2060],8216:[560,1390],6264:[590,1400],62256:[590,1440]};
const units = scope === 'All' ? ['8214','8216','6264','62256'] : [scope];
const files = new Map();
let values=0, vertices=0, keys=0, lights=0;
function read(entry, asset=true) {
    const b = fs.readFileSync(path.join(base,entry.file));
    assert.equal(sha(b),entry.sha256,entry.file);
    if (asset) {
        const original = path.join(assets,'72IUSAutomatons',entry.file.replace(/^Armed\/r02\//,'Armed/'));
        assert.equal(sha(fs.readFileSync(original)),entry.sha256,original);
        const name=path.basename(entry.file);
        const rev=versions.Normal[name.slice(5, name.indexOf('-'))]?.slice(-3);
        files.set(name.includes('-Armored-')?'armed-r02/'+name:name.endsWith('-Normal-WIP.vrm')?rev+'/'+name:name,[original,entry.sha256]);
    }
    return b;
}
function inspect(id, armed) {
    const model='72IUS'+id+(armed?'-Armored':'-Normal');
    const m=manifest.models.find(x=>x.model===model), ref=JSON.parse(read(m.inspection,false));
    assert.equal(ref.model,model);
    assert.equal(m.version,armed?versions.Armed:versions.Normal[id]);
    assert.equal(ref.version,m.version);
    assert.equal(ref.files[path.basename(m.vrm.file)],m.vrm.sha256);
    assert.equal(ref.source,m.source.sha256);
    read(m.source,false);
    if(armed){
        const normal=manifest.models.find(x=>x.unit===m.unit && x.form==='Normal');
        if(versions.Normal[id].endsWith('r03')){
            const fit=JSON.parse(read(normal.dock,false));
            assert.equal(fit.candidateSHA256,ref.fit.candidateSHA256);
            assert.equal(fit.radiusMm<175,true);
            ref.fit=fit;
        }
        assert.equal(ref.movingPairs,0);assert.equal(ref.frames,301);
        assert.equal(ref.fit.fullReturnExact,true);
        assert.equal(ref.fit.ringContactSites,72);
        assert(ref.fit.supportSpanMm.every(x=>x>71 && x<72));
        assert(ref.fit.supportingPlaneMarginsMm.every(x=>x>0 && x<.001));
        assert(ref.fit.clearanceLowerMm>0 && ref.fit.ringCrossings===0);
        assert.equal(ref.fit.normalSHA256,manifest.models.find(x=>x.unit===m.unit && x.form==='Normal').vrm.sha256);
    }
    if (!armed) {
        const mark=JSON.parse(read(m.stamp,false));
        assert.equal(mark.blend,ref.source);
        assert.equal(ref.movingPairs,0);
        for(const f of [0,ref.frames-1])assert.equal(ref.readback[f].diameterMm.toFixed(1),'349.6');
    }
    assert.equal(Math.round(ref.heightMm),heights[id][+armed]);
    const b=read(m.vrm), end=20+b.readUInt32LE(12), bin=end+8;
    assert.equal(b.toString('ascii',0,4),'glTF'); assert.equal(b.readUInt32LE(8),b.length);
    const g=JSON.parse(b.toString('utf8',20,end)), ext=g.extensions.VRMC_vrm;
    assert.equal(ext.specVersion,'1.0'); assert.equal(ext.meta.name,model); assert.equal(ext.meta.version,m.version);
    const bones=g.skins[0].joints.map(i=>g.nodes[i].name);
    assert.equal(bones.length,ref.bones);assert.equal(new Set(bones).size,bones.length);
    assert.equal(Object.keys(ext.humanoid.humanBones).length,19);
    assert(g.nodes.every(n=>!n.scale && !n.matrix));
    function data(i, size, Type=Float32Array) {
        const a=g.accessors[i],v=g.bufferViews[a.bufferView];
        assert.equal(a.componentType,Type===Float32Array?5126:5123);
        assert(!v.byteStride && v.byteLength===a.count*size*Type.BYTES_PER_ELEMENT);
        return new Type(b.buffer,b.byteOffset+bin+v.byteOffset,size*a.count);
    }
    let triangles=0; const weighted=new Set();
    for(const p of g.meshes[0].primitives) {
        const a=p.attributes, j=data(a.JOINTS_0,4,Uint16Array), w=data(a.WEIGHTS_0,4);
        assert(!p.targets && j.length===w.length && w.length===4*g.accessors[a.POSITION].count);
        triangles+=g.accessors[p.indices].count/3;
        for(let k=0;k<w.length;k+=4) {
            assert(w[k]===1 && w[k+1]===0 && w[k+2]===0 && w[k+3]===0 && j[k]<bones.length);
            weighted.add(j[k]);vertices++;
        }
    }
    assert.equal(triangles,ref.triangles);assert(triangles<=(armed?250000:300000));
    assert.equal(weighted.size,ref.weightedBones);
    const roles=armed?['tray','cycle','lights']:id.startsWith('6')?['motion','steer-motion']:['motion'];
    assert.deepEqual(m.motions.map(x=>x.role),roles);
    const clips=[];
    for(const entry of m.motions) {
        assert.equal(entry.version,m.version);
        assert.equal(ref.files[path.basename(entry.file)],entry.sha256);
        const role=entry.role, c=JSON.parse(read(entry));
        assert.equal(c.model,model+(role==='steer-motion'?'-steer':''));
        assert.equal(c.fps,24); assert.equal(c.frames,['lights','cycle'].includes(role)?96:205);
        if(role==='lights'){
            assert.deepEqual(c.expressions,[]);assert.deepEqual(c.weights,Array.from({length:96},()=>[]));
            lights+=c.frames;continue;
        }
        const name=({motion:'CoreDeploy','steer-motion':'Steering'})[role]||role;
        const anim=g.animations.find(a=>a.name===name);
        if(role==='tray'){
            const up=id.startsWith('6'), span=({8214:432,8216:540,6264:288,62256:288})[id];
            const track=(bone,r=false)=>c.tracks.find(t=>t.bone===bone && t.rotation===r).data;
            const z=track(up?'Dock.Tray':'DockTray');
            const open=up?track('Dock.Hatch',true):track('DockLeaf.L');
            assert(bones.includes('DockSocket'));
            for(let f=0;f<205;f++){
                const key=Math.min(f+1,205-f);
                function ease(a,b){const t=Math.min(1,Math.max(0,(key-a)/(b-a)));return t*t*(3-2*t);}
                const travel=span*(up?ease(44,91):ease(37,88));
                assert(Math.abs(1000*(z[2]-z[3*f+2])-travel)<.001);
                if(up)assert(Math.abs(Math.abs(open[4*f])-Math.sin(Math.PI/4*ease(5,40)))<.000002);
                else for(const side of ['L','R']){
                    const x=track('DockLeaf.'+side);
                    assert(Math.abs(1000*(x[3*f]-x[0])-(side==='L'?-190:190)*ease(4,33))<.001);
                }
            }
        }
        assert.equal(c.tracks.length,2*(bones.length-19));assert.equal(anim.channels.length,c.tracks.length);
        const used=new Set();
        for(const ch of anim.channels) {
            const sm=anim.samplers[ch.sampler], t=ch.target, r=t.path==='rotation', n=r?4:3;
            assert(t.node>=19 && (r || t.path==='translation'));
            const tr=c.tracks.find(x=>x.bone===bones[t.node] && x.rotation===r);
            assert(tr && !used.has(tr));used.add(tr);
            const times=data(sm.input,1), a=data(sm.output,n);
            assert.equal(times.length,c.frames);assert.equal(a.length,c.frames*n);assert.equal(a.length,tr.data.length);
            const sign=r?[1,-1,-1,1]:[-1,1,1];
            for(let f=0;f<c.frames;f++){
                assert(times[f]===Math.fround(f/24));
                let norm=0;
                for(let i=0;i<n;i++){
                    const k=f*n+i, v=a[k];
                    assert(Number.isFinite(v) && v===Math.fround(tr.data[k])*sign[i],model+' '+name+' '+tr.bone);
                    if(role==='motion' && f>=88)assert(v===a[(f<118?87:204-f)*n+i]);
                    if(role==='tray')assert(v===a[(204-f)*n+i]);
                    if(role==='steer-motion' && f>=96)assert(v===a[i]);
                    norm+=v*v;values++;
                }
                if(r)assert(Math.abs(norm-1)<2e-6);
            }
        }
        const source=Array.from({length:c.frames},(_,i)=>{
            if(armed)return i+1+(role==='tray'?(id.startsWith('6')?0:96):(id.startsWith('6')?205:0));
            if(role==='steer-motion')return 88+Math.min(i,96);
            if(role==='motion' && id.startsWith('6'))return i<88?i+1:i<117?88:i+67;
            return i+1;
        });
        clips.push({role,name,frames:c.frames,source,heights:source.map(f=>ref.readback[f-1].heightMm)});
        keys+=c.frames;
    }
    const materials=g.materials.map(mat=>({name:mat.name,
        rgb:mat.emissiveFactor.map(x=>x*(mat.extensions?.KHR_materials_emissive_strength?.emissiveStrength??1))}));
    if (armed) {
        assert.deepEqual([triangles,bones.length,weighted.size,materials.length],release.counts[id]);
        assert.equal(ref.materials,materials.length);
        assert.equal(release.vrm[id],m.vrm.sha256);
    } else if(!armed) {
        assert.deepEqual([triangles,bones.length,weighted.size,materials.length],normalCounts[id]);
        assert.equal(materials.length,ref.materials);
        assert.deepEqual(g.materials.map(x=>x.name),['Indigo enamel','Input','Midnight glass','Polished edge','Porcelain','Selection','Silver','Tempered steel','Through']);
    }
    console.log(model,m.version, 'tri',triangles,'bones',bones.length,'materials',materials.length,
                'mm',ref.heightMm.toFixed(3),ref.diameterMm?.toFixed(3)??'',clips.map(x=>x.name+'='+x.frames).join(' '));
    return {id,model,version:m.version,armed,bones,weighted:weighted.size,triangles,materials,clips,height:heights[id][+armed]};
}
const packages=JSON.parse(fs.readFileSync(path.join(project,'Packages/packages-lock.json'))).dependencies;
const urp=packages['com.unity.render-pipelines.universal'].version, vrm=packages['com.vrmc.vrm'].version;
assert.equal(urp,'17.7.0');assert(vrm.endsWith('#v0.131.5'));
for(const rel of ['AutomatonDeployment.cs','StampStudy/ArmedMotion.cs']){
    assert.equal(sha(fs.readFileSync(path.join(project,'Assets',rel))),sha(fs.readFileSync(path.join(assets,path.basename(rel)))),rel);
}
const items=units.flatMap(id=>[inspect(id,false),inspect(id,true)]);
console.log({files:files.size,vertices,keys,lights,values,urp,vrm});
if(option==='--stage'){
    // This assembly has the additional UniGLTF.Utils reference required by ImmediateCaller.
    // The common sources are byte-for-byte copies, never edited in either project.
    for(const name of ['ArmedMotion.cs','AutomatonDeployment.cs']){
        const file=path.join(assets,name);
        files.set(name,[file,sha(fs.readFileSync(file))]);
    }
    const definition=path.join(__dirname,'IUS72Check.asmdef.txt');
    files.set('IUS72Check.asmdef',[definition,sha(fs.readFileSync(definition))]);
    const source=path.join(__dirname,'IUS72Probe.cs.txt');
    files.set('IUS72DockR03.cs',[source,sha(fs.readFileSync(source))]);
    fs.mkdirSync(path.join(staging,'armed-r02'),{recursive:true});
    fs.mkdirSync(path.join(staging,'r02'),{recursive:true});
    fs.mkdirSync(path.join(staging,'r03'),{recursive:true});
    const hashes=Object.fromEntries([...files].map(([name,[,hash]])=>[name,hash]));
    for(const [name,[file,hash]] of files) {
        const dst=path.join(staging,name);
        if(!fs.existsSync(dst))fs.copyFileSync(file,dst,fs.constants.COPYFILE_EXCL);
        assert.equal(sha(fs.readFileSync(dst)),hash,'Staged file differs: '+dst);
    }
    fs.writeFileSync(path.join(process.env.IUS72_WORK,'inputs.json'),JSON.stringify({items,hashes,urp,vrm},null,2),{flag:'wx'});
}

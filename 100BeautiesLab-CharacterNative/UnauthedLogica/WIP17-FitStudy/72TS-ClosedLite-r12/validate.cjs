const fs=require('node:fs'), path=require('node:path');
const {validateBytes}=require('gltf-validator');
(async function(){
 for(const k of ['4030','4052']){
    const data=fs.readFileSync(path.join(process.argv[2],k,'ball.glb'));
    const {issues}=await validateBytes(new Uint8Array(data),{uri:'ball.glb',maxIssues:0,writeTimestamp:false});
    console.log(k,issues.numErrors,issues.numWarnings,issues.numInfos);
    if(issues.numErrors || issues.numWarnings)throw Error(JSON.stringify(issues.messages.filter(x=>x.severity<2).slice(0,4)));
 }
})().catch(e=>{console.error(e);process.exitCode=1;});

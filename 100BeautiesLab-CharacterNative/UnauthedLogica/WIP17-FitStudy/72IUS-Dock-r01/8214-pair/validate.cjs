const fs=require('fs'),path=require('path'),crypto=require('crypto');
const dir=process.argv[2], name=fs.readdirSync(dir).find(f=>f.endsWith('.vrm'));
const bytes=fs.readFileSync(path.join(dir,name));
require('gltf-validator').validateBytes(new Uint8Array(bytes),{uri:name,maxIssues:80}).then(result=>{
 const {numErrors,numWarnings,messages}=result.issues;
 console.log(name,numErrors,numWarnings,messages.filter(m=>m.severity<2).slice(0,3));
 fs.writeFileSync(path.join(dir,'gltf.json'),JSON.stringify({name,sha256:crypto.createHash('sha256').update(bytes).digest('hex'),version:result.validatorVersion,issues:result.issues},null,2)+'\n');
 if(numErrors||numWarnings)process.exitCode=1;
}).catch(e=>{console.error(e);process.exitCode=1});

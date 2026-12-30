const fs = require("node:fs"), path = require("node:path");
const {validateBytes} = require("gltf-validator");
(async () => {
 for (const k of ["4030","4052"]) for (const file of ["ball.glb","CoreDeploy.glb"]) {
   const data=fs.readFileSync(path.join(__dirname,k,file));
   const {issues}=await validateBytes(new Uint8Array(data),{uri:file,maxIssues:0,writeTimestamp:false});
   console.log(k,file,issues.numErrors,issues.numWarnings,issues.numInfos);
   if(issues.numErrors||issues.numWarnings) throw new Error(JSON.stringify(issues.messages.filter(m=>m.severity<2).slice(0,3)));
 }
})().catch(e=>{console.error(e);process.exitCode=1});

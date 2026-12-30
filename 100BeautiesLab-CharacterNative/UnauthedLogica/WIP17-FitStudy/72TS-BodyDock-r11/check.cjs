"use strict";
const fs=require("node:fs"), path=require("node:path");
const {validateBytes}=require("gltf-validator");
const args=process.argv.slice(2);
(async()=>{
  for(const k of args.slice(2)){
    const out={};
    for(const name of ["dock.glb","72TS"+k+"-Armored-WIP.vrm"]){
      const data=fs.readFileSync(path.join(args[0],k,name));
      const result=await validateBytes(new Uint8Array(data),{uri:name,writeTimestamp:false,maxIssues:0});
      const {numErrors,numWarnings,numInfos,numHints,messages}=result.issues;
      out[name]={numErrors,numWarnings,numInfos,numHints,validator:result.validatorVersion,
        sha:require("node:crypto").createHash("sha256").update(data).digest("hex")};
      console.log(k,name,numErrors,numWarnings);
      if(numErrors||numWarnings)throw Error(JSON.stringify(messages.filter(x=>x.severity<2).slice(0,4)));
    }
    fs.writeFileSync(path.join(args[1],k,"validator.json"),JSON.stringify(out,null,2)+"\n",{flag:"wx"});
  }
})().catch(e=>{console.error(e);process.exitCode=1;});

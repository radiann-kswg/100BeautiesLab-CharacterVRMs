"use strict";
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const validator = require("gltf-validator");
async function check(unit) {
    if (!["4030", "4052"].includes(unit)) throw new Error("Expected 4030 or 4052");
    const folder = process.argv[3] || path.join(__dirname, unit);
    const assembly = path.join(__dirname, "../72TS-ArmorCore-r12", unit);
    const support = JSON.parse(fs.readFileSync(path.join(folder,"support.json"),"utf8"));
    const out = [];
    for(const [file, expected] of [
        [path.join(folder,"72TS"+unit+"-Normal-r14-WIP.vrm"),support.vrm],
        [path.join(folder,"CoreDeploy.glb"),support.motion], [path.join(folder,"ball.glb"),support.ball],

    ]) {
        const name = path.basename(file);
        const bytes = fs.readFileSync(file);
        const sha = crypto.createHash("sha256").update(bytes).digest("hex");
        if(sha !== expected) throw new Error("Input changed: "+name);
        const report = await validator.validateBytes(new Uint8Array(bytes),{uri:name,writeTimestamp:false,maxIssues:0});
        const {numErrors,numWarnings,numInfos,numHints,messages} = report.issues;
        const codes = {};
        for (const {code} of messages) codes[code] = (codes[code] || 0) + 1;
        out.push({name,sha,version:validator.version(),numErrors,numWarnings,numInfos,numHints,codes});
        console.log(unit,name,numErrors,numWarnings,numInfos,numHints);
        if (numErrors || numWarnings) throw new Error(JSON.stringify(messages.filter(m=>m.severity<2).slice(0,5)));
    }
    const dest = path.join(folder,"gltf.json");
    const json = JSON.stringify(out,null,2)+"\n";
    if(!fs.existsSync(dest)) fs.writeFileSync(dest,json,{flag:"wx"});
    else if(fs.readFileSync(dest,"utf8").replace(/\r\n/g,"\n")!==json) throw new Error("Outdated report");
}
check(process.argv[2]).catch(e=>{console.error(e);process.exitCode=1;});

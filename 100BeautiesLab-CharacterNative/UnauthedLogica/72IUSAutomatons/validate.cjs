// Run with NODE_PATH pointing to the local gltf-validator installation.
const fs = require('node:fs'), path = require('node:path'), crypto = require('node:crypto');
const validator = require('gltf-validator');
(async () => {
  const out = {};
  for (const id of ['8214','8216','6264','62256']) for (const form of ['Normal','Armed']) {
    const folder = path.join(__dirname, form, form==='Armed'?'r02':'', '72IUS'+id);
    const filename = '72IUS'+id+'-'+(form==='Normal'?'Normal':'Armored')+'-WIP.vrm';
    if (process.argv[2] && process.argv[2] !== id) continue;
    const buf = fs.readFileSync(path.join(folder,filename));
    const report = await validator.validateBytes(new Uint8Array(buf),{uri:filename,maxIssues:100});
    const issues = report.issues;
    console.log(filename, issues.numErrors, issues.numWarnings, issues.messages.filter(m=>m.severity<2).slice(0,3));
    out[filename] = {sha256:crypto.createHash('sha256').update(buf).digest('hex'),validator:report.validatorVersion,
      errors:issues.numErrors,warnings:issues.numWarnings,info:issues.numInfos, codes:[...new Set(issues.messages.map(m=>m.code))]};
    if(issues.numErrors || issues.numWarnings) process.exitCode=1;
  }
  if (!process.argv[2]) fs.writeFileSync(path.join(__dirname,'gltf-check.json'),JSON.stringify(out,null,2)+'\n');
})().catch(e=>{console.error(e);process.exitCode=1});

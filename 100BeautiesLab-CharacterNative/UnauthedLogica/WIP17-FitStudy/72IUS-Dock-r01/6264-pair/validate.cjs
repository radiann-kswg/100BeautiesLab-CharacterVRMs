const fs = require('node:fs'), path = require('node:path'), crypto = require('node:crypto');
const validator = require('gltf-validator');
(async () => {
  const id = process.argv[2];
  if (!['6264','62256'].includes(id)) throw Error('unit');
  const dir = path.join(__dirname,id);
  const name = '72IUS'+id+'-Armored-Dock-r01-WIP.vrm';
  const buf = fs.readFileSync(path.join(dir,name));
  const report = await validator.validateBytes(new Uint8Array(buf),{uri:name,maxIssues:100});
  const issues = report.issues;
  const result = {sha256:crypto.createHash('sha256').update(buf).digest('hex'),validator:report.validatorVersion,
    errors:issues.numErrors,warnings:issues.numWarnings,info:issues.numInfos,codes:[...new Set(issues.messages.map(m=>m.code))]};
  console.log(result);
  if(issues.numErrors || issues.numWarnings) throw Error(JSON.stringify(issues.messages.slice(0,3)));
  fs.writeFileSync(path.join(dir,'gltf-check.json'),JSON.stringify(result,null,2)+'\n');
})().catch(e=>{console.error(e);process.exitCode=1});

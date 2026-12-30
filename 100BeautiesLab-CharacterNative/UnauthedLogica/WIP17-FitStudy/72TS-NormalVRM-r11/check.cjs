// Read the exported buffers again with Khronos glTF Validator. No external URIs.
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const { createHash } = require("node:crypto");
const { validateBytes } = require("gltf-validator");

async function inspect(dir) {
  const unit = path.basename(dir);
  if (!["4030", "4052"].includes(unit)) throw new Error(dir);
  const inputs = fs.readdirSync(dir).filter(s => s.endsWith(".vrm") || s.endsWith("-SeatRelease.glb")).sort();
  if (inputs.length !== 2) throw new Error("Expected one VRM and one seat study.");
  const records = [];
  for (const name of inputs) {
    const b = fs.readFileSync(path.join(dir, name));
    const doc = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString("utf8"));
    if (doc.buffers.concat(doc.images || []).some(v => v.uri != null)) throw new Error(name + " contains an external buffer");
    const r = await validateBytes(new Uint8Array(b), { uri: name, maxIssues: 0, writeTimestamp: false });
    const { numErrors, numWarnings, numInfos, numHints, messages } = r.issues;
    const sha = createHash("sha256").update(b).digest("hex");
    const audit = JSON.parse(fs.readFileSync(path.join(dir, name.endsWith(".vrm") ? "readback.json" : unit + "-seat.json"), "utf8"));
    if (sha !== (audit.vrm || audit.sha)) throw new Error("Hash mismatch " + name);
    if (numErrors || numWarnings) throw new Error(JSON.stringify(messages.filter(x => x.severity < 2).slice(0,5)));
    const codes = {};
    for (const message of messages) codes[message.code] = (codes[message.code] || 0) + 1;
    records.push({name, sha, version:r.validatorVersion, numErrors, numWarnings, numInfos, numHints, codes});
    console.log(name, sha.slice(0,12), numErrors, numWarnings, numInfos, numHints);
  }
  const f = path.join(dir, "gltf.json"), text = JSON.stringify(records, null, 2) + "\n";
  if (!fs.existsSync(f)) fs.writeFileSync(f, text, {flag:"wx"});
  if (fs.readFileSync(f, "utf8") !== text) throw new Error("Different prior report " + f);
}
(async () => {
  if (process.argv.length < 3) throw new Error("Provide one or both unit folders.");
  for (const dir of process.argv.slice(2)) await inspect(path.resolve(dir));
})().catch(e => { console.error(e); process.exitCode=1; });

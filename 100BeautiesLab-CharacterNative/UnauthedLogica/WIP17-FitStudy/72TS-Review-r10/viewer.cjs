const fs=require('node:fs'),path=require('node:path');
let doc=fs.readFileSync(path.join(__dirname,'viewer.html.in'),'utf8');
for(const k of ['4030','4052']){
 const bin=fs.readFileSync(path.join(__dirname,'72TS'+k+'-SeatRelease.glb'));
 doc=doc.replace('__'+k+'__',bin.toString('base64'));
}
fs.writeFileSync(path.resolve(process.argv[2]||path.join(__dirname,'index.html')),doc);

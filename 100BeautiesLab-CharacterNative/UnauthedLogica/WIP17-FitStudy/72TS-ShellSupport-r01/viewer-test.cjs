// No browser or external network. Decode the same embedded bytes and pose texture as WebGL.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const code=fs.readFileSync(path.join(__dirname,'index.html'),'utf8').split('<script>')[1].split('</script>')[0];
const results=JSON.parse(fs.readFileSync(path.join(__dirname,'readback.json'),'utf8'));
new Function(code);
const get=new Function(code.split('const vs=')[0]+';return {sources,parse}');
const {sources,parse}=get();
async function check(k){
 const state=await parse(sources[k].glb);
 const {poses,vertices,indices,frames}=state;
 const n=poses.length/frames/12;
 const ref=results.find(r=>r.key===k);
 assert.equal(frames,698);assert.equal(ref.meshes,n-1);
 assert.equal(ref.triangles,indices.length/3);
 assert.equal(vertices.length%17,0);
 assert.equal(Math.max(...state.texture.subarray(0,4)),137);
 for(const a of indices)assert(a<vertices.length/17);
 for(const a of vertices)assert(Number.isFinite(a));
 for(let i=1;i<n;i++)for(let t=0;t<frames;t++) {
    for(let u=0;u<3;u++)for(let v=0;v<4;v++){
       const j=((3*i+u)*frames+t)*4+v;
       assert.equal(poses[j],poses[j+(frames-1-2*t)*4]);
    }
    const j=((i*3+1)*frames+t)*4;
    assert(Math.abs(Math.hypot(...poses.subarray(j,j+4))-1)<1e-5);
 }
 const flags=new Set();
 for(let j=0;j<vertices.length;j+=17)flags.add(vertices[j+15]);
 assert.deepEqual([...flags].sort(),[0,1,2,3]);
 console.log(k,ref.triangles,sources[k].metrics,'PASS');
}
(async()=>{for(const k of Object.keys(sources))await check(k)})().catch(e=>{console.error(e);process.exitCode=1});

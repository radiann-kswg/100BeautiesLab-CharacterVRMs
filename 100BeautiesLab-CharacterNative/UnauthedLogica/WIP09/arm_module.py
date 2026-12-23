"""Attach Claude's 181 experiment to the native VRM channels using real pivot transforms."""
from source_parts import SourceParts
from mathutils import Quaternion
module=SourceParts('7274IS181-arm-module.glb')
machined=np.load(base.parent/'Skins'/'ArmRelief.npz')
nodes=module.doc['nodes']
anim=module.doc['animations'][0]
parents={c:i for i,n in enumerate(nodes) for c in n.get('children',[])}
samples={}
for ch in anim['channels']:
    sampler=anim['samplers'][ch['sampler']]
    assert ch['target']['path'] in ('translation','rotation')
    assert np.allclose(module.fetch(sampler['input']).ravel()*24,np.arange(88))
    samples[ch['target']['node'],ch['target']['path']]=module.fetch(sampler['output'])
convert=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
def attachment(i,f):
    node=nodes[i];j=min(f,206-f,88)-1
    q=samples[i,'rotation'][j]
    r=Quaternion((q[3],q[0],q[1],q[2])).normalized().to_matrix().to_4x4()
    v=samples[i,'translation'][j] if (i,'translation') in samples else node['translation']
    here=T(Vector(v))@r
    if i in parents:return attachment(parents[i],f)@here
    host=source_tracks['core frame '+('B' if '.L.' in node['name'] else 'A')]
    carrier=poses[f][host]@poses[1][host].inverted()
    return carrier@shift((0,1,2.1))@convert@here
for i in [3,2,1,0,7,6,5,4]:
    node=nodes[i];name=node['name']
    sw='left' if '.L.' in name else 'right'
    parent=sw+{'carriage':'UpperArm','pauldron':'Shoulder','plate':'Hand','forearm':'LowerArm'}[name.split('.')[-1]]
    final=attachment(i,88)
    pivot=final.translation*1000
    up(name,parent,pivot,pivot+V((0,0,12)),bones[parent][-1])
    for f in poses:poses[f][name]=attachment(i,f)@final.inverted()
    for j,p in enumerate(module.doc['meshes'][node['mesh']]['primitives']):
        v,tri=module.part(p)
        if f'p{i}_{j}' in machined:v,tri=machined[f'p{i}_{j}'],machined[f'f{i}_{j}']
        g=np.array(final)
        v=(v@g[:3,:3].T+g[:3,3])*1000
        mesh(name+' '+str(j),v,tri,module.doc['materials'][p['material']],name)


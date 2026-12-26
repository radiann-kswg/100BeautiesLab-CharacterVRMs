"""Static 7274IS225 r3 comparisons. VRM coordinates in mm, +Z forward, +Y up."""
from pathlib import Path
import hashlib, json, sys
import numpy as np
from PIL import Image, ImageDraw

here = Path(__file__).resolve().parent
r3 = here.parents[1]
cache = r3.parents[3]/'.cache/stance-feed225'
sys.path.insert(0, str(here.parent/'Ports'))
import render as r
from forms import Study, File, X, Y, Z, A, P, D, S, K, O

vrm = next((r3/'Axis/7274IS225').glob('*.vrm'))
eyes = [(0, 0, 1), (1, 0, 0), (.645, .265, 1)]
span = 1810


class Feed(Study):
    def __init__(self, stage):
        self.stage = stage
        self.strong = stage == 'B'
        self.groups = {'new': [], 'moved': []}
        self.arr, self.hide = [], []
        self.oldcount = self.removed = 0
        self.original()
        self.source_index = None
        if stage != 'r3':
            self.outlet()
            self.sides()
        self.data = np.vstack(self.arr).astype('f')
        self.raw = len(self.data)//3
        v = self.data[:, :3]
        self.bounds = np.stack([v.min(0), v.max(0)])
        for key in self.groups:
            self.groups[key] = np.vstack(self.groups[key])*.001 if self.groups[key] else np.empty((0, 3, 3))

    def original(self):
        m = File(vrm)
        self.palette = {q['name'][3:]: np.array(q['pbrMetallicRoughness']['baseColorFactor'][:3]) for q in m.doc['materials']}
        self.palette['Output'] = np.array([.015, .65, .72])
        records = json.loads((cache/'225.json').read_bytes())
        for node in m.nodes:
            if 'mesh' not in node:
                continue
            self.source_index = node['mesh']
            p, = m.doc['meshes'][node['mesh']]['primitives']
            a = p['attributes']
            j = m.get(a['JOINTS_0'])[:,0]
            assert j.max() == j.min() and np.allclose(m.get(a['WEIGHTS_0'])[:,0], 1)
            k = m.nodes[m.joints[j[0]]]['name']
            material = m.doc['materials'][p['material']]['name'][3:]
            ix = m.get(p['indices']).ravel()
            pos = m.get(a['POSITION'])[ix]*1000.
            normals = m.get(a['NORMAL'])[ix]
            labels = records[node['name']] if k != 'Core' else [('Core', 0, len(ix)//3)]
            assert sum(t[2] for t in labels)*3 == len(ix)
            for label, start, count in labels:
                self.source_label = label
                sl = slice(start*3, (start+count)*3)
                v = pos[sl].copy()
                moved = None
                if self.stage != 'r3' and k == 'chest':
                    if label.startswith(('Armor Magazine','Armor Shoulder','Armor Upper web','Armor Cheek seam',
                                         'Armor Sponson','Armor Blank insignia')) or (
                            label.startswith(('Armor Cooling slot','Armor Socket','Armor Hex')) and
                            abs(v[:,0].mean()) > 280 and v[:,1].min() > 800):
                        self.removed += count
                        continue
                    if label.startswith('Armor |'):
                        sign = np.sign(v[:,0].mean())
                        # Move the complete plate and all its inset lettering rigidly.
                        v += [sign*(116 if self.strong else 43), -14, (444 if self.strong else 430)-256]
                        moved = 'moved'
                self.push(v, normals[sl], material, moved)

    def outlet(self):
        # The roll path and five outlets retain their r3 axes. Clamp the fixed
        # guide ends to the chassis without a full slab between guide and shell.
        B = self.strong
        self.cross(P, [(0,1157,-156,195,12,7),(0,1161,-329,201,13,7)], axis='z')
        self.cross(D, [(0,1163,446,232,16,7),(0,1152,578,248,12,6)], axis='z')
        self.cross(A, [(0,1168,457,289,21,10),(0,1159,570,283,18,8),
                       (0,1142,694 if B else 645,243,7,5)], axis='z')
        for d in (-1,1):
            self.line(S, (d*287,1161,-212),(d*287,1242,-353),22,18)
            self.line(P, (d*290,1206,368),(d*290,1365,431),20,21)
            for y,z in [(1242,-353),(1365,431)]:
                self.pin(D, (d*314,y,z),36,38,d*X,12,5)
                self.pin(S, (d*321,y,z),22,9,d*X,12,3)
                self.pin(K, (d*323,y,z),10,4,d*X,6)
            self.cross(P, [(314,1200,226,45,69,12),(319,1211,392,44,76,17),
                           (290,1203,526,25,59,14),(272,1175,602,11,25,6)], d, 'z')
            # Separate the fixed brow from the line of driven carriers.
            self.panel(A, [(358,1173,303),(358,1270,341),(358,1274,395),
                           (358,1184,507),(358,1164,447)], 53,d,side=True,cut=6)
            self.panel(D, [(363,1203,361),(363,1243,382),(363,1202,450)], 18,d,side=True,cut=3)

    def sides(self):
        B = self.strong
        for d in (-1,1):
            # Hinge cover, below the return path. Leave the rear doors free.
            self.cross(D, [(246,789,81,29,90,16),(292,964,87,67,249,30),
                           (296,1152,57,52,257,19)],d)
            self.cross(P, [(294,826,124,40,117,16),(346,961,124,79,246,26),
                           (334,1110,91,77,306,26),(302,1181,78,28,268,20)],d)
            ref = 424 if B else 351
            tip = 444 if B else 430
            self.cross(A, [(ref,889,tip-58,61,54,12),(ref,945,tip-84,83,84,15),
                           (ref,1041,tip-96,83,96,15),(ref-18,1102,tip-94,62,69,12)],d)
            # Forward shoulder block tapers to a swept side edge.
            if B:
                self.cross(D, [(538,1143,-358,26,26,7),(505,1094,-149,58,90,16),
                               (465,1064,164,66,99,22),(427,1029,317,46,56,16)],d,'z')
                self.cross(A, [(607,1262,-481,29,19,8),(598,1191,-425,33,31,9),(585,1164,-393,40,31,10),(568,1151,-298,48,42,11),(551,1169,-239,54,69,14),
                               (494,1123,-54,97,104,26),(451,1112,162,104,118,25),
                               (403,1080,376,73,58,18),(357,1080,535,22,17,8)],d,'z')
                self.cross(P, [(436,940,-235,38,19,6),(455,915,-113,63,41,9),
                               (447,915,136,76,76,18),(417,937,304,44,38,9)],d,'z')
                self.line(S,(d*388,1082,-126),(d*298,1193,-289),27,26)
                self.panel(D,[(598,1044,81),(598,1064,128),(598,1122,64),(598,1165,-154),
                              (598,1109,-152)],64,d,side=True,cut=5)
                self.line(O,(d*599,1122,-68),(d*599,1081,58),6,6)
            else:
                self.cross(A, [(421,1157,-282,24,17,6),(420,1124,-109,54,69,13),
                               (409,1073,103,64,100,17),(372,1044,283,63,51,11),
                               (350,1053,392,18,17,6)],d,'z')
                self.line(S,(d*370,1092,-87),(d*293,1186,-287),25,22)
                self.panel(D,[(479,1019,103),(479,1052,155),(479,1135,26),
                              (479,1148,-99),(479,1110,-82)],45,d,side=True,cut=4)
                self.line(O,(d*480,1110,-33),(d*480,1061,95),5,5)


def render(fast):
    dest = cache if fast else here
    r.setup(750 if fast else 1664)
    rows, stats = [], {'sha256':hashlib.sha256(vrm.read_bytes()).hexdigest(),
                       'renderer': r.gl.info['GL_RENDERER'], 'directions':eyes, 'span_mm':span}
    for stage in ('r3', 'A', 'B'):
        f = Feed(stage)
        print(stage, f.raw, f.bounds, flush=True)
        if stage != 'r3':
            np.savez(cache/('225-'+stage+'.npz'), **f.groups)
        b, vao = r.buffer(f.data)
        row = [r.image(vao, eye, span) for eye in eyes]
        rows.append(row)
        stats[stage] = dict(triangles=f.raw, replaced=f.removed, new=len(f.groups['new']),
                            relocated=len(f.groups['moved']), bounds_mm=f.bounds.round(2).tolist())
        vao.release()
        b.release()
    (dest/'225-views.json').write_text(json.dumps(stats,indent=2)+'\n', encoding='utf8')
    sz = 430 if fast else 748
    for channel, mode in enumerate(('color', 'mask')):
        page = Image.new('RGB',(3*sz+210,3*sz+238),'white')
        dr = ImageDraw.Draw(page)
        dr.text((40,20),'7274IS225    /    5列の送り帯',font=r.face(42),fill='#172c40')
        dr.text((page.width-45,36),'武装姿　　'+('色と面' if not channel else '輪郭')+'　　　構えの検討画',font=r.face(26),fill='#376d77',anchor='rt')
        for j, c in enumerate(['正面','側面','斜め']):
            dr.text((124+(sz+16)*j+sz/2,94),c,font=r.face(24),fill='#182f46',anchor='mt')
        for i, row in enumerate(rows):
            y = 134+i*(sz+21)
            dr.text((54,y+24),['r3','A','B'][i],font=r.face(38),fill='#19576b',anchor='mt')
            for j, c in enumerate(row):
                page.paste(c[channel].resize((sz,sz),Image.Resampling.LANCZOS),(124+(sz+16)*j,y))
        dr.text((53,page.height-43),'r3　現行　　／　　A　低い前縁と短い肩　　／　　B　後ろへ流す肩と長い前縁',font=r.face(25),fill='#1e4157')
        page.save(dest/('225-'+mode+'.png'))

if __name__ == '__main__':
    render('--draft' in sys.argv)

"""確かめ終わった軽い版で、既存の武装姿VRMと配置台帳 models.json を差し替える。リポジトリの一番上で: python swap27.py <bus の場所>"""
import json, hashlib, shutil, pathlib, sys
B = pathlib.Path(sys.argv[1]); L = pathlib.Path("100BeautiesLab-CharacterNative/UnauthedLogica/models.json"); K = "100BeautiesLab-CharacterNative/UnauthedLogica/WIP18-Armed37/CoreLite/"
h = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest(); raw = L.read_bytes().decode("utf8"); nl = "\r\n" if "\r\n" in raw else "\n"; rows = {r["file"]: r for r in json.loads(raw)}
J = []
for l in filter(None, (B / "l27.txt").read_text(encoding="utf8").split("\n")):
    dst = "Assets/" + l.split("/Assets/")[1]; r = rows[dst]; src = B / "lite" / pathlib.Path(dst).name; assert h(dst) == r["sha256"] == h(r["source"]), dst; assert src.stat().st_size < pathlib.Path(dst).stat().st_size; J.append((dst, r, src))
assert len(J) == 27                                  # 全部を確かめてから書く
for dst, r, src in J:
    keep = K + pathlib.Path(dst).name; pathlib.Path(keep).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(src, keep); new = h(keep)
    old = f'"source": "{r["source"]}",\n  "sha256": "{r["sha256"]}"'.replace("\n", nl); k = raw.index(f'"file": "{dst}"'); j = raw.index(old, k); assert j - k < 300
    raw = raw[:j] + old.replace(r["source"], keep).replace(r["sha256"], new) + raw[j + len(old):]; shutil.copyfile(keep, dst); assert h(dst) == new
L.write_bytes(raw.encode("utf8")); assert all(h(x["file"]) == x["sha256"] for x in json.loads(raw) if x["file"] in {d for d, *_ in J}); print("swapped", len(J))

"""develop の新しい版から軽くし直した5機と、755IU-LD1 の動きを差し替え、台帳 models.json を直す。リポジトリの一番上で: python swap5.py <bus の場所>"""
import json, hashlib, shutil, pathlib, sys
B = pathlib.Path(sys.argv[1]); N = "100BeautiesLab-CharacterNative/UnauthedLogica/"; L = pathlib.Path(N + "models.json"); h = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
raw = L.read_bytes().decode("utf8"); nl = "\r\n" if "\r\n" in raw else "\n"; rows = {r["file"]: r for r in json.loads(raw)}; J = []
for u in ("7274IS82", "7274IS93", "7274IS225", "7274IS280", "755IU-LD1"):
    d = f"Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/{u.split('IS')[0] if 'IS' in u else '755IU'}Automatons/Armed/{u}/{u}-Armored-"
    J.append((d + "WIP.vrm", N + f"WIP18-Armed37/CoreLite/{u}-Armored-WIP.vrm", B / "lite5" / f"{u}-Armored-WIP.vrm"))
    if u == "755IU-LD1": J += [(d + s + ".json", N + f"WIP17-FitStudy/Armed-Followup/{u}/{u}-Armored-{s}.json", None) for s in ("tray", "cycle", "gatling", "twin")]
for d, s, _ in J: assert h(d) == rows[d]["sha256"] == h(rows[d]["source"]), d   # 全部を確かめてから書く
for d, s, new in J:
    if new: shutil.copyfile(new, s)
    r = rows[d]; old = f'"source": "{r["source"]}",\n  "sha256": "{r["sha256"]}"'.replace("\n", nl); j = raw.index(old, raw.index(f'"file": "{d}"')); raw = raw[:j] + old.replace(r["source"], s).replace(r["sha256"], h(s)) + raw[j + len(old):]; shutil.copyfile(s, d)
L.write_bytes(raw.encode("utf8")); assert all(h(x["file"]) == x["sha256"] == h(x["source"]) for x in json.loads(raw) if x["file"] in {d for d, *_ in J}); print("swapped", len(J))

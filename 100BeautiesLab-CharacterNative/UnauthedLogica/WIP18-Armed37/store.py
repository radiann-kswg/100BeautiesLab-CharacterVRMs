# 武装姿の VRM・動き・Blender 原本を <系列>/Armed|Docked/<機番>/ へ写し、ハッシュを files.json に残す。
# リポジトリの一番上で:  python .../WIP18-Armed37/store.py <作業場 .cache/new28> <隔離UnityのTrial> 240 241 ... dock
import sys, shutil, hashlib, json, pathlib
W, T = map(pathlib.Path, sys.argv[1:3]); N = pathlib.Path("100BeautiesLab-CharacterNative/UnauthedLogica"); A = pathlib.Path("Assets/100BeautiesLab-CharacterVRM/UnauthedLogica"); LOG = N / "WIP18-Armed37/files.json"
rows = json.loads(LOG.read_text(encoding="utf8")) if LOG.exists() else {}; sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def put(src, dst):
    assert src.stat().st_size > (2000 if src.suffix in (".vrm", ".blend") else 20), src
    dst.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(src, dst); h = sha(dst); assert h == sha(src); rows[dst.as_posix()] = h
for k in sys.argv[3:]:
    if k == "dock": u, form, tag, src, blend = "7274IS284-285", "Docked", "7274IS284-285-Docked", T, W / "rig28x.blend"
    else: u = ("72TS" if len(k) == 4 else "7274IS") + k; form, tag = "Armed", u + "-Armored"; src, blend = (T, None) if k in ("284", "285") else (W / "bus/vrm", W / f"bus/rig-{k}.blend")   # 284・285 の原本は合体の1つにまとまっている
    fam = "72TSAutomatons" if u.startswith("72TS") else "7274Automatons"
    for f in sorted(src.glob(tag + "-*")):
        if f.suffix in (".vrm", ".json") and not f.stem.endswith("-truth"): put(f, A / fam / form / u / f.name)
    if blend: put(blend, N / fam / form / u / f"{tag}-jointed.blend")
LOG.write_text(json.dumps(dict(sorted(rows.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n"); print(len(rows), "files")

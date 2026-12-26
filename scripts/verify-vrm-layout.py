"""Read-only checks for the WIP17 Unity and Blender trees. No Unity or network access."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ASSETS = Path("Assets/100BeautiesLab-CharacterVRM")
NATIVE = Path("100BeautiesLab-CharacterNative")
GUID = re.compile(rb"^guid: ([a-fA-F0-9]{32})\s*$", re.M)
REF = re.compile(rb"\bguid: ([a-fA-F0-9]{32})")
SERIES = {"7274Automatons": "7274IS", "755IUAutomatons": "755IU-"}
FORMS = ("Normal", "Armed")


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify(root):
    errors = []
    def check(ok, reason):
        if not ok:
            errors.append(str(reason))

    assets = root / ASSETS
    source = root / NATIVE / "UnauthedLogica"
    units = assets / "UnauthedLogica"
    refs = {}
    guids = {}
    for meta in assets.rglob("*.meta"):
        name = meta.with_suffix("")
        check(name.exists(), f"Orphan meta: {meta}")
        result = GUID.search(meta.read_bytes())
        if not result:
            errors.append(f"Missing GUID: {meta}")
            continue
        ident = result[1]
        check(ident not in guids, f"Duplicate GUID: {name} and {guids.get(ident)}")
        guids[ident] = name
        refs[name] = ident

    for location in (units, source):
        for sub in location.iterdir():
            check(not re.fullmatch(r"(7274IS\d+|755IU-\w+)", sub.name), f"Old location: {sub}")
    check(not (assets / "7274Automata").exists(), "Old 7274Automata directory exists")
    data = json.loads((source / "models.json").read_bytes())
    indexed = set()
    for row in data:
        dst, src = (root / row[k] for k in ("file", "source"))
        check(dst not in indexed, f"Duplicate manifest entry: {dst}")
        indexed.add(dst)
        for p in (dst, src):
            check(p.is_file() and digest(p) == row["sha256"], f"Missing file or SHA-256 mismatch: {p}")

    models = set()
    total = Counter()
    for family, prefix in SERIES.items():
        sets = []
        for form in FORMS:
            path = units / family / form
            native = source / family / form
            ids = {p.name for p in path.iterdir() if p.is_dir()}
            sets.append(ids)
            check(ids == {p.name for p in native.iterdir() if p.is_dir()}, f"Blender folders differ: {path}")
            for key in sorted(ids):
                check(key.startswith(prefix), f"Wrong family: {key}")
                armed = form == "Armed"
                tag = key + ("-Armored" if armed else "")
                base = path / key
                files = {p for p in base.iterdir() if p.suffix != ".meta"}
                for p in (path.parent, path, base, *files):
                    check(p in refs, f"No .meta: {p}")
                vrm = base / (tag + "-WIP.vrm")
                prefab = base / (tag + "-cycle.prefab")
                script = units / ("ArmedMotion.cs" if armed else "AutomatonDeployment.cs")
                clips = ["tray", "cycle", "lights"] if armed else ["motion"]
                if armed and key in ("755IU-LE2", "755IU-LR1", "755IU-LR3"):
                    clips.append("dock")
                if armed and key == "755IU-LD1":
                    clips.extend(["gatling", "twin"])
                if armed and key == "755IU-ID1":
                    clips.append("drive")
                links = {k: base / (tag + "-" + k + ".json") for k in clips}
                expected = {vrm, prefab, *links.values()}
                check(files == expected, f"Unexpected packet: {base} {files ^ expected}")
                original = native / key / (tag + "-jointed.blend")
                check(original.is_file(), f"Missing .blend: {original}")
                models.update([vrm, *links.values(), *(native / key).glob("*.blend")])
                if not prefab.is_file():
                    continue
                body = prefab.read_bytes()
                for label, file in dict(links, m_Script=script, m_SourcePrefab=vrm).items():
                    match = re.search(rb"^\s*" + label.encode() + rb":.*?guid: ([\da-f]{32})", body, re.M)
                    check(match and refs.get(file) == match[1], f"Incorrect {label} reference in {prefab}")
                total[family, form] += 1
        check(sets[0] == sets[1] and sets[0], f"Normal and Armed units differ: {family}")
    check(indexed == models, f"Manifest differs: {indexed ^ models}")
    print("Automatons:", dict(total), "manifest entries:", len(indexed))

    nt = assets / "NumberTales" / "Corefolder"
    native_nt = root / NATIVE / "NumberTales" / "Corefolder"
    for folder in (nt, native_nt):
        check(folder.is_dir(), f"Missing: {folder}")
        check(not any(folder.parent.glob("Corefolder-*")), f"Old folders under {folder.parent}")
        for vrm in folder.parent.rglob("*.vrm"):
            check(vrm.is_relative_to(folder), f"Outside Corefolder: {vrm}")
    vrms = list(nt.rglob("*.vrm"))
    check(bool(vrms), f"No VRMs in {nt}")
    for vrm in vrms:
        name = vrm.relative_to(nt).parts[0]
        check((native_nt / name).is_dir() and vrm in refs, f"Missing source folder or meta: {vrm}")
    # Only the ignored Unity dependencies are local. Package scripts, shaders etc.
    # have their own GUID namespaces and are not tested against this list.
    rules = (nt / ".gitignore").read_text(encoding="utf-8-sig").splitlines()
    deps = [nt / s[1:] for s in rules if s.startswith("/Corefolder-") and s.endswith(".asset")]
    used = set()
    prefabs = list(nt.rglob("*.prefab"))
    check(bool(prefabs), f"No prefabs in {nt}")
    for p in prefabs:
        used.update(REF.findall(p.read_bytes()))
        check(p in refs, f"Missing prefab meta: {p}")
    for dep in deps:
        check(dep.is_file() and refs.get(dep) in used, f"Missing or unreferenced dependency: {dep}")
    print(f"NumberTales: {len(prefabs)} prefabs, {len(deps)} local asset/meta pairs")
    for error in errors[:10]:
        print(error, file=sys.stderr)
    if errors:
        raise SystemExit(f"{len(errors)} layout error(s)")
    print("Layout OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    verify(parser.parse_args().root.resolve())

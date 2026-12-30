"""Compare a local training checkout with the recorded Unity playback inputs."""
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[3] / "Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/7274Automatons"


def verify(number, row):
    dock = number == "284-285"
    unit = "7274IS" + number
    form = "Docked" if dock else "Armored"
    directory = BASE / ("Docked" if dock else "Armed") / unit
    stem = f"{unit}-{form}-"
    model = directory / (stem + "WIP.vrm")
    with model.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != row["vrm"]:
            raise ValueError(f"{model.name} has changed or is a Git LFS pointer")
    expected = {"cycle", "tray", "lights"}
    if dock:
        expected.add("fuse")
    assert set(row["json_lf"]) == expected
    for suffix, digest in row["json_lf"].items():
        path = directory / f"{stem}{suffix}.json"
        raw = path.read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(raw).hexdigest() == digest, path.name
        obj = json.loads(raw)
        assert obj["fps"] == 24 and obj["model"] == unit + "-" + form, path.name
        if suffix == "fuse":
            assert obj["frames"] == 241 == (1 + row["frames"]) // 2
        if not dock and suffix in {"cycle", "lights"}:
            assert obj["frames"] == 96 == row["frames"] - 1
        if not dock and suffix == "lights":
            values = obj["weights"]
            assert len(values) == 96
            assert len(obj["expressions"]) == row["lights"]
            for j in range(row["lights"]):
                weights = [frame[j] for frame in values]
                assert math.isclose(min(weights), row["min_weights"][j], abs_tol=1e-5)
                assert math.isclose(max(weights), row["max_weights"][j], abs_tol=1e-5)
    assert 0 <= row["max_error"] < 1e-4 and 0 <= row["max_lamp_error"] < 1e-4
    if dock:
        assert row["frames"] == 481
        start, joined, end = row["core_y_difference_m"]
        assert abs(start - 1.381) < .001 and abs(joined - .545) < .001
        assert abs(start - end) < 1e-5
    else:
        assert 0 <= row["core_displacement_m"] < 1e-5


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable all checks")
    report = json.loads((HERE / "results.json").read_bytes())
    assert report["fps"] == 24 and len(report["units"]) == 21
    assert "284-285" in report["units"]
    for key, item in report["units"].items():
        verify(key, item)
    print("21 VRMs and 64 motion JSON files match the playback report.")

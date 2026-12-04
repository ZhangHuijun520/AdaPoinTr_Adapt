"""Run one DS-B phase with exact input bindings and fresh frozen output."""
import hashlib
import io
import json
import os
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cpr_ds_b_probe_v1 import probe, require
from cpr_ds_b_truth_v1 import evaluate


VISIBLE_KEYS = ("u", "f", "a", "r", "b", "historical_t", "historical_l")
FROZEN_KEYS = ("u", "f", "t", "l", "k", "eligible", "z", "states", "offsets", "ids", "b",
               "initial", "dynamic", "pairable", "lost", "final_lost", "alternatives",
               "replaceable", "m_capacity")
REFERENCE_KEYS = ("A1", "A1_area", "A1_is_J")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def checked_path(value):
    p = Path(value)
    require(p.is_absolute() and p.resolve(strict=True) == p and p.is_file(), "exact input path")
    return p


def guard(inputs, output):
    allowed = set(inputs) | {output}

    def hook(event, args):
        if event == "open":
            name, _, flags = args
            if isinstance(name, int):
                raise PermissionError("descriptor open outside DS-B contract")
            path = Path(os.fsdecode(name)).resolve()
            write = flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)
            if write and (path != output or not flags & os.O_EXCL):
                raise PermissionError("outside exclusive DS-B output")
            if not write and path not in allowed:
                raise PermissionError("outside exact DS-B read paths")
        elif event in ("os.remove", "os.rename", "os.mkdir", "os.rmdir", "os.symlink", "os.link"):
            raise PermissionError("filesystem mutation outside DS-B contract")

    sys.addaudithook(hook)


def load(rec, keys, case_id):
    raw = Path(rec["path"]).read_bytes()
    require(len(raw) == rec["bytes"] and digest(raw) == rec["sha256"], "input bytes changed")
    with np.load(io.BytesIO(raw), allow_pickle=False) as archive:
        require(set(archive.files) == set(keys) | {"case_id"} and len(archive.files) == len(keys) + 1,
                "exact NPZ schema")
        require(archive["case_id"].shape == () and archive["case_id"].item() == case_id,
                "case identity mismatch")
        return {key: archive[key] for key in keys}


def run(mode, job):
    require(mode in ("visible", "truth"), "phase")
    names = ("visible",) if mode == "visible" else ("frozen", "reference")
    require(set(job) == set(names) | {"case_id", "output"}, "exact phase job schema")
    case_id = job["case_id"]
    require(isinstance(case_id, str) and 0 < len(case_id) <= 128, "case identity")
    inputs = []
    for name in names:
        rec = job[name]
        require(set(rec) == {"path", "bytes", "sha256"}, "exact file binding")
        inputs.append(checked_path(rec["path"]))
    out = Path(job["output"])
    require(out.is_absolute() and out.parent.resolve(strict=True) == out.parent and
            not os.path.lexists(out) and len(set(inputs)) == len(inputs), "fresh isolated output")
    # Warm up NPZ dependencies before the exact-read guard.
    warm = io.BytesIO()
    np.savez(warm, check=np.arange(1))
    warm.seek(0)
    with np.load(warm, allow_pickle=False) as fixture:
        require(fixture["check"].item() == 0, "NPZ startup")
    guard(inputs, out)
    if mode == "visible":
        values = probe(**load(job["visible"], VISIBLE_KEYS, case_id))
    else:
        frozen = load(job["frozen"], FROZEN_KEYS, case_id)
        ref = load(job["reference"], REFERENCE_KEYS, case_id)
        values = evaluate(frozen, ref["A1"], ref["A1_area"], ref["A1_is_J"])
    payload = io.BytesIO()
    np.savez(payload, case_id=np.asarray(case_id), **values)
    raw = payload.getvalue()
    with out.open("xb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    require(out.read_bytes() == raw, "frozen output readback")
    return dict(case_id=case_id, phase=mode, bytes=len(raw), sha256=digest(raw))


if __name__ == "__main__":
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
            "use isolated -I -B interpreter")
    print(json.dumps(run(sys.argv[1], json.load(sys.stdin)), allow_nan=False))

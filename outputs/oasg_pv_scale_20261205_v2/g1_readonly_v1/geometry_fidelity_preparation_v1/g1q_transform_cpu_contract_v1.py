"""Replay the exact SAP normalization/export statements on every PLY prefix."""

import hashlib
import json
from pathlib import Path
import sys
import textwrap

import numpy as np

from g1q_transform_v1 import ORIGINAL, SHARED, normalize, source_code, world_from_export_grid


def run(fixtures, upstream):
    files = json.loads((fixtures / "manifest.json").read_bytes())
    optim = upstream / "optim.py"
    source_code(optim)
    raw = optim.read_text(encoding="utf-8")
    forward = ORIGINAL + "            vertices -= center\n            vertices /= scale\n            vertices *= 0.9\n"
    if raw.count(forward) != 1 or "scale.cpu().numpy()*(1/0.9)" not in raw:
        raise AssertionError("upstream PLY normalization/export call changed")
    entry = compile(textwrap.dedent(forward.replace(ORIGINAL, SHARED)), "actual_SAP_PLY", "exec")
    export = ("                v = v * 2 - 1\n"
              "                if scale is not None:\n"
              "                    v *= scale\n"
              "                if center is not None:\n"
              "                    v += center\n")
    exporter = upstream / "optimization.py"
    export_hash = hashlib.sha256(exporter.read_bytes()).hexdigest()
    if export_hash != "19357347979542b4f4718fa71c0fbf6e9e557ede8b4517652a82dbed34afc408" or export not in exporter.read_text(encoding="utf-8"):
        raise AssertionError("upstream mesh export formula changed")
    restore = compile(textwrap.dedent(export), "actual_SAP_mesh_export", "exec")
    results = {}
    for name, case in files["cases"].items():
        center = np.array(case["optimization_center_mm"], dtype=np.float32)
        scale = np.float32(case["optimization_scale_mm_proposed"])
        hashes, errors, previous = {}, {}, None
        for count, item in case["inputs"].items():
            data = (fixtures / item["file"]).read_bytes()
            xyz = np.frombuffer(data.split(b"end_header\n", 1)[1], dtype="<f4").reshape(-1, 6)[:, :3]
            env = dict(_g1q_center=center, _g1q_scale=scale, vertices=xyz.copy())
            exec(entry, env)
            u = env["vertices"]
            np.testing.assert_array_equal(u, normalize(xyz, center, scale))
            if previous is not None:
                np.testing.assert_array_equal(u[:len(previous)], previous)
            previous = u
            unit = u.astype(np.float64) / 2 + .5
            inverse = dict(v=unit, center=center, scale=np.array([scale], dtype=np.float32) * (1 / .9))
            exec(restore, inverse)
            np.testing.assert_allclose(inverse["v"], xyz, atol=3e-6, rtol=0)
            np.testing.assert_allclose(world_from_export_grid(unit, center, float(scale)), xyz, atol=3e-6, rtol=0)
            hashes[count] = hashlib.sha256(u.tobytes()).hexdigest()
            errors[count] = float(np.max(np.abs(inverse["v"] - xyz)))
        results[name] = {"center_mm": center.tolist(), "scale_mm": float(scale),
                         "normalized_sha256": hashes, "roundtrip_max_abs_mm": errors}
    print(json.dumps({"status": "PASS", "SAP_export_source_sha256": export_hash,
                      "verified_files": 24, "cases": results}))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))

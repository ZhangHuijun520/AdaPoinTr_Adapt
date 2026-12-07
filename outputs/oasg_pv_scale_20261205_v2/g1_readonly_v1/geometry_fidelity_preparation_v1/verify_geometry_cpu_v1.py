"""Verify fixed input bytes and exercise positive and negative geometry contracts."""

import json
from pathlib import Path
import sys
import time

import numpy as np
import scipy

from g1q_geometry_v1 import BOXES, COUNTS, NAMES, grid, points, reference, score, sha


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_inputs(root):
    manifest = json.loads((root / "manifest.json").read_bytes())
    require(tuple(manifest["cases"]) == NAMES, "unexpected case order")
    for name, record in manifest["cases"].items():
        expected = points(name)
        truth = reference(name)[0]
        require(sha(truth.tobytes()) == record["truth_mask_sha256"], name)
        require(score(name, truth) == record["truth_contract"], name)
        previous = b""
        for n in COUNTS:
            item = record["inputs"][str(n)]
            raw = (root / item["file"]).read_bytes()
            header, payload = raw.split(b"end_header\n", 1)
            require(sha(raw) == item["sha256"] and len(raw) == item["bytes"], item["file"])
            require(f"element vertex {n}\n".encode("ascii") in header, item["file"])
            require(len(payload) == n * 6 * 4 and payload.startswith(previous), item["file"])
            data = np.frombuffer(payload, dtype="<f4").reshape(n, 6)
            require(not data[:, 3:].any(), item["file"])
            require(np.array_equal(data[:, :3], expected[:n]), item["file"])
            require(sha(data[:, :3].tobytes()) == item["xyz_f32le_sha256"], item["file"])
            previous = payload


def defects():
    cases = {}
    for name in NAMES:
        solid = reference(name)[0]
        require(score(name, solid)["pass"], f"{name} reference failed")
        require(not score(name, np.zeros_like(solid))["pass"], f"{name} empty occupancy accepted")

    for name in ("old_shell", "closed_shell"):
        truth, _, cavity, _, _ = reference(name)
        filled = score(name, truth | cavity)
        require(not filled["pass"] and filled["negative_fill"] == 1., name)
        xmid, ymid, zmid = (n // 2 for n in truth.shape)
        truth[xmid, ymid, zmid:] = False
        hole = score(name, truth)
        require(not hole["pass"] and hole["enclosed_connected_cavity"] is False
                and hole["negative_fill"] == 0., name)
        cases[name] = {"filled_cavity_fraction": filled["negative_fill"],
                       "opened_cavity_is_enclosed": hole["enclosed_connected_cavity"]}

    for name in ("old_plate", "curved_plate", "thickness_transition", "adjacent_layers"):
        truth, _, _, negative, lines = reference(name)
        _, _, _, ix, iy, region, _ = lines[0]
        truth[ix, iy, region] = False
        missing = score(name, truth)
        require(not missing["pass"] and missing["lines"][0]["miss"], name)
        full = score(name, truth | negative)
        require(not full["pass"] and full["negative_fill"] == 1., name)
        cases[name] = {"deleted_line_misses": sum(q["miss"] for q in missing["lines"]),
                       "filled_negative_fraction": full["negative_fill"]}

    for name in BOXES:
        truth, _, _, _, _ = reference(name)
        center = tuple(n // 2 for n in truth.shape)
        if name == "adjacent_layers":
            truth[center[0], center[1], :] |= np.abs(
                (np.arange(truth.shape[2]) - center[2]) * grid(name)[1][2]) <= 1.125
        else:
            truth[:, center[1], center[2]] |= np.abs(
                (np.arange(truth.shape[0]) - center[0]) * grid(name)[1][0]) <= abs(BOXES[name][0][0])
        joined = score(name, truth)
        require(not joined["pass"] and joined["merged"] is True and joined["negative_fill"] <= .05, name)
        cases.setdefault(name, {}).update(connected_by_one_voxel_wide_bridge=True,
                                           bridge_negative_fill=joined["negative_fill"])
    return cases


if __name__ == "__main__":
    folder, receipt = map(Path, sys.argv[1:])
    start = time.perf_counter()
    verify_inputs(folder)
    result = defects()
    records = {"status": "CPU_GEOMETRY_CONTRACT_PASS", "verified_ply": 24,
               "positive_reference_cases": len(NAMES), "empty_occupancy_rejection_cases": len(NAMES),
               "defects": result, "numpy": np.__version__, "scipy": scipy.__version__,
               "elapsed_seconds": time.perf_counter() - start,
               "manifest_sha256": sha((folder / "manifest.json").read_bytes()),
               "source_sha256": {p.name: sha(p.read_bytes()) for p in (
                   Path(__file__), Path(__file__).with_name("g1q_geometry_v1.py"))}}
    with receipt.open("x", encoding="utf-8") as handle:
        json.dump(records, handle, indent=2, allow_nan=False)
        handle.write("\n")

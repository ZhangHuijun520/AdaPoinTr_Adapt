"""Recalculate metrics with reference masks and the frozen thresholds, without the online scorer."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import label, generate_binary_structure

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from g1q_geometry_v1 import grid, reference


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def recalculate(name, mask):
    expected, regions, cavity, negative, lines = reference(name)
    assert mask.shape == expected.shape and mask.dtype == np.bool_ and not cavity.any()
    foreground, components = label(mask, generate_binary_structure(3, 1))
    background, _ = label(~mask, generate_binary_structure(3, 3))
    boundary = np.zeros_like(mask)
    boundary[[0, -1], :, :] = True
    boundary[:, [0, -1], :] = True
    boundary[:, :, [0, -1]] = True
    cores = {key: {"voxels": int(region.sum()), "recall": np.count_nonzero(mask & region) / int(region.sum())}
             for key, region in regions.items() if region.any()}
    fill = np.count_nonzero(mask & negative) / int(negative.sum())
    passed = bool(mask.any()) and not bool((mask & boundary).any())
    passed &= all(v["recall"] >= .95 for v in cores.values()) and fill <= .05
    merged = None
    if name in ("old_boxes", "separated_boxes"):
        ids = [set(np.unique(foreground[q])) - {0} for q in regions.values()]
        merged = bool(ids[0] & ids[1])
        passed &= not merged and all(len(s) == 1 for s in ids)
    else:
        interior = set(np.unique(background[negative])) - {0}
        passed &= interior.issubset(set(np.unique(background[boundary])))
    line_results = []
    dz = grid(name)[1][2]
    for zone, x, y, ix, iy, valid, thickness in lines:
        observed = mask[ix, iy, valid]
        miss = not np.any(observed & expected[ix, iy, valid])
        voxels = int(observed.sum())
        error = abs(voxels * dz - thickness)
        line_results.append(dict(zone=zone, x_mm=x, y_mm=y, miss=miss,
                                 occupied_voxels=voxels, thickness_error_mm=error))
        passed &= not miss and error <= .5
    return dict(pass_=bool(passed), cores=cores, foreground_components=int(components),
                negative_roi_voxels=int(negative.sum()), negative_fill=fill, merged=merged,
                enclosed_connected_cavity=None, lines=line_results)


if __name__ == "__main__":
    folder = HERE / "readback"
    execution = load(HERE / "execution_readonly_receipt.json")
    raw = (folder / "completion.json").read_bytes()
    assert sha(raw) == execution["completion_sha256"]
    summary = json.loads(raw)
    checks = load(HERE / "cell_readonly_receipt.json")["rows"]
    output = {}
    for row, cell in zip(checks, summary["cases"]):
        stem, status, _, _, _, data_hash = row
        assert status == cell["status"]
        if data_hash is None:
            continue
        geometry = (folder / f"{stem}_geometry.json").read_bytes()
        array = folder / f"{stem}_occupancy.npy"
        assert sha(geometry) == cell["geometry_sha256"] and sha(array.read_bytes()) == data_hash
        mask = np.load(array, allow_pickle=False)
        assert sha(mask.tobytes()) == cell["occupancy_sha256"]
        recalculated = recalculate(cell["name"], mask)
        recalculated["pass"] = recalculated.pop("pass_")
        assert recalculated == json.loads(geometry)["metrics"], stem
        output[stem] = recalculated
    assert len(output) == 4 and sum(x["pass"] for x in output.values()) == 1
    with (HERE / "occupancy_recompute_receipt.json").open("x", encoding="utf-8") as out:
        json.dump(dict(status="PASS", cases=output), out, indent=2, allow_nan=False)
        out.write("\n")
    for stem, value in output.items():
        print(stem, value["pass"], value["cores"], value["negative_fill"], value["merged"],
              sum(x["miss"] for x in value["lines"]),
              max((x["thickness_error_mm"] for x in value["lines"]), default=None))

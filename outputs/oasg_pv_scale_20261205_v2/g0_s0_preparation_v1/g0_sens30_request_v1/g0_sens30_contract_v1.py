"""Prepare the frozen SENS30 continuation and exercise only artificial geometry."""
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import g0_sens30_once_v1 as stage

core = stage.core
np = core.np
PILOT_AUDIT_SHA = "2197803f4ca81d7e28782f438562fb0bbb868bddba73ae101ea7875bc0ad0e33"
ROSTER_SHA = "a5bc8abc23ca5d0577c5490f9e384aa92a8e605680001c554d2e2eefb051398c"
GEO_MANIFEST_SHA = "f94dbe21cb9e406db49a51f6578496db3228d783f15c07b28e3d8ae234a33758"


def reject(expected, call):
    try:
        call()
    except expected:
        return
    raise AssertionError(f"{expected.__name__} not raised")


def grid(path):
    header = core.nrrd.read_header(str(path))
    return dict(shape=list(map(int, header["sizes"])),
                axes=np.asarray(header["space directions"], float).tolist(),
                origin=np.asarray(header.get("space origin", [0, 0, 0]), float).tolist(),
                units=header.get("space units"))


def artificial():
    case = "artificial__001"
    digest = "a" * 64
    req = {"rows": [{"case_id": case}]}
    with TemporaryDirectory(prefix="pv_scale_sens30_artificial_") as temp:
        root = Path(temp)
        output = root / "dispatch"
        output.mkdir()
        cell = output / case
        cell.mkdir()
        core.put(output / "attempt_started.json", dict(request_sha256=digest, order=[case]))
        core.put(cell / "dispatch.json", stage.dispatch(digest, 0, case))
        with patch.object(stage, "OUTPUT", output):
            reject(ValueError, lambda: stage.begin_worker(req, "b"*64, 0))
            reject(ValueError, lambda: stage.begin_worker(req, digest, 25))
            assert stage.begin_worker(req, digest, 0) == (req["rows"][0], cell)
            reject(FileExistsError, lambda: stage.begin_worker(req, digest, 0))

        D = np.zeros((9, 9, 9), dtype=np.uint8)
        G = D.copy()
        G[2:5, 2:5, 2:5] = 1
        D[5:7, 2:5, 2:5] = 1
        header = {"space directions": np.diag([.4, .5, .6]), "space origin": [1., 2., 3.]}
        banks = {}
        for role, mask in (("D", D), ("G", G)):
            path = root / (role + ".nrrd")
            core.nrrd.write(str(path), mask, header, index_order="F")
            banks[role] = path
        A = np.diag([.4, .5, .6])
        o = np.array([1., 2., 3.])
        g8, _, _ = core.sampling.draw(core.sampling.exposure(G != 0, A, o), A, 10, 8192)
        g8 = g8.astype(np.float32)
        banks["old_point_bank"] = root / "old.npz"
        np.savez(banks["old_point_bank"], implant=g8)
        row = dict(case_id=case, normalization=dict(center=[0., 0., 0.], scale=1.),
                   seed_R_G=core.sampling.seed(case, "G", "R", "primary"),
                   expected_grid=dict(defective=grid(banks["D"]), implant=grid(banks["G"])),
                   file_identities={role: core.identity(p) for role, p in banks.items()},
                   G8_target_sha256=core.sha(g8.tobytes()),
                   **{role: {"path": str(path)} for role, path in banks.items()})
        core.run_case(row, cell)
        scores = stage.result_metrics(output, case)
        assert scores["R32"]["sample_support"]["J_rows"] > 0
        assert scores["R32"]["sample_support"]["E_rows"] > 0
        assert scores["R32"]["forward"]["E"]["coverage"]["0.5"] >= scores["R8"]["forward"]["E"]["coverage"]["0.5"]
        groups = [{"source_id": "a", "case_ids": [case, "other"]},
                  {"source_id": "b", "case_ids": ["third"]}]
        result = stage.aggregate(groups, {case: {"m": 2}, "other": {"m": 4}, "third": {"m": 9}})
        assert result["source_macro_mean"]["m"] == 6
        reject(ValueError, lambda: stage.aggregate(groups, {"other": scores, case: scores, "third": scores}))
        with patch.dict(stage.LIMITS, min_available_ram_bytes=2**100):
            reject(RuntimeError, lambda: stage.resource_floor(root))
        with patch.dict(stage.LIMITS, min_disk_bytes=2**100):
            reject(RuntimeError, lambda: stage.resource_floor(root))
        corrupted = cell / "result.json"
        bad = core.load(corrupted)
        bad["outputs"]["prefixes"]["8192"] = "0" * 64
        corrupted.write_text(core.json.dumps(bad), encoding="utf-8")
        reject(ValueError, lambda: stage.result_metrics(output, case))


def freeze():
    if stage.OUTPUT.exists() or stage.REQUEST.exists():
        raise FileExistsError("fresh request and execution paths required")
    paths = stage.BIND
    core.check(paths["pilot_audit"], {"sha256": PILOT_AUDIT_SHA})
    core.check(paths["roster"], {"sha256": ROSTER_SHA})
    core.check(paths["geo_manifest"], {"sha256": GEO_MANIFEST_SHA})
    j0 = core.load(paths["j0_receipt"])
    core.check(paths["j0_assets"], j0["assets"])
    roster = core.load(paths["roster"])
    old_ids, new_ids = stage.roster_orders(roster)
    pilot = core.load(paths["pilot_audit"])
    reuse = {"reuse_manifest": pilot["output_manifest"]}
    stage.verify_pilot(reuse, old_ids)
    assets = core.load(paths["j0_assets"])["point_banks"]
    manifest = [core.json.loads(line) for line in paths["geo_manifest"].read_bytes().splitlines()]
    cases = {row["case_id"]: row for row in manifest if row["case_id"] in set(new_ids)}
    assert len(cases) == len(new_ids) == sum(row["case_id"] in cases for row in manifest)
    assert set(new_ids).isdisjoint(old_ids)
    known_sources = {case: group["source_id"] for group in roster["SENS30"] for case in group["case_ids"]}
    rows = []
    for case in new_ids:
        row, bank = cases[case], assets[case]
        assert row["source_id"] == bank["source"] == known_sources[case]
        assert bank["target_G8"] == row["target_array_sha256"]
        assert bank["normalization"] == row["normalization"]
        assert row["normalization_source"] == "defective_bbox"
        target = bank["original"]
        assert row["sha256"] == target["sha256"]
        files = {"D": row["raw"]["defective"], "G": row["raw"]["implant"], "old_point_bank": target}
        identities = {role: core.check(rec["path"], rec) for role, rec in files.items()}
        d_grid, g_grid = (grid(Path(files[role]["path"])) for role in ("D", "G"))
        if d_grid != g_grid:
            raise ValueError(f"D/G grid differs: {case}")
        with np.load(target["path"], allow_pickle=False) as archive:
            g8 = archive["implant"]
        assert g8.shape == (8192, 3) and g8.dtype == np.float32
        assert core.sha(g8.tobytes()) == row["target_array_sha256"]
        rows.append(dict(case_id=case, **files, file_identities=identities,
                         normalization=row["normalization"], G8_target_sha256=row["target_array_sha256"],
                         seed_R_G=core.sampling.seed(case, "G", "R", "primary"),
                         expected_grid=dict(defective=d_grid, implant=g_grid)))

    artificial()
    core.put(paths["contract_evidence"], dict(
        status="PASS_SENS30_ARTIFICIAL", real_sampling_calls=0, real_raw_volume_decodes=0,
        artificial_forward_scoring=True, nested_prefix_and_partition=True,
        wrong_digest_and_index_rejected=True, duplicate_worker_rejected=True,
        invalid_prefix_rejected=True, resource_floors_rejected=True, source_macro_order_verified=True))
    request = dict(schema=stage.SCHEMA, output=str(stage.OUTPUT), limits=stage.LIMITS,
                   counts=stage.COUNTS, automatic_retry=False, rows=rows, reused_case_ids=old_ids,
                   assets={name: core.identity(path) for name, path in paths.items()},
                   environment=core.load(paths["pilot_request"])["environment"],
                   estimated_budget=pilot["budget"], **reuse)
    stage.validate_request(request)
    stage.resource_floor(stage.HERE)
    core.put(stage.REQUEST, request)
    print(stage.REQUEST)
    print(core.identity(stage.REQUEST))
    print("resources", core.psutil.virtual_memory().available, shutil.disk_usage(stage.HERE).free)


if __name__ == "__main__":
    if sys.argv[1:] != ["freeze"]:
        raise SystemExit("preparation only: supply freeze")
    freeze()

"""Verify only the previously frozen S0 inputs, source files and one Native member."""
import hashlib
import io
import json
from pathlib import Path
import tarfile

import numpy as np


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
SCOPE = BASE / "g0_s0_preparation_v1/PV_SCALE_S0_no_HO_batch_freeze_v1.json"
J0 = BASE / "j0_readonly_v1/PV_SCALE_J0_asset_delta_manifest_v1.json"
ARCHIVE = Path("E:/ResearchBackups/AdaPoinTr/BCSP_OASG/2026-11-25_foldD_seed2026112102_native_eval_v1/development_predictions_v1.tar.gz")
MEMBER = "predictions/A_D__train__004__bilateral.npz"
MEMBER_SHA = "bb9fc11c084a0dca546a99e93b1732e1769ea34a46ac176716b991186cd927a0"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def verified(row):
    path = Path(row["path"])
    if path.stat().st_size != row["bytes"] or sha(path) != row["sha256"]:
        raise ValueError(f"frozen identity changed: {path}")
    return path


def main():
    scope = json.loads(SCOPE.read_bytes())
    j0 = json.loads(J0.read_bytes())
    verified(scope["checkpoint"])
    for key in ("parent_sources", "wrapper_sources"):
        for item in j0[key].values():
            verified(item)
    static = json.loads(verified(j0["static_training_config"]).read_bytes())["model"]
    assert static["center_num"] == [512, 256] and static["num_points"] == 8192
    assert (static["denoise_weight"], static["fine_coverage_weight"], static["fine_local_weight"]) == (0, 1, 0)
    replay = scope["historical_8K_replay"]
    assert [q["source"] for q in replay] == ["train:004", "train:000", "train:001"]
    conflict = json.loads((J0.parent / "PV_SCALE_J0_HO_role_conflict_v1.json").read_bytes())
    roster = json.loads(verified(scope["case_roster"]).read_bytes())
    role_nodes = [(k, v) for k, v in roster.items() if "ho" in k.lower()]
    assert role_nodes, "frozen BR-HO roster field unavailable"
    ho_text = json.dumps(role_nodes)
    assert scope["HO_payload_reads"] == 0 and len(scope["batch"]) == 8
    inputs = {}
    for row in replay + scope["batch"]:
        assert row["source"] not in ho_text and row["case_id"] not in ho_text
        path = verified(row["frozen_8K"])
        # Develop replay receives the observation only. A training target is checked
        # solely for the separate frozen Fold D training-side loss batch.
        with np.load(path, allow_pickle=False) as f:
            xyz = f["partial"]
            assert xyz.shape == (8192, 3) and xyz.dtype == np.float32 and np.isfinite(xyz).all()
            out = {"file_sha256": row["frozen_8K"]["sha256"],
                   "partial_sha256": hashlib.sha256(xyz.tobytes()).hexdigest()}
            if row in scope["batch"]:
                gt = f["implant"]
                assert gt.shape == (8192, 3) and gt.dtype == np.float32 and np.isfinite(gt).all()
                out["training_target_sha256"] = hashlib.sha256(gt.tobytes()).hexdigest()
                assert out["training_target_sha256"] == row["G8_target_sha256"]
        inputs[row["case_id"]] = out
    arch_sha = sha(ARCHIVE)
    assert arch_sha == "e93d0dec871f32b0178e2250b7be23bdd06c25237772edde2e28d1f8f0ff2e7f"
    with tarfile.open(ARCHIVE, "r:gz") as archive:
        member = archive.getmember(MEMBER)
        assert member.isfile() and member.size < 1024 * 1024
        data = archive.extractfile(member).read()
    assert hashlib.sha256(data).hexdigest() == MEMBER_SHA
    with np.load(io.BytesIO(data), allow_pickle=False) as f:
        arrays = {k: f[k] for k in f.files}
    assert tuple(arrays["coarse"].shape) == (256, 3) and tuple(arrays["prediction"].shape) == (8192, 3)
    assert np.array_equal(arrays["S"] + arrays["delta"], arrays["coarse"])
    assert np.array_equal(arrays["parent_index"], np.repeat(np.arange(256), 32))
    info = {"status": "PASS", "scope_sha256": sha(SCOPE), "j0_sha256": sha(J0),
            "checkpoint": scope["checkpoint"], "checkpoint_deserialized": False,
            "verified_parent_files": len(j0["parent_sources"]), "verified_wrapper_files": len(j0["wrapper_sources"]),
            "BR_HO_role_record_keys": list(conflict), "BR_HO_payload_reads": 0,
            "replay_cases_order": [r["case_id"] for r in replay], "training_batch_count": len(scope["batch"]),
            "inputs": inputs, "history": {"archive": str(ARCHIVE), "sha256": arch_sha,
               "member": MEMBER, "member_sha256": MEMBER_SHA, "available_fields": sorted(arrays)}}
    with (HERE / "asset_receipt_v1.json").open("x", encoding="utf-8") as f:
        json.dump(info, f, indent=2, allow_nan=False)
        f.write("\n")
    print(info["status"], len(inputs), sorted(arrays))


if __name__ == "__main__":
    main()

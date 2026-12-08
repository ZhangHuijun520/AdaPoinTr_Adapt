"""Freeze Fold D training roles, row bytes, shared schedule and resource envelope."""
from collections import Counter
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import random

import numpy as np
import torch
from torch.utils.data import DataLoader

HERE = Path(__file__).resolve().parent
PHASE = HERE.parent
SEED = 2026120801


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(ok, context):
    if not ok:
        raise ValueError(context)


def bound(path, expected):
    raw = path.read_bytes()
    need(sha(raw) == expected, path.name)
    return raw


def save(name, data):
    path = HERE / name
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
    need(json.loads(path.read_bytes()) == data, name)
    return sha(path.read_bytes())


def order(ids, epoch, seed):
    gen = torch.Generator(device="cpu").manual_seed(seed + epoch)
    loader = DataLoader(list(range(len(ids))), batch_size=len(ids), shuffle=True, num_workers=0,
                        drop_last=False, generator=gen)
    [permutation] = list(loader)
    rows = [ids[i] for i in permutation.tolist()]
    return dict(epoch=epoch, batches=[rows[j:j+8] for j in range(0, 312, 8)], dropped=rows[312:])


def main():
    torch.set_num_threads(2)
    j0 = PHASE / "j0_readonly_v1"
    j0_sha = "b84600f4c1488b9a67dc60e0f4e9b38e99ab57c35e5f43f47f40f966a8a219b9"
    pins = json.loads(bound(j0 / "PV_MQ_J0_asset_manifest_v1.json", j0_sha))
    role_sha = "fff3d094fa69348307bf255d00ecbd7d459384ab003f9768c0e690a3bf288ae4"
    plan = json.loads(bound(j0 / "PV_MQ_J0_candidate_contract_v1.json", role_sha))
    fold = plan["folds"]["D"]
    ids = fold["train_cases"]
    ho = set(fold["BR_HO_overlap"])
    dev = set(fold["dev_cases"])
    need(len(ids) == len(set(ids)) == 315 and len(ho) == 30 and ho <= set(ids) and not dev.intersection(ids),
         "training roles")
    role = dict(status="ROLE_CONFIRMED", fold="D", authorized_text="确认仅使用重叠 30 例的 D8／G8 训练，桥接资产继续封存",
                unchanged_training_roster_cases=315, training_sources=63, overlap_cases=sorted(ho),
                overlap_sources=sorted({f"train:{cid.split('__')[1]}" for cid in ho}),
                overlap_permission="frozen D8 and G8 arrays for paired training only",
                sealed_assets=["BR-HO bridge NRRD", "bridge reference surfaces", "bridge labels",
                               "bridge scoring", "bridge-specific analysis"], bridge_payload_reads=0,
                formal_training_authorized=False, j0_role_contract_sha256=role_sha)
    need(len(role["overlap_sources"]) == 6, "overlap sources")
    manifest_pin = pins["D/point_manifest"]
    manifest = {}
    for line in bound(Path(manifest_pin["path"]), manifest_pin["sha256"]).splitlines():
        row = json.loads(line)
        cid = row["case_id"]
        if cid in ids:
            need(cid not in manifest, cid)
            manifest[cid] = row
    need(set(manifest) == set(ids), "manifest coverage")
    src = {cid: manifest[cid]["source_id"] for cid in ids}
    need(set(src.values()) == set(fold["train_sources"]) and set(Counter(src.values()).values()) == {5},
         "63 sources by five defects")
    native_pin = pins["D/train_request"]
    native = json.loads(bound(Path(native_pin["path"]), native_pin["sha256"]))
    local_root = Path(pins[f"D8_G8/{ids[0]}"]["path"]).parent.parent
    files = []
    for cid in ids:
        row = manifest[cid]
        rel = PurePosixPath(row["point_path"])
        need(rel == PurePosixPath("points", cid + "_8192.npz"), cid)
        path = local_root.joinpath(*rel.parts)
        raw = bound(path, row["sha256"])
        with np.load(io.BytesIO(raw), allow_pickle=False) as z:
            arrays = {key: z[key] for key in ("partial", "implant")}
        need(all(v.dtype == np.float32 and v.shape == (8192, 3) and np.isfinite(v).all()
                 for v in arrays.values()), f"{cid} D8/G8")
        d8, g8 = (sha(arrays[k].tobytes()) for k in ("partial", "implant"))
        need(g8 == row["target_array_sha256"] and row["normalization_source"] == "defective_bbox", cid)
        files.append(dict(case_id=cid, source_id=src[cid], br_ho_overlap=cid in ho, bytes=len(raw),
                          sha256=row["sha256"], d8_row_bytes_sha256=d8, g8_row_bytes_sha256=g8,
                          remote_path=str(PurePosixPath(native["data_root"]) / rel)))
    old = pins["D/order"]
    historical = json.loads(bound(Path(old["path"]), old["sha256"]))
    need(historical["case_ids"] == ids and historical["epochs"] == [order(ids, e, 0) for e in range(100)],
         "historical sampler equivalence")
    epochs = [order(ids, e, SEED) for e in range(100)]
    need(epochs != historical["epochs"], "new shuffle must differ")
    exposure, dropped = Counter(), Counter()
    for e, row in enumerate(epochs):
        batches = row["batches"]
        flattened = [cid for batch in batches for cid in batch]
        need(row["epoch"] == e and len(batches) == 39 and all(len(b) == 8 for b in batches)
             and len(row["dropped"]) == 3 and Counter(flattened + row["dropped"]) == Counter(ids),
             f"epoch {e} partition")
        exposure.update(flattened)
        dropped.update(row["dropped"])
    source_exposure = Counter()
    for cid, count in exposure.items():
        source_exposure[src[cid]] += count
    need(sum(exposure.values()) == sum(source_exposure.values()) == 31200
         and sum(dropped.values()) == 300 and all(exposure[c] + dropped[c] == 100 for c in ids), "exposure")
    adamw = PHASE / "p0_adamw_preparation_v1/post_adamw_freeze_audit_v1/PV_MQ_P0_ADAMW_formal_freeze_audit_v1.json"
    audit_sha = "15061592020e1d00951fcc58794a13e0f2466be339885d8235e41f06c7c124eb"
    audit = json.loads(bound(adamw, audit_sha))
    prereq = PHASE / "p0_adamw_preparation_v1/PV_MQ_P0_ADAMW_request_v1.json"
    initial = json.loads(bound(prereq, audit["request_sha256"]))
    need(audit["physical_headroom_gate_pass"] and audit["conservative_cuda_capacity_headroom_gate_pass"], "headroom")
    rng = dict(seed=SEED, model_construction_seed=SEED, oasg_head_seed=2026112402, t8_projection_seed=2026120502,
               m8_encoder_mixer_seed=20261104,
               paired_step_start=dict(python=SEED, numpy_legacy=SEED, torch_cpu=SEED, torch_cuda=SEED),
               timing="reset after construction and immediately before starting lifecycle, with separate loader generator",
               batch_order_seed_rule="2026120801 + zero-based epoch",
               loader=dict(num_workers=0, batch_sampler="frozen lists", generator_seed_rule="zero-based epoch per historical runtime"),
               augmentation=dict(enabled=False, reason="frozen load_case and training runtime consume the normalized arrays directly"),
               cpu_reference=dict(python_state_sha256=sha(repr(random.Random(SEED).getstate()).encode("ascii")),
                                  numpy_mt19937_key_sha256=sha(np.random.RandomState(SEED).get_state()[1].astype("<u4").tobytes()),
                                  torch_cpu_state_sha256=sha(torch.Generator().manual_seed(SEED).get_state().numpy().tobytes())),
               remote_production_start_state_fingerprints="pending production launcher; verify before first forward")
    inputs = {
        "role_sha256": save("PV_MQ_FOLDD_BR_HO_role_v1.json", role),
        "rows_sha256": save("PV_MQ_FOLDD_training_rows_v1.json", files),
        "order_sha256": save("PV_MQ_FOLDD_order_v1.json", dict(schema="bcsp-shared-order-v1", case_ids=ids, epochs=epochs)),
        "exposure_sha256": save("PV_MQ_FOLDD_exposure_v1.json", dict(
            per_arm=dict(epochs=100, batches=3900, exposures=31200, dropped_positions=300,
                         by_case=dict(exposure), by_source=dict(source_exposure),
                         dropped_by_case={cid: dropped[cid] for cid in ids},
                         br_ho_exposures=sum(exposure[cid] for cid in ho),
                         br_ho_dropped=sum(dropped[cid] for cid in ho)),
            paired_totals=dict(steps=7800, exposures=62400, dropped_positions=600))),
    }
    report = dict(status="FOLDD_PAIR_CONTRACT_FROZEN_PRODUCTION_GATE_PENDING", inputs=inputs,
                  historical_sampler_replayed_epochs=100, training_manifest_sha256=manifest_pin["sha256"],
                  frozen_order_torch=torch.__version__, arm_order=["M8", "T8"], batch_size=8,
                  rng=rng, initial_state=dict(common_ledger_sha256=initial["common_ledger_sha256"],
                                              expected_per_arm_sha256=initial["initial_state_sha256"],
                                              construction=initial["construction"], checkpoint_warmstart=False,
                                              actual_shared_initial_artifact="pending production materialization and strict cross-arm verification"),
                  resources=dict(gpu_uuid=audit["gpu_uuid"], gpu_free_mib_observed=24090,
                                 persistent_disk_bytes_observed=13451132928,
                                 source_adamw_audit_sha256=audit_sha, p0_budget_hours=2,
                                 fold_D_training_cap_seconds=14400, fold_D_prediction_resource_cap_seconds=3600,
                                 project_core_cap_hours=7, project_max_cap_hours=18, prediction_count=210,
                                 train_compute_only_seconds=audit["pair_compute_only_seconds"],
                                 headroom_by_arm={arm:r["cuda_capacity_headroom_fraction"] for arm,r in audit["arms"].items()},
                                 training_cap_unallocated_seconds=14400-audit["pair_compute_only_seconds"],
                                 loading_and_checkpoint_io="pending full-fold asset/output readiness and cost accounting",
                                 gpu_reserved_time="not yet confirmed"),
                  checks_remaining=["remote 315 input paths/row identity and output space",
                                    "production entry and common initial materialization",
                                    "paired starting RNG evidence and GPU slot availability"],
                  formal_training_authorized=False, training_requests_created=0)
    print(report["status"], save("PV_MQ_FOLDD_pair_contract_v1.json", report))


if __name__ == "__main__":
    main()

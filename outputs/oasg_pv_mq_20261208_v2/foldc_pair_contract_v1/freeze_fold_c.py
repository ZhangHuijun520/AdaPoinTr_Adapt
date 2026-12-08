"""Freeze Fold C roster, local input identities, batch order and source statistics."""

import io
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
D = ROOT / "foldd_pair_contract_v1"
RES = ROOT / "resource_fd_preparation_v1"
sys.path.insert(0, str(D))
from freeze_fold_d import order

SEED = 2026120801
D_VALUE_SHA = "341078fbd33230337cf773ef2bd3dab05fb36c1db2953a26e2facd9192f60814"
J0_SHA = "fff3d094fa69348307bf255d00ecbd7d459384ab003f9768c0e690a3bf288ae4"
ASSETS_SHA = "b84600f4c1488b9a67dc60e0f4e9b38e99ab57c35e5f43f47f40f966a8a219b9"
PLAN_SHA = "da10c81ac612966b3d5da77dfcbbb8b8199f44666333ed4a7bbcb42f96438cf9"


def need(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path, digest, size=None):
    raw = Path(path).read_bytes()
    need(sha(raw) == digest and (size is None or len(raw) == size), f"frozen asset: {path}")
    return raw


def asset(pin):
    return pinned(pin["path"], pin["sha256"], pin["bytes"])


def local_read(path):
    return json.loads(path.read_bytes())


def emit(name, data):
    path = HERE / name
    blob = (json.dumps(data, sort_keys=True, indent=2, allow_nan=False, ensure_ascii=False) + "\n").encode()
    with path.open("xb") as f:
        f.write(blob)
    need(path.read_bytes() == blob, f"local roundtrip: {name}")
    return dict(path=name, bytes=len(blob), sha256=sha(blob))


def verify_data(rows, pins, overlap_pins, *, training):
    root = Path(pins["D8_G8/train__000__bilateral"]["path"]).parent
    records = []
    for row in rows:
        cid = row["case_id"]
        pin = pins.get("D8_G8/" + cid)
        if pin is None:
            need(training and cid in overlap_pins, "point-file manifest coverage")
            prior = overlap_pins[cid]
            raw = pinned(root / (cid + "_8192.npz"), prior["sha256"], prior["bytes"])
        else:
            raw = asset(pin)
        with np.load(io.BytesIO(raw), allow_pickle=False) as z:
            d8 = z["partial"]
            arrays = (d8, z["implant"]) if training else (d8,)
        need(all(x.dtype == np.float32 and x.shape == (8192, 3) and np.isfinite(x).all() for x in arrays),
             f"finite D8/G8: {cid}")
        dsha = sha(d8.tobytes())
        gsha = sha(arrays[1].tobytes()) if training else row["target_array_sha256"]
        need(row["sha256"] == sha(raw) and gsha == row["target_array_sha256"]
             and row["normalization_source"] == "defective_bbox", f"row identity: {cid}")
        records.append(dict(case_id=cid, source_id=row["source_id"], bytes=len(raw), sha256=row["sha256"],
                            d8_row_bytes_sha256=dsha, g8_row_bytes_sha256=gsha,
                            normalization=row["normalization"]))
    return records


def main():
    torch.set_num_threads(2)
    plan, = ROOT.glob("*正式实验计划书*v2.md")
    pinned(plan, PLAN_SHA)
    value = json.loads(pinned(RES / "post_measurement_freeze_audit_v1/PV_MQ_MT_D_resource_formal_freeze_audit_and_value_v1.json",
                             D_VALUE_SHA))
    need(value["VALUE_R_T8"] is True and value["VALUE_Q_M8"] is False, "Fold D predefined branch")
    j0 = ROOT / "j0_readonly_v1"
    roles = json.loads(pinned(j0 / "PV_MQ_J0_candidate_contract_v1.json", J0_SHA))
    pins = json.loads(pinned(j0 / "PV_MQ_J0_asset_manifest_v1.json", ASSETS_SHA))
    fold = roles["folds"]["C"]
    ids, dev = fold["train_cases"], fold["dev_cases"]
    hist = json.loads(asset(pins["C/train_request"]))
    dhist = json.loads(asset(pins["D/train_request"]))
    for key in ("parent_scope", "static_config", "initialization"):
        need(hist[key]["sha256"] == dhist[key]["sha256"], "shared model architecture/initializer")
    shared_roles = sorted(k for k in hist["implementation"] if hist["implementation"][k] == dhist["implementation"][k])
    need(set(hist["implementation"]) - set(shared_roles) == {"oasg_entry"}, "only historical fold wrapper differs")
    for k in ("train_request", "order", "static_config", "score_request"):
        asset(pins["C/" + k])
    new_entry = pins["C/implementation/oasg_entry"]
    asset(new_entry)
    need(new_entry["sha256"] == hist["implementation"]["oasg_entry"]["sha256"], "historical Fold C constructor")
    manifest_pin = pins["C/point_manifest"]
    manifest = {r["case_id"]: r for r in map(json.loads, asset(manifest_pin).splitlines())}
    train_sources = {manifest[c]["source_id"] for c in ids}
    dev_sources = {manifest[c]["source_id"] for c in dev}
    need(len(ids) == len(set(ids)) == 315 and len(dev) == len(set(dev)) == 105
         and len(train_sources) == 63 and len(dev_sources) == 21 and not train_sources & dev_sources
         and not dev_sources & set(roles["folds"]["D"]["bootstrap_source_order"]), "source isolation")
    role = local_read(D / "PV_MQ_FOLDD_BR_HO_role_v1.json")
    paired_d = local_read(D / "PV_MQ_FOLDD_pair_contract_v1.json")
    pinned(D / "PV_MQ_FOLDD_BR_HO_role_v1.json", paired_d["inputs"]["role_sha256"])
    frozen_d_rows = json.loads(pinned(D / "PV_MQ_FOLDD_training_rows_v1.json", paired_d["inputs"]["rows_sha256"]))
    d_by = {r["case_id"]: r for r in frozen_d_rows}
    overlap = set(fold["BR_HO_overlap"])
    need(overlap == set(role["overlap_cases"]) and len(overlap) == 30 and not overlap & set(dev),
         "same previously approved BR-HO training point cases")
    train = verify_data([manifest[cid] for cid in ids], pins, {cid: d_by[cid] for cid in overlap}, training=True)
    dev_rows = verify_data([manifest[cid] for cid in dev], pins, {}, training=False)
    for row in train:
        cid = row["case_id"]
        row["br_ho_overlap"] = cid in overlap
        if cid in overlap:
            need(all(row[k] == d_by[cid][k] for k in ("sha256", "d8_row_bytes_sha256", "g8_row_bytes_sha256")),
                 "no change to approved training point asset bytes")
    historical_prediction_sha = "a93ee5715feeb028b3424e166214a3ea6d94718f1f2ed685508b06c2ae21d292"
    historical_prediction_path = ROOT.parent / "bcsp_oasg_20261124_v1/p7_ba_c_v1/OASG_BA_C_native_execution_request_v1.json"
    prediction = json.loads(pinned(historical_prediction_path, historical_prediction_sha))
    for group, root in ((train, hist["data_root"]), (dev_rows, prediction["development_root"])):
        for row in group:
            row["remote_path"] = str(PurePosixPath(root) / "points" / (row["case_id"] + "_8192.npz"))
    need(all(r["bytes"] == prediction["development_sizes"][r["case_id"]] for r in dev_rows),
         "historical Fold C prediction file sizes")
    historical = json.loads(asset(pins["C/order"]))
    need(torch.__version__ == "2.4.1+cpu" and historical["case_ids"] == ids
         and historical["epochs"] == [order(ids, epoch, 0) for epoch in range(100)], "100-epoch historical sampler replay")
    epochs = [order(ids, epoch, SEED) for epoch in range(100)]
    exp, drop = Counter(), Counter()
    for row in epochs:
        batch_rows = [c for b in row["batches"] for c in b]
        need(len(row["batches"]) == 39 and all(len(b) == 8 for b in row["batches"])
             and len(row["dropped"]) == 3 and Counter(batch_rows + row["dropped"]) == Counter(ids), "batch order")
        exp.update(batch_rows)
        drop.update(row["dropped"])
    source = {r["case_id"]: r["source_id"] for r in train}
    by_source = Counter()
    for cid, n in exp.items():
        by_source[source[cid]] += n
    need(sum(exp.values()) == 31200 and sum(drop.values()) == 300 and set(by_source) == train_sources
         and all(exp[c] + drop[c] == 100 for c in ids), "per-arm exposures")
    score = json.loads(asset(pins["C/score_request"]))
    score_index = json.loads(asset(score["case_index"]))["cases"]
    need([r["case_id"] for r in score_index] == dev and score["source_ids"] == fold["bootstrap_source_order"]
         and set(score["source_ids"]) == dev_sources, "historical developer evaluation order")
    for a, b in zip(dev_rows, score_index, strict=True):
        need(a["source_id"] == b["source_id"] and a["normalization"] == b["normalization"]
             and a["sha256"] == b["point_file"]["sha256"] and a["g8_row_bytes_sha256"] == b["target_array_sha256"],
             "evaluation coordinates")
    bootstrap = np.load(io.BytesIO(asset(score["bootstrap_indices"])), allow_pickle=False)
    need(bootstrap.shape == (2000, 21) and bootstrap.dtype == np.int64 and bootstrap.min() >= 0
         and bootstrap.max() < 21, "same source-bootstrap table")
    figures = dict(by_case=dict(exp), by_source=dict(by_source), dropped_by_case={c: drop[c] for c in ids},
                   epochs=100, batches=3900, exposures=31200, dropped_positions=300,
                   br_ho_exposures=sum(exp[c] for c in overlap), br_ho_dropped=sum(drop[c] for c in overlap))
    parts = dict(
        rows=emit("PV_MQ_FOLDC_training_rows_v1.json", train),
        order=emit("PV_MQ_FOLDC_order_v1.json", dict(schema="bcsp-shared-order-v1", case_ids=ids, epochs=epochs)),
        exposure=emit("PV_MQ_FOLDC_exposure_v1.json", dict(per_arm=figures, paired_totals=dict(steps=7800, exposures=62400))),
        role=emit("PV_MQ_FOLDC_role_v1.json", dict(overlap_cases=sorted(overlap), overlap_sources=role["overlap_sources"],
              same_D8_G8_bytes_as_D_role_receipt=True, D_role_sha256=paired_d["inputs"]["role_sha256"],
              allowed="same previously approved training D8/G8 only", sealed_assets=role["sealed_assets"],
              bridge_payload_reads=0, formal_training_authorized=False)),
        dev=emit("PV_MQ_FOLDC_dev_prediction_scope_v1.json", dict(rows=[{k:v for k,v in r.items() if k != "g8_row_bytes_sha256"}
                                                                      for r in dev_rows],
              case_ids=dev, source_ids=score["source_ids"], diagnostics=["train__001__bilateral", "train__003__bilateral"],
              case_index_sha256=score["case_index"]["sha256"], bootstrap_indices=score["bootstrap_indices"],
              prediction_count=210)))
    contract = dict(status="FOLDC_PAIR_CONTRACT_FROZEN_ENTRY_ADMISSION_PENDING", fold="C", plan_sha256=PLAN_SHA,
                    fold_D_value_audit_sha256=D_VALUE_SHA, eligible_branch="Fold C core double-arm confirmation",
                    arms_in_execution_order=["T8_C", "M8_C"], seed=SEED, batch_size=8, points=8192, tokens=256,
                    rows=parts, historical_sampler_replayed_epochs=100, torch_cpu_version=torch.__version__,
                    historical_training_request=pins["C/train_request"], historical_architecture=hist["parent_scope"],
                    historical_shared_components=shared_roles, C_entry=hist["implementation"]["oasg_entry"],
                    C_data_root=hist["data_root"], C_development_root=prediction["development_root"],
                    historical_prediction_request_sha256=historical_prediction_sha, requested_prediction_count=210,
                    refs=dict(label_access_during_inference=False, reference_index=score["case_index"]),
                    planned_paired_start_rng=paired_d["rng"],
                    initialization=dict(oasg_head=hist["initialization"], common_state="materialize from Fold C seeded constructor before T8 replacement",
                        common_ledger="pending independent CPU construction audit", warmstart=False),
                    resource_budget=dict(fold_C_confirmation_cap_s=18000, fold_D_train_wall_s=value["terminal"]["saved_train_wall_seconds"],
                        fold_D_resource_measurement_wall_s=value["terminal"]["wall_seconds"],
                        planned_combined_reservation_s=18000, confirmed_C_gpu_time=False),
                    pending=["server readiness", "Fold C seed and real construction adapter with CPU validation",
                             "capture common M8 mother state before T8 replacement and bind CPU/CUDA RNG",
                             "confirm GPU booking then prepare T8_C request"], formal_training_authorized=False)
    print(emit("PV_MQ_FOLDC_pair_contract_v1.json", contract))


if __name__ == "__main__":
    main()

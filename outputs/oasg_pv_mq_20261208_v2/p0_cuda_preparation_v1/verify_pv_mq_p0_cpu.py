"""Rehearse production loader and constructor glue using the fixed local input bytes."""
import json
from pathlib import Path
import sys
from types import ModuleType

import numpy as np
import torch

import pv_mq_p0_once as worker

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PINS = HERE.parent / "j0_readonly_v1"
S0 = ROOT / "outputs/oasg_pv_scale_20261205_v2/s0_8k_regression_preparation_v1"


def inputs():
    raw = (PINS / "PV_MQ_J0_asset_manifest_v1.json").read_bytes()
    worker.need(worker.digest(raw) == "b84600f4c1488b9a67dc60e0f4e9b38e99ab57c35e5f43f47f40f966a8a219b9", "J0 identity")
    pins = json.loads(raw)
    contract_raw = (PINS / "PV_MQ_J0_candidate_contract_v1.json").read_bytes()
    worker.need(worker.digest(contract_raw) == "fff3d094fa69348307bf255d00ecbd7d459384ab003f9768c0e690a3bf288ae4",
                "case scope identity")
    c = json.loads(contract_raw)
    old = json.loads(worker.exact(pins["D/train_request"]).read_bytes())
    s0_path = S0 / "pending_execution_v1/request.json"
    s0_raw = s0_path.read_bytes()
    worker.need(worker.digest(s0_raw) == "11e2519da1a8ca353b2694b76b18bc47ddc382879ef35dfa209f69284c66c8ce",
                "S0 batch/array order pin")
    s0 = json.loads(s0_raw)["training"]
    worker.need(list(s0) == c["p0_batch"], "S0 fixed order differs")
    local = []
    for cid in c["p0_batch"]:
        row = pins[f"D8_G8/{cid}"]
        worker.need(row["sha256"] == s0[cid]["sha256"], "S0 input archive differs")
        local.append(dict(row, case_id=cid, partial_sha256=s0[cid]["partial_sha256"],
                          target_sha256=s0[cid]["target_sha256"]))
    sealed = sorted({case for fold in c["folds"].values() for case in fold["BR_HO_overlap"]})
    sealed_sources = sorted({f"train:{case.split('__')[1]}" for case in sealed})
    worker.need(set(c["p0_batch"]) <= set(c["folds"]["D"]["train_cases"]), "Fold D role")
    return pins, old, dict(order=pins["D/order"], point_manifest=pins["D/point_manifest"],
                           cases=local, sealed_cases=sealed, sealed_sources=sealed_sources,
                           data_root=str(Path(local[0]["path"]).parents[1]))


def record(path):
    raw = path.read_bytes()
    return dict(path=str(path), sha256=worker.digest(raw), bytes=len(raw))


def main():
    target = HERE / "PV_MQ_P0_CUDA_CPU_rehearsal_v2.json"
    worker.need(not target.exists(), "CPU rehearsal receipt exists")
    torch.set_num_threads(2)
    worker.need(torch.version.cuda is None, "CPU fixture")
    pins, native, batch = inputs()
    scope_path = ROOT / "deliverables/cranial_bcsp_fullmamba_20261112_v1/public_payload/support_sources/metadata/frozen_scope_v3.json"
    scope = json.loads(worker.exact(dict(native["parent_scope"], path=str(scope_path))).read_bytes())
    adapter = ROOT / "deliverables/cranial_bcsp_mamba_P1_20261106_v2/payload/parent_source_snapshot/tools/bcsp_adapter.py"
    [binding] = [r for r in scope["bindings"]["candidate"] if r["relative_target"] == "tools/bcsp_adapter.py"]
    tools = ModuleType("tools")
    tools.__path__ = [str(adapter.parent)]
    sys.modules["tools"] = tools
    worker.source("tools.bcsp_adapter", dict(binding, path=str(adapter)))
    worker.source("bcsp_training_contract_v1", pins["D/implementation/contract"])
    runtime = worker.source("bcsp_training_runtime_v1", pins["D/implementation/training_runtime"])
    loaded = worker.load_batch({"batch": batch}, np, runtime)
    variants = []
    for label, mutate, message in (
        ("order", lambda b: b["cases"].reverse(), "historical Fold D third batch"),
        ("sealed_source", lambda b: b["sealed_sources"].append("train:047"), "BR-HO intersection"),
        ("array_sha", lambda b: b["cases"][0].update(partial_sha256="0" * 64), "loader row bytes"),
    ):
        bad = json.loads(json.dumps(batch))
        mutate(bad)
        try:
            worker.load_batch({"batch": bad}, np, runtime)
        except ValueError as exc:
            worker.need(str(exc).startswith(message), f"wrong rejection: {label}: {exc}")
            variants.append(label)
        else:
            raise ValueError(f"negative fixture accepted: {label}")

    prime_dir = ROOT / "outputs/scq_prime_entry_20261121_v1"
    fixture = worker.source("pv_mq_legacy_fixture", record(prime_dir / "test_scq_prime_entry_cpu_v1.py"))
    worker.source("bcsp_oasg_head_v1", pins["D/implementation/oasg_head"])
    entry = worker.source("pv_mq_oasg", pins["D/implementation/oasg_entry"])
    for role, module in (("oasg_entry", entry), ("prime_entry", fixture.entry), ("prime_seeded_parent", fixture.parent)):
        binding = pins[f"D/implementation/{role}"]
        worker.exact(dict(binding, path=module.__file__))
        worker.bind_seed(module, role)
    builder, mixer = fixture.artificial_fixture()
    model, evidence = entry.construct(dict(variant="A", fold="D", seed=worker.SEED), builder,
        dict(pins["oasg_head_initializer"], seed=2026112402), np=np, prime=fixture.entry,
        seeded=fixture.parent, lqi=fixture.scq.parent, scq=fixture.scq, artificial_mixer=mixer)
    attention = worker.source("pv_mq_attention", pins["T_adapter"])
    before = worker.complementary(worker.state(model, fixture.parent.tensor_sha))
    attention.attention_arm(model)
    worker.need(worker.complementary(worker.state(model, fixture.parent.tensor_sha)) == before
                and evidence["run_identity"]["seed"] == worker.SEED, "live constructor binding")
    result = dict(status="PRODUCTION_GLUE_CPU_PASS", negative_cases=variants,
                  ordered_cases=[r["case_id"] for r in batch["cases"]],
                  loader_shapes=[list(v.shape) for v in loaded], read_assets=8, common_keys=len(before),
                  constructor=evidence, entry_sha256=record(HERE / "pv_mq_p0_once.py")["sha256"],
                  script_sha256=record(Path(__file__))["sha256"], cuda_calls=0)
    with target.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(result["status"], worker.digest(target.read_bytes()))


if __name__ == "__main__":
    main()

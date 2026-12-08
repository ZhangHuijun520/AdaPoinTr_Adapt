"""Read only frozen evidence and freeze the bounded inference request."""
import hashlib
import json
from pathlib import Path

import numpy as np
import torch

import pv_mq_p0_inference_once as entry

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
P0 = HERE.parent / "p0_cuda_preparation_v1"
S0 = ROOT / "outputs/oasg_pv_scale_20261205_v2/s0_8k_regression_preparation_v1"
S0_AUDIT = S0 / "formal_freeze_audit_v1"
OLD = ROOT / "outputs/bcsp_oasg_20261124_v1/seed2_prediction_v1/OASG_seed2_BA_D_native_execution_request_v1.json"


def get(path, expected):
    raw = path.read_bytes()
    entry.need(entry.sha(raw) == expected, f"frozen source: {path.name}")
    return raw


def pin(path, target=None):
    raw = path.read_bytes()
    return dict(path=str(path) if target is None else target, bytes=len(raw), sha256=entry.sha(raw))


def check_checkpoint(path, expected):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for piece in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(piece)
        entry.need(h.hexdigest() == expected, "local checkpoint identity")
        stream.seek(0)
        q = torch.load(stream, map_location="cpu", weights_only=True)
    entry.need(q["scq_prime_run_identity"] == dict(variant="A", fold="D", seed=2026112102)
               and q["epoch"] == 99 and q["updates"] == 3900 and q["stage"] == "BCSP_INPUT_DENSITY_V1",
               "local checkpoint metadata")
    h = hashlib.sha256()
    for name, value in q["base_model"].items():
        t = value.contiguous()
        h.update(json.dumps([name, str(t.dtype), list(t.shape), entry.sha(t.numpy().tobytes())]).encode())
    return h.hexdigest()


def main():
    p0_sha = "1699c454a3d1dc33128a1cc1f5ff496933365bc9ef249c37ce2dcd1096180562"
    p0 = json.loads(get(P0 / "PV_MQ_P0_CUDA_request_v1.json", p0_sha))
    p0_c = json.loads(get(P0 / "post_cuda_freeze_audit_v1/completion.json",
                         "6d4a482935e76aad98802c0fbf469c5505d64fca6c9ba6325806384b5c60804f"))
    p0_audit = "1bc7bdcb6f302f10a955c1f961f07b2e936e6e856654a6bae6d343038821a16f"
    get(P0 / "post_cuda_freeze_audit_v1/PV_MQ_P0_CUDA_formal_freeze_audit_v1.json", p0_audit)
    historical = json.loads(get(S0_AUDIT / "S0_formal_readonly_audit_receipt_v1.json", p0["historical_8k_audit"]))
    s0_completion = json.loads(get(S0_AUDIT / "completion.json", historical["completion_sha256"]))
    s0_request = json.loads(get(S0 / "pending_execution_v1/request.json", historical["request_sha256"]))
    native = json.loads(get(OLD, "53a194dea2be360f457fd8ed4254aae453ecbd39fa133cddb0c4d2ce481b53b3"))
    j0 = json.loads(get(HERE.parent / "j0_readonly_v1/PV_MQ_J0_asset_manifest_v1.json",
                       "b84600f4c1488b9a67dc60e0f4e9b38e99ab57c35e5f43f47f40f966a8a219b9"))
    hist = dict(s0_request["replay"]["train__004__bilateral"], case_id="train__004__bilateral",
                bytes=j0["D8_G8/train__004__bilateral"]["bytes"])
    train = {k: v for k, v in p0["batch"]["cases"][0].items() if k != "target_sha256"}
    entry.need(hist["sha256"] == j0["D8_G8/train__004__bilateral"]["sha256"]
               and hist["case_id"] not in p0["batch"]["sealed_cases"]
               and train["case_id"] not in p0["batch"]["sealed_cases"], "bounded input / BR-HO exclusion")
    hist_local = dict(hist, path=j0["D8_G8/train__004__bilateral"]["path"])
    train_local = dict(train, path=j0["D8_G8/train__047__parietotemporal"]["path"])
    for row in (hist_local, train_local):
        get(Path(row["path"]), row["sha256"])
    x = entry.read_partial(np, torch, hist_local)
    t = entry.read_partial(np, torch, train_local)
    trace_path = S0_AUDIT / "train__004__bilateral_trace.npz"
    trace = historical["traces"][hist["case_id"]]
    get(trace_path, trace["sha256"])
    with np.load(trace_path, allow_pickle=False) as source:
        trace_arrays = {k: torch.from_numpy(np.ascontiguousarray(source[k])) for k in source.files}
    entry.need(len(trace_arrays) == trace["fields"] == 16
               and torch.equal(x.gather(1, trace_arrays["fps256_input_rows"][..., None].expand(-1, -1, 3)),
                               trace_arrays["anchors"])
               and torch.equal(trace_arrays["anchors"] + trace_arrays["delta"], trace_arrays["coarse"])
               and torch.equal((trace_arrays["coarse"][:, :, None] + trace_arrays["relative"]).reshape(1, 8192, 3),
                               trace_arrays["dense"]), "frozen trace row/geometry")
    same = entry.compare(torch, trace_arrays, trace_arrays, 1e-5)
    entry.need(all(v["passed"] and v["bitwise"] for v in same.values()), "comparator self-replay")
    bad = dict(trace_arrays, coarse=trace_arrays["coarse"] + 1e-3, fps256=torch.roll(trace_arrays["fps256"], 1, 1))
    errors = entry.compare(torch, trace_arrays, bad, 1e-5)
    entry.need(not errors["coarse"]["passed"] and not errors["fps256"]["passed"], "comparator perturbation rejection")
    checkpoint = native["checkpoints"]["A"]
    entry.need(checkpoint["sha256"] == j0["D/checkpoint"]["sha256"]
               and checkpoint["bytes"] == j0["D/checkpoint"]["bytes"], "checkpoint transport pin")
    state = check_checkpoint(Path(j0["D/checkpoint"]["path"]), checkpoint["sha256"])
    entry.need(state == s0_completion["state_before"], "checkpoint state paired with historical trace")
    cpu_evidence = dict(status="CPU_CONTRACT_AND_HISTORICAL_EVIDENCE_PASS",
                        entry_sha256=pin(HERE / "pv_mq_p0_inference_once.py")["sha256"],
                        cases=[hist["case_id"], train["case_id"]], shapes=[list(x.shape), list(t.shape)],
                        trace_sha256=trace["sha256"], trace_fields=len(trace_arrays), checkpoint_sha256=checkpoint["sha256"],
                        checkpoint_state_sha256=state, perturbed_geometry_rejected=True,
                        permuted_index_rejected=True, model_calls=0)
    cpu_path = HERE / "PV_MQ_P0_INFERENCE_CPU_evidence_v1.json"
    with cpu_path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(cpu_evidence, stream, sort_keys=True, indent=2)
        stream.write("\n")
    stage = "/tmp/pv_mq_p0_inference_way2lg_v1"
    output = "/home/jovyan/pv_mq_p0_inference_way2lg_v1"
    payload = {n: pin(HERE / n, f"{stage}/{n}") for n in
               ("pv_mq_p0_inference_once.py", "launch_pv_mq_inference_once.sh", "s0_native_observer_v1.py")}
    entry.need(payload["s0_native_observer_v1.py"]["sha256"] == "3790515d888527b1ccc3edf4b625b1e7b53d7690b81713c3a11cc178fe9cd025",
               "frozen observer")
    ready_path = HERE / "PV_MQ_P0_INFERENCE_way2lg_readonly_v1.json"
    ready = json.loads(ready_path.read_bytes())
    entry.need(ready["hostname"] == p0["hostname"] and ready["gpu_uuid"] == p0["device"]["uuid"]
               and ready["parent_devices"] == p0["parent_devices"] and ready["fresh_stage_and_output_absent"]
               and ready["historical_A_D_checkpoint_sha256"] == checkpoint["sha256"]
               and ready["historical_004_pointfile_sha256"] == hist["sha256"]
               and ready["training_047_pointfile_sha256"] == train["sha256"]
               and ready["p0_worker_sha256"] == p0["payload"]["pv_mq_p0_once.py"]["sha256"]
               and ready["p0_request_sha256"] == p0_sha, "remote binding")
    q = dict(schema="PV_MQ_P0_INFERENCE_ONCE_V1", status="PENDING_EXPLICIT_AUTHORIZATION",
             counts=entry.COUNTS, call_order=entry.CALLS, automatic_retry=False, stage=stage, output=output,
             payload=payload, python=p0["python"], hostname=p0["hostname"], uid=p0["uid"], device=p0["device"],
             parent_devices=p0["parent_devices"],
             limits=dict(p0["limits"], wall_s=600, peak_reserved_bytes=8*2**30, max_output_bytes=32*2**20),
             p0_worker=p0["payload"]["pv_mq_p0_once.py"],
             p0_request=pin(P0 / "PV_MQ_P0_CUDA_request_v1.json", p0["stage"] + "/PV_MQ_P0_CUDA_request_v1.json"),
             p0_formal_audit_sha256=p0_audit, historical_8k_audit=p0["historical_8k_audit"],
             cpu_evidence_sha256=pin(cpu_path)["sha256"], historical_seed=2026112102, checkpoint=checkpoint,
             historical_input=hist, training_input=train, historical_construction=s0_completion["construction"],
             current_construction=p0_c["construction"], historical_checkpoint_model_state_sha256=state,
             historical_trace_sha256=trace["sha256"],
             historical_trace_field_sha256={k: entry.sha(v.numpy().tobytes()) for k, v in trace_arrays.items()},
             same_card_tolerance=1e-5, no_native_predictions_or_quality_scoring=True,
             remote_readonly_receipt_sha256=pin(ready_path)["sha256"])
    path = HERE / "PV_MQ_P0_INFERENCE_request_v1.json"
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(q, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
    print(cpu_evidence["status"], entry.sha(path.read_bytes()))


if __name__ == "__main__":
    main()

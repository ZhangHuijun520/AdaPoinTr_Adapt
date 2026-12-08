"""Exercise the real CPU step glue and freeze the bound CUDA resource request."""
import ast
import json
import math
from pathlib import Path

import torch
from torch import nn

import pv_mq_p0_adamw_once as entry

HERE = Path(__file__).resolve().parent
P0 = HERE.parent / "p0_cuda_preparation_v1"
INFER = HERE.parent / "p0_inference_preparation_v1"


def pin(path, target=None):
    raw = path.read_bytes()
    return dict(path=str(path) if target is None else target, bytes=len(raw), sha256=entry.sha(raw))


def frozen(path, expected):
    raw = path.read_bytes()
    entry.need(entry.sha(raw) == expected, f"asset identity: {path.name}")
    return json.loads(raw)


def cpu_contract(runtime_record):
    path = Path(runtime_record["path"])
    raw = path.read_bytes()
    entry.need(len(raw) == runtime_record["bytes"] and entry.sha(raw) == runtime_record["sha256"], "optimizer source")
    tree = ast.parse(raw)
    names = {"optimizer_groups", "make_optimizer", "set_bn_momentum"}
    selected = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    entry.need({f.name for f in selected} == names and len(selected) == len(names), "historical functions")
    env = dict(torch=torch, require=entry.need)
    exec(compile(ast.Module(selected, []), str(path), "exec"), env)

    class Toy(nn.Module):
        def __init__(self):
            super().__init__()
            self.position = nn.Linear(3, 3)
            self.bn = nn.BatchNorm1d(3)
            self.forward_rows = 0
            self.position.weight._no_weight_decay = True

        def forward(self, x):
            self.forward_rows += 1
            return self.bn(self.position(x))

        def get_loss(self, result, y, epoch, *, partial):
            entry.need(epoch == 0 and result.shape == y.shape == partial.shape == (8, 3), "mini-batch contract")
            return result.new_zeros(()), (result-y).square().mean()

    entry.need(torch.version.cuda is None, "CPU regression runtime")
    torch.set_num_threads(2)
    torch.manual_seed(193)
    x, y = torch.randn(8, 3), torch.randn(8, 3)
    model = Toy().train()
    initial = {k: v.clone() for k, v in model.state_dict().items()}
    optimizer = env["make_optimizer"](model)
    entry.need(env["set_bn_momentum"](model, 0) == .9
               and env["optimizer_groups"](model)[1][0]["reason"] == "explicit_no_weight_decay",
               "historical BN or SSM no-decay path")
    attempted = dict.fromkeys(entry.LIMITS, 0)
    rows = []
    for _ in range(entry.STEPS):
        before = entry.state_budget(optimizer)
        step = entry.complete_step(torch, model, optimizer, x, y, attempted, lambda: 0)
        after = entry.state_budget(optimizer)
        entry.need(all(torch.isfinite(v) for v in step[:4]) and float(step[0]) > 0 and float(step[3]) > 0,
                   "synthetic finite step")
        rows.append(dict(before=before, after=after))
    entry.need(attempted == entry.LIMITS and model.forward_rows == entry.STEPS
               and rows[0]["before"]["parameter_states"] == 0 and rows[0]["after"]["parameter_states"] == 4
               and all(row["after"] == rows[0]["after"] for row in rows)
               and int(model.bn.num_batches_tracked) == entry.STEPS
               and not torch.equal(initial["position.weight"], model.position.weight), "CPU update ledger")
    try:
        entry.complete_step(torch, model, optimizer, x, y, attempted, lambda: 0)
    except ValueError as error:
        entry.need(str(error) == "operation budget: forward" and model.forward_rows == entry.STEPS,
                   "sixth step rejection")
    else:
        raise ValueError("sixth step accepted")
    bad = Toy().train()
    bad_optimizer = env["make_optimizer"](bad)
    bad.position.weight.register_hook(lambda grad: torch.full_like(grad, float("nan")))
    bad_counts = dict.fromkeys(entry.LIMITS, 0)
    try:
        entry.complete_step(torch, bad, bad_optimizer, x, y, bad_counts, lambda: 0)
    except RuntimeError as error:
        entry.need("non-finite" in str(error) and bad_counts["optimizer_step"] == 0 and not bad_optimizer.state,
                   "nonfinite gradients must stop before AdamW")
    else:
        raise ValueError("nonfinite gradients accepted")
    return dict(status="HISTORICAL_ADAMW_CPU_CONTRACT_PASS", torch=torch.__version__,
                source_sha256=runtime_record["sha256"], entry_sha256=pin(HERE/"pv_mq_p0_adamw_once.py")["sha256"],
                artificial_batch_shape=[8,3], attempted=attempted, cold_and_later_synthetic_state=rows,
                bn_updates=int(model.bn.num_batches_tracked), sixth_step_rejected=True,
                nonfinite_gradient_step_rejected=True, cuda_calls=0)


def save(path, obj):
    with path.open("x", encoding="utf8", newline="\n") as f:
        json.dump(obj, f, indent=2, sort_keys=True, allow_nan=False)
        f.write("\n")
    return pin(path)["sha256"]


def main():
    request_sha = "1699c454a3d1dc33128a1cc1f5ff496933365bc9ef249c37ce2dcd1096180562"
    old = frozen(P0/"PV_MQ_P0_CUDA_request_v1.json", request_sha)
    cuda_sha = "1bc7bdcb6f302f10a955c1f961f07b2e936e6e856654a6bae6d343038821a16f"
    cuda = frozen(P0/"post_cuda_freeze_audit_v1/PV_MQ_P0_CUDA_formal_freeze_audit_v1.json", cuda_sha)
    comp = frozen(P0/"post_cuda_freeze_audit_v1/completion.json", cuda["completion"]["local_sha256"])
    infer_sha = "70e56ff8f05f1fc613a7abc0ff0b833f69e41d4147de0319b2653ff62f5e8617"
    infer = frozen(INFER/"post_inference_freeze_audit_v1/PV_MQ_P0_INFERENCE_formal_freeze_audit_v1.json", infer_sha)
    j0 = frozen(HERE.parent/"j0_readonly_v1/PV_MQ_J0_asset_manifest_v1.json",
                "b84600f4c1488b9a67dc60e0f4e9b38e99ab57c35e5f43f47f40f966a8a219b9")
    ready_path = HERE/"PV_MQ_P0_ADAMW_way2lg_readonly_v1.json"
    ready = json.loads(ready_path.read_bytes())
    runtime = j0["D/implementation/training_runtime"]
    ordered = [r["case_id"] for r in old["batch"]["cases"]]
    need = entry.need
    need(cuda["status"]=="P0_CUDA_ZERO_UPDATE_EXECUTED_SCOPE_AUDIT_PASS"
         and infer["status"]=="P0_INFERENCE_READONLY_FREEZE_AUDIT_PASS"
         and ready["status"]=="ADAMW_PREPARATION_REMOTE_READONLY_PASS"
         and ready["training_runtime_sha256"]==runtime["sha256"] and ready["p0_request_sha256"]==request_sha
         and ready["targets_absent"] and ready["ordered_cases"]==ordered==cuda["ordered_cases"]
         and ready["hostname"]==old["hostname"] and ready["device"]==old["device"]
         and ready["parent_devices"]==old["parent_devices"], "prior P0 and current remote binding")
    targets = {arm: cuda["arms"][arm]["persistent_state_sha256"] for arm in entry.ARMS}
    need(targets["T8"] == infer["phase_results"]["current_T8_training_case"]["persistent_state_sha256"],
         "T8 initial state is corroborated by inference")
    need(comp["construction"]["run_identity"]["seed"]==entry.SEED, "M8 frozen seed")
    cpu_sha = save(HERE/"PV_MQ_P0_ADAMW_CPU_contract_v1.json",cpu_contract(runtime))
    stage = ready["stage"]
    payload = {n:pin(HERE/n,f"{stage}/{n}") for n in
               ("pv_mq_p0_adamw_once.py","launch_pv_mq_p0_adamw_once.sh")}
    limit_mib = math.floor(old["device"]["total_mib"] * 0.9)
    q = {k:old[k] for k in ("device","hostname","uid","python","parent_devices","batch","historical_train_request")}
    q.update(schema="PV_MQ_P0_ADAMW_RESOURCE_ONCE_V1",status="PENDING_EXPLICIT_AUTHORIZATION",
             arms=entry.ARMS,epoch=0,seed=entry.SEED,max_steps_per_arm=entry.STEPS,call_limits_per_arm=entry.LIMITS,
             policy="DISPOSABLE_NO_CHECKPOINT_NO_RETRY",stage=stage,output=ready["output"],payload=payload,
             p0_worker=old["payload"]["pv_mq_p0_once.py"],p0_request=pin(P0/"PV_MQ_P0_CUDA_request_v1.json",
                 old["stage"]+"/PV_MQ_P0_CUDA_request_v1.json"),
             common_ledger_sha256=cuda["common_ledger_sha256"],initial_state_sha256=targets,construction=comp["construction"],
             historical_runtime_sha256=runtime["sha256"],cuda_audit_sha256=cuda_sha,inference_audit_sha256=infer_sha,
             cpu_contract_sha256=cpu_sha,remote_readonly_receipt_sha256=pin(ready_path)["sha256"],
             formal_fold_D_steps=3900,guard_multiplier=1.30,
             cohort="Fold D epoch 0 batch3; load once, repeat only for disposable step measurement",
             deployment_measurement=False,formal_training=False,
             limits=dict(old["limits"],wall_s=900,peak_reserved_bytes=limit_mib*2**20,max_output_bytes=32*2**20))
    print("ADAMW_RESOURCE_REQUEST_FROZEN",save(HERE/"PV_MQ_P0_ADAMW_request_v1.json",q))


if __name__ == "__main__":
    main()

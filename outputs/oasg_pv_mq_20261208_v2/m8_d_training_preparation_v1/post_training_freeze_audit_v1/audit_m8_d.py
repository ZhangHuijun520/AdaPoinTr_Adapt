"""Recompute Fold D M8 batch, exposure, and RNG evidence from frozen files."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
M8 = HERE.parent
PAIR = M8.parent / "foldd_pair_contract_v1"
REMOTE = "/home/jovyan/pv_mq_m8_d_way2lg_v1"
FILES = {
    "completion.json": "be6a689953791664fdabff316dbd7ecedbea9c322c610fbb9e0a7decddfbe088",
    "exposure.json": "a32cf413ee180ba0f86bf2ab7a730d397de7e6dd1c5df319ccdad81dfe59d713",
    "initialization.json": "858341c79514551372046556042f7b6094374a6237383b0a550ec4494bdb9e09",
    "optimizer_actual_defaults.json": "9d63cc1e4fb32d46c348688146a9e8b10356a7bc3e8c1eabb9c483bac7c6e592",
    "optimizer_parameter_groups.json": "2e90da8a1aad158a22301a5847cea24bc89cfdb519ee751b4805209623cdc9f1",
    "startup.json": "c558eb79eb89a45836d59ddaade6bd6a662fcc3628cc8fc87fc10830a33a150a",
    "training_start_rng.json": "a8e641bc32bdb6344f4ba57248698f25cb32c010ff688832efb60d6a9a1e3252",
    "metrics.jsonl": "da5feb2ebb4c528796a4321942f2235efbaab5f341dc0a37c05a3ee04db5ad6d",
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def load(path, pin):
    b = path.read_bytes()
    check(sha(b) == pin, f"SHA256 {path.name}")
    return json.loads(b) if path.suffix == ".json" else b


def main():
    request_sha = "3c0efd0dc072cdc36ba61988e268d8276bf6dba1f02fc04427b1eb1e6691932b"
    q = load(M8/"PV_MQ_M8_D_request_v1.json",request_sha)
    launch_sha = "68be9ab6922b2a299d7d79f4b6a9c4d349a29dd4bb30972449678346939f5d01"
    launch = load(M8/"transport_way2lg_v1/PV_MQ_M8_D_single_launch_receipt_v1.json",launch_sha)
    control = {k:load(PAIR/Path(v["path"]).name,v["sha256"]) for k,v in q["controls"].items()}
    f = {k:load(HERE/k,v) for k,v in FILES.items()}
    pair,order = control["pair"],control["order"]
    start,done,init,rng = (f[k] for k in ("startup.json","completion.json","initialization.json","training_start_rng.json"))
    init_file = "669d35206663a8ddf1acc4aaa3f93ebada9788cfa7741091ee96d61d963fea4d"
    final_file = "debb640b8e04b611f9813184158bbe7d38bedaed95968701fabbdaa52b0368d8"
    init_state = "42971c521138087deb159677e3136207351182b2435f61a4af038bd45a12768e"
    final_state = "ef33fab6f73d9bac7d29b4f87af888b95b0bec58dfe4baddd8ab448a69b1fbc0"
    expected = pair["initial_state"]
    order_canonical = sha(json.dumps(order,sort_keys=True,separators=(",",":"),allow_nan=False).encode())
    remote_order_file_sha = "16fdeae7d6fd984b2ad368aaf268157400f1bdfafea26e7d9a5df95e6e99f445"
    check(remote_order_file_sha == q["controls"]["order"]["sha256"] == pair["inputs"]["order_sha256"],
          "on-server schedule bytes")
    check(start["request_sha256"] == launch["request_sha256"] == request_sha and launch["attempts_started"] == 1
          and start["construction"] == expected["construction"] and start["initial_file_sha256"] == init_file
          and init["persistent_state_sha256"] == expected["expected_per_arm_sha256"]["M8"] == init_state
          and init["seed"] == q["run_identity"]["seed"], "initial state chain")
    check(start["readiness"]["gpu"]["uuid"] == q["device"]["uuid"] and start["readiness"]["asset_count"] == 63,
          "device and reuse identity")
    check(all(rng[k]==v for k,v in pair["rng"]["cpu_reference"].items())
          and rng["numpy_state_meta"] == ["MT19937",624,0,0.]
          and re.fullmatch("[0-9a-f]{64}",rng["torch_cuda_state_sha256"]), "starting RNG contract")
    exposures = f["exposure.json"]
    check(init["order_sha256"] == exposures["order_sha256"] == done["order_sha256"] == order_canonical,
          "canonical order identity")
    counts = dict(forward=3900,backward=3900,clip=3900,step=3900,lr_scheduler=100,bn_scheduler=100)
    check(done["counts"] == counts and done["optimizer_updates"] == 3900 and done["traversals"] == 100
          and done["case_exposures"] == 31200 and done["checkpoint_sha256"] == final_file
          and done["scq_prime_run_identity"] == q["run_identity"]
          and not any(done[k] for k in ("bncal_executed","evaluation_executed","resume")), "termination")
    rows = [json.loads(b) for b in f["metrics.jsonl"].splitlines()]
    source = {r["case_id"]:r["source_id"] for r in control["rows"]}
    case_counter, source_counter, dropped = Counter(),Counter(),Counter()
    step = 0
    check(len(rows)==3900 and len(source)==315 and len(order["epochs"])==100, "expected dimensions")
    for epoch,e in enumerate(order["epochs"]):
        check(e["epoch"] == epoch and len(e["batches"])==39 and len(e["dropped"])==3, "epoch dimensions")
        dropped.update(e["dropped"])
        for batch, cases in enumerate(e["batches"]):
            r = rows[step]
            step += 1
            sources = [source[c] for c in cases]
            check(len(cases)==8 and r["case_ids"]==cases and r["source_ids"]==sources
                  and (r["epoch"],r["batch"],r["step"])==(epoch,batch,step) and r["optimizer_step_committed"] is True,
                  f"batch sequence step {step}")
            check(r["LR"]==[1e-4*max(.9**(epoch/21),.02)]*2 and r["BN_momentum"]==max(.9*.5**(epoch/21),.01)
                  and r["clip_max_norm"]==10 and r["loss_denoise"]==0
                  and all(math.isfinite(r[k]) and r[k]>=0 for k in ("loss","grad_norm_before_clip")), f"numerics step {step}")
            case_counter.update(cases)
            source_counter.update(sources)
    exp = control["exposure"]["per_arm"]
    check(step==3900 and dict(case_counter)==exp["by_case"]==exposures["case"]
          and dict(source_counter)==exp["by_source"]==exposures["source"]
          and dict(dropped)==exposures["dropped_case"]
          and {c:dropped[c] for c in source}==exp["dropped_by_case"], "exposure reconciliation")
    overlap = control["role"]["overlap_cases"]
    check(sum(case_counter[c] for c in overlap)==exp["br_ho_exposures"] and sum(dropped[c] for c in overlap)==exp["br_ho_dropped"],
          "authorized overlap reconciliation")
    optimizer = f["optimizer_actual_defaults.json"]
    groups = f["optimizer_parameter_groups.json"]
    check((optimizer["lr"],optimizer["betas"],optimizer["eps"],optimizer["amsgrad"])==(1e-4,[.9,.999],1e-8,False)
          and set(r["weight_decay"] for r in groups)=={0.,.0005}
          and len(groups)==len({r["name"] for r in groups}),"optimizer")
    result = dict(status="M8_D_FORMAL_READONLY_FREEZE_AUDIT_PASS",request_sha256=request_sha,launch_sha256=launch_sha,
                  pair_contract_sha256=q["controls"]["pair"]["sha256"],common_ledger_sha256=expected["common_ledger_sha256"],
                  start_rng=rng,start_rng_file_sha256=FILES["training_start_rng.json"],
                  initial_checkpoint=dict(path=REMOTE+"/initial_state.pth",bytes=159797234,sha256=init_file,
                                          independently_recomputed_state_sha256=init_state,state_keys=416),
                  final_checkpoint=dict(path=REMOTE+"/ckpt-last.pth",bytes=478872425,sha256=final_file,
                                        independently_recomputed_state_sha256=final_state,optimizer_states=405,
                                        bn_updates=3900,epoch=99,step=3900,rng_payload_present=True),
                  order_file_sha256=remote_order_file_sha,order_canonical_sha256=order_canonical,
                  full_batches_matched=step,epochs=100,exposures=sum(case_counter.values()),dropped=sum(dropped.values()),
                  br_ho_exposures=exp["br_ho_exposures"],br_ho_dropped=exp["br_ho_dropped"],
                  elapsed_seconds=done["elapsed_seconds"],files=FILES,
                  readback_limits=["Starting CUDA RNG is the saved runtime fingerprint and will be compared on T8 startup.",
                                  "No continuous whole-run GPU peak time series was saved."],
                  next_arm="T8_D",server_writes=0,new_training_steps=0)
    out = HERE/"PV_MQ_M8_D_formal_freeze_audit_v1.json"
    with out.open("x",encoding="utf8",newline="\n") as stream:
        json.dump(result,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write("\n")
    print(result["status"],sha(out.read_bytes()))


if __name__ == "__main__":
    main()

"""Independently verify Fold C paired training from the full frozen step ledgers."""

from collections import Counter
import json
import math
from pathlib import Path

from freeze_m8_c_request import T, T_AUDIT, AUDIT_NAME, frozen
import pv_mq_m8_c_train as m

HERE = Path(__file__).resolve().parent
C = HERE.parent / "foldc_pair_contract_v1"
M = HERE / "post_training_freeze_audit_v1"
T_DIR = T / "post_training_freeze_audit_v1"
REQUEST_SHA = "1a3a375793090363df52d5b7a87df433d275e9746720179f9d1988d95d068cd1"


def payload(folder, inventory, name):
    b = (folder / name).read_bytes()
    pin = inventory[name]
    m.need(pin == dict(bytes=len(b), sha256=m.digest(b)), "saved evidence " + name)
    return json.loads(b) if name.endswith(".json") else b


def compare_batches(log_m, log_t, order, sources):
    ma = [json.loads(line) for line in log_m.splitlines()]
    ta = [json.loads(line) for line in log_t.splitlines()]
    m.need(len(ma) == len(ta) == 3900 and len(order["epochs"]) == 100
           and order["case_ids"] == list(sources) and len(sources) == 315, "complete ledger and roster")
    exposures = [(Counter(), Counter()), (Counter(), Counter())]
    dropped = Counter()
    i = 0
    for epoch, row in enumerate(order["epochs"]):
        m.need(row["epoch"] == epoch and len(row["batches"]) == 39 and len(row["dropped"]) == 3
               and Counter([cid for batch in row["batches"] for cid in batch] + row["dropped"]) == Counter(sources.keys()),
               f"complete epoch {epoch}")
        dropped.update(row["dropped"])
        for batch, cases in enumerate(row["batches"]):
            expected = (i + 1, epoch, batch, cases, [sources[cid] for cid in cases])
            for log, (ecase, esrc) in zip((ma, ta), exposures, strict=True):
                r = log[i]
                m.need(tuple(r[k] for k in ("step", "epoch", "batch", "case_ids", "source_ids")) == expected
                       and len(r["case_ids"]) == 8 and r["optimizer_step_committed"] is True, f"paired batch {i+1}")
                m.need(r["LR"] == [1e-4 * max(.9 ** (epoch / 21), .02)] * 2
                       and r["BN_momentum"] == max(.9 * .5 ** (epoch / 21), .01)
                       and r["clip_max_norm"] == 10 and r["loss_denoise"] == 0
                       and all(math.isfinite(r[k]) and r[k] >= 0 for k in
                               ("loss", "loss_sparse", "loss_dense", "loss_reconstruction", "grad_norm_before_clip")),
                       f"numeric and schedule contract {i+1}")
                ecase.update(r["case_ids"])
                esrc.update(r["source_ids"])
            i += 1
    m.need(i == 3900 and exposures[0] == exposures[1], "full batch and both exposure recounts")
    return exposures[0][0], exposures[0][1], dropped


def main():
    q = frozen(HERE / m.REQUEST, REQUEST_SHA)
    t = frozen(T_DIR / AUDIT_NAME, T_AUDIT)
    obs = json.loads((M / "server_hash_inventory_v1.json").read_bytes())
    state = json.loads((M / "model_state_readback_v1.json").read_bytes())
    files = obs["files"]
    m.need(obs["output"] == m.OUTPUT and len(files) == 11 and all(obs["T8_C_same_files"].values())
           and t["status"] == "T8_C_FORMAL_READONLY_FREEZE_AUDIT_PASS"
           and q["t8_pair_receipt"]["sha256"] == T_AUDIT and q["t8_training_request_sha256"] == t["request_sha256"],
           "terminal lineage and paired file identity")
    check_mother = {k:t["shared_m8_initial"][k] for k in ("bytes","sha256")}
    m.need(t["shared_m8_initial"] == q["m8_initial"] and obs["shared_mother"] == files["initial_state.pth"] == check_mother,
           "M8 initial bytes identical to T8 frozen mother")
    m.need(state["initial_state"] == t["shared_m8_initial"]["state_sha256"] == q["initial_state"]["expected_per_arm_sha256"]["M8"]
           and state["keys"] == 416 and state["common_keys"] == 218
           and state["common_ledger"] == t["common_ledger_sha256"] == q["initial_state"]["common_ledger_sha256"],
           "model tensor readback")
    start, done, init, rng, seen_m = (payload(M,files,n) for n in
        ("startup.json","completion.json","initialization.json","training_start_rng.json","exposure.json"))
    seen_t = payload(T_DIR,t["files"],"exposure.json")
    rng_t = payload(T_DIR,t["files"],"training_start_rng.json")
    m.need(start["request_sha256"] == REQUEST_SHA and start["reused_m8_initial"] == q["m8_initial"]
           and start["training_initial"] == dict(path=m.OUTPUT + "/initial_state.pth", **files["initial_state.pth"],
                                                 state_sha256=state["initial_state"], state_keys=416)
           and init["persistent_state_sha256"] == state["initial_state"]
           and start["replacement_count"] == 0
           and all(start["readiness"]["gpu"][k] == v for k,v in q["device"].items())
           and start["readiness"]["training_input_count"] == 315, "startup state and device")
    m.need(rng == rng_t == t["rng_start"] == q["expected_start_rng"]
           and files["training_start_rng.json"]["sha256"] == t["rng_start_file_sha256"], "first-step RNG byte identity")
    expected_counts = dict(forward=3900,backward=3900,clip=3900,step=3900,lr_scheduler=100,bn_scheduler=100)
    m.need(done["scq_prime_run_identity"] == m.IDENTITY and done["counts"] == t["terminal"]["counts"] == expected_counts
           and done["optimizer_updates"] == 3900 and done["traversals"] == 100 and done["case_exposures"] == 31200
           and done["checkpoint_sha256"] == files["ckpt-last.pth"]["sha256"] and state["optimizer_slots"] == 405
           and state["optimizer_steps"] == [3900] and state["bn"] == 3900
           and state["rng_keys"] == ["numpy","python","torch_cpu","torch_cuda"]
           and not any(done[k] for k in ("bncal_executed","evaluation_executed","resume")), "completion proof")
    controls = {n:frozen(C / Path(q["controls"][n]["path"]).name, q["controls"][n]["sha256"])
                for n in ("rows","order","exposure","role")}
    order = controls["order"]
    order_hash = m.digest(json.dumps(order,sort_keys=True,separators=(",",":"),allow_nan=False).encode())
    m.need(files["order_plan.json"]["sha256"] == q["controls"]["order"]["sha256"] == t["order_file_sha256"]
           and order_hash == done["order_sha256"] == init["order_sha256"] == t["order_canonical_sha256"]
           == seen_m["order_sha256"] == seen_t["order_sha256"], "shared order SHA256")
    rows_m = payload(M,files,"metrics.jsonl")
    rows_t = payload(T_DIR,t["files"],"metrics.jsonl")
    case, src, dropped = compare_batches(rows_m,rows_t,order,{x["case_id"]:x["source_id"] for x in controls["rows"]})
    exp = controls["exposure"]["per_arm"]
    m.need(dict(case) == exp["by_case"] == seen_m["case"] == seen_t["case"]
           and dict(src) == exp["by_source"] == seen_m["source"] == seen_t["source"]
           and dict(dropped) == seen_m["dropped_case"] == seen_t["dropped_case"]
           and {k:dropped[k] for k in case} == exp["dropped_by_case"], "per-case/source/drop counts")
    overlap = controls["role"]["overlap_cases"]
    m.need(len(overlap) == 30 and sum(case[k] for k in overlap) == exp["br_ho_exposures"]
           and sum(dropped[k] for k in overlap) == exp["br_ho_dropped"], "approved overlap counts")
    result = dict(status="M8_C_FORMAL_READONLY_PAIR_FREEZE_AUDIT_PASS", request_sha256=REQUEST_SHA,
        t8_audit_sha256=T_AUDIT, pair_contract_sha256=t["pair_contract_sha256"], mother=q["m8_initial"],
        initial_checkpoint=start["training_initial"], final_checkpoint=dict(path=m.OUTPUT+"/ckpt-last.pth",
            state_sha256=state["final_state"], **files["ckpt-last.pth"]),
        same_rng=rng, rng_sha256=files["training_start_rng.json"]["sha256"], common_ledger_sha256=state["common_ledger"],
        order_file_sha256=files["order_plan.json"]["sha256"], order_canonical_sha256=order_hash,
        full_batches_matched=3900, sources=len(src), cases=len(case), exposures_per_arm=sum(case.values()),
        dropped_per_arm=sum(dropped.values()), BR_HO_training_exposures_per_arm=exp["br_ho_exposures"],
        per_case=dict(case), per_source=dict(src), dropped_by_case=dict(dropped),
        files=files, terminal=done, model_state_readback=state, added_steps=0, remote_writes=0)
    out=M/"PV_MQ_M8_C_formal_pair_freeze_audit_v1.json"
    with out.open("x",encoding="utf8",newline="\n") as f:
        json.dump(result,f,sort_keys=True,allow_nan=False)
        f.write("\n")
    print(json.dumps(dict(status=result["status"],receipt_sha256=m.digest(out.read_bytes()),
                          batches=result["full_batches_matched"],exposures=result["exposures_per_arm"])))


if __name__ == "__main__":
    main()

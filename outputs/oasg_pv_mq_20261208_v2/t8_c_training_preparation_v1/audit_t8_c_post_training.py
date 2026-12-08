"""Independently freeze the completed T8_C training and shared M8 mother."""

from collections import Counter
import json
import math
from pathlib import Path

from freeze_t8_c_request import C_PAIR_SHA, PAIR, frozen
from install_t8_c_once import HERE as TRANSPORT, PREFIX
import pv_mq_t8_c_train as c

HERE = Path(__file__).resolve().parent
OUT = HERE / "post_training_freeze_audit_v1"
REQUEST_SHA = "5cee3584394f74a55c20bc3019ee84b5c5c019317a97e938061a46dad8aaae6e"
LAUNCH_SHA = "c0b665b0b2e6734e507c1a2f00ee9fa97251ec411dd4ec825247d48335114bdc"
AUDIT = "PV_MQ_T8_C_formal_freeze_audit_v1.json"


def emit(path, data):
    with path.open("x", encoding="utf8", newline="\n") as f:
        json.dump(data, f, sort_keys=True, allow_nan=False)
        f.write("\n")


def main():
    q = frozen(HERE / c.REQUEST, REQUEST_SHA)
    launch = frozen(TRANSPORT / (PREFIX + "single_launch_receipt_v1.json"), LAUNCH_SHA)
    pair = frozen(PAIR / "PV_MQ_FOLDC_pair_contract_v1.json", C_PAIR_SHA)
    c.need(launch["request_sha256"] == REQUEST_SHA and launch["attempts_started"] == 1
           and launch["automatic_retry"] is False and launch["output"] == q["output"], "single authorized lifecycle")
    control = {n: frozen(PAIR / row["path"], row["sha256"]) for n, row in pair["rows"].items() if n in ("rows","order","exposure","role")}
    inventory = json.loads((OUT / "server_file_inventory_v1.json").read_bytes())
    native = json.loads((OUT / "model_state_readback_v1.json").read_bytes())
    files = inventory["files"]
    c.need(inventory["output"] == c.OUTPUT and inventory["process_state"] in (None, "Z")
           and len(files) == 12 and files["order_plan.json"]["sha256"] == q["controls"]["order"]["sha256"],
           "complete closed output")
    local = {}
    for name, pin in files.items():
        if not name.endswith(".pth") and name != "order_plan.json":
            data = (OUT / name).read_bytes()
            c.need(len(data) == pin["bytes"] and c.digest(data) == pin["sha256"], "local evidence hash " + name)
            local[name] = json.loads(data) if name.endswith(".json") else data
    start, done, init, rng = (local[n] for n in ("startup.json", "completion.json", "initialization.json", "training_start_rng.json"))
    spec = q["initial_state"]
    c.need(start["request_sha256"] == REQUEST_SHA and start["construction"] == spec["construction"]
           and start["replacement_count"] == native["replacements"] == 22 and native["common_keys"] == 218
           and native["common_ledger"] == spec["common_ledger_sha256"]
           and native["m8_state"] == spec["expected_per_arm_sha256"]["M8"]
           and native["t8_state"] == spec["expected_per_arm_sha256"]["T8"] == init["persistent_state_sha256"]
           and native["keys"] == [416, 306, 306] and init["seed"] == c.SEED, "actual checkpoint tensor identity")
    for name, key, keys, state in (("shared_m8_initial.pth", "shared_m8_initial", 416, native["m8_state"]),
                                    ("initial_state.pth", "training_initial", 306, native["t8_state"])):
        c.need(start[key] == dict(path=q["output"] + "/" + name, **files[name], state_sha256=state, state_keys=keys),
               name)
    c.need(start["initial_file_sha256"] == files["initial_state.pth"]["sha256"]
           and start["readiness"]["training_input_count"] == 315
           and all(q["device"][k] == start["readiness"]["gpu"][k] for k in q["device"]), "GPU and input binding")
    c.need(rng == q["expected_start_rng"] and all(rng[k] == v for k, v in q["cpu_rng_reference"].items())
           and files["training_start_rng.json"]["sha256"] == q["first_step_rng_source_sha256"], "frozen RNG proof")
    expected_counts = dict(forward=3900, backward=3900, clip=3900, step=3900, lr_scheduler=100, bn_scheduler=100)
    c.need(done["scq_prime_run_identity"] == q["run_identity"] and done["counts"] == expected_counts
           and done["optimizer_updates"] == 3900 and done["case_exposures"] == 31200 and done["traversals"] == 100
           and done["checkpoint_sha256"] == files["ckpt-last.pth"]["sha256"] and native["bn"] == 3900
           and native["opt_slots"] == 295 and native["opt_steps"] == [3900]
           and native["rng_keys"] == ["numpy","python","torch_cpu","torch_cuda"]
           and not any(done[k] for k in ("bncal_executed","evaluation_executed","resume")), "terminal checkpoint")
    order = control["order"]
    order_sha = c.digest(json.dumps(order, sort_keys=True, separators=(",",":"), allow_nan=False).encode())
    exposure = local["exposure.json"]
    c.need(order_sha == done["order_sha256"] == init["order_sha256"] == exposure["order_sha256"], "canonical order")
    source = {r["case_id"]:r["source_id"] for r in control["rows"]}
    metrics = [json.loads(line) for line in local["metrics.jsonl"].splitlines()]
    c.need(len(metrics) == 3900 and len(order["epochs"]) == 100 and len(source) == 315, "training population")
    per_case, per_source, dropped = Counter(), Counter(), Counter()
    index = 0
    for epoch, row in enumerate(order["epochs"]):
        c.need(row["epoch"] == epoch and len(row["batches"]) == 39 and len(row["dropped"]) == 3
               and Counter([x for b in row["batches"] for x in b] + row["dropped"]) == Counter(source.keys()), "epoch coverage")
        dropped.update(row["dropped"])
        for batch, cases in enumerate(row["batches"]):
            step = metrics[index]
            sources = [source[x] for x in cases]
            index += 1
            c.need((step["step"],step["epoch"],step["batch"]) == (index,epoch,batch)
                   and cases == step["case_ids"] and sources == step["source_ids"] and len(cases)==8
                   and step["optimizer_step_committed"] is True, f"batch identity {index}")
            c.need(step["LR"] == [1e-4*max(.9**(epoch/21),.02)]*2
                   and step["BN_momentum"] == max(.9*.5**(epoch/21),.01)
                   and step["clip_max_norm"] == 10 and step["loss_denoise"] == 0
                   and all(math.isfinite(step[k]) and step[k]>=0 for k in
                           ("loss","loss_sparse","loss_dense","loss_reconstruction","grad_norm_before_clip")), f"numerics {index}")
            per_case.update(cases)
            per_source.update(sources)
    expected = control["exposure"]["per_arm"]
    c.need(dict(per_case) == expected["by_case"] == exposure["case"]
           and dict(per_source) == expected["by_source"] == exposure["source"]
           and dict(dropped) == exposure["dropped_case"]
           and {k:dropped[k] for k in source} == expected["dropped_by_case"], "independent counts")
    overlap = control["role"]["overlap_cases"]
    c.need(len(overlap) == 30 and sum(per_case[k] for k in overlap) == expected["br_ho_exposures"]
           and sum(dropped[k] for k in overlap) == expected["br_ho_dropped"], "training-only overlap exposure")
    result = dict(status="T8_C_FORMAL_READONLY_FREEZE_AUDIT_PASS", request_sha256=REQUEST_SHA, launch_sha256=LAUNCH_SHA,
        pair_contract_sha256=C_PAIR_SHA, shared_m8_initial=start["shared_m8_initial"], t8_initial=start["training_initial"],
        t8_final=dict(path=q["output"]+"/ckpt-last.pth", state_sha256=native["final_state"], **files["ckpt-last.pth"]),
        rng_start=rng, rng_start_file_sha256=files["training_start_rng.json"]["sha256"], common_ledger_sha256=native["common_ledger"],
        order_file_sha256=files["order_plan.json"]["sha256"], order_canonical_sha256=order_sha,
        full_batches_matched=index, exposures=sum(per_case.values()), dropped=sum(dropped.values()), sources=len(per_source),
        BR_HO_training_exposures=expected["br_ho_exposures"], BR_HO_dropped=expected["br_ho_dropped"],
        by_case=dict(per_case), by_source=dict(per_source), dropped_by_case=dict(dropped),
        terminal=done, checkpoint_readback=native, files=files, remote_writes=0, training_steps_added=0)
    emit(OUT / AUDIT, result)
    print(json.dumps(dict(sha256=c.digest((OUT / AUDIT).read_bytes()), full_batches=index, sources=len(per_source),
                          br_ho_training_exposures=expected["br_ho_exposures"])))


if __name__ == "__main__":
    main()

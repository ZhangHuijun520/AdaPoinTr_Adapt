"""Verify the completed Fold D T8 training run against frozen M8 evidence."""

from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARM = HERE.parent
ROOT = ARM.parent
M8 = ROOT / "m8_d_training_preparation_v1/post_training_freeze_audit_v1"
PAIR = ROOT / "foldd_pair_contract_v1"
TRANSPORT = ARM / "transport_way2lg_v1"
REMOTE = "/home/jovyan/pv_mq_t8_d_way2lg_v1"
REQUEST = "f21989ee11888b9d3c60e21f44533e7d5615d849e2e187f4226b57ec432d12f7"
LAUNCH = "1415244b0f12934ef9e2e93b5ec5823487628f7d48beaf05acda6e78a21529d7"
INSTALL = "55da64063a30d6e4c66573d7f7f1847e8b75404286053154a026f61e7598c7b4"
M8_AUDIT = "547f68f8e9070e62c4c68e0a496b868199d1047a02c9f240615e901696b0c944"
FILES = {
    "initial_state.pth": (126976590, "9de592cc12320ed91cbdbfed878e055fd6a15fc24482a2a7ebd42d927d4a77af"),
    "ckpt-last.pth": (380400033, "b995bb7f96d4b4e040a2e70d5b7229bed280cfde0a4a2326c94b3f44641f0c18"),
    "completion.json": (654, "29867404e3d84c1fb82839a4bb4b37f7ae31429c0223d7ab24b4ad8ea562674e"),
    "exposure.json": (18843, "a32cf413ee180ba0f86bf2ab7a730d397de7e6dd1c5df319ccdad81dfe59d713"),
    "initialization.json": (298, "ea697498af05f7eb62bf86c90e0304cd08f3538ff5a9e7a13be31be997e91906"),
    "optimizer_actual_defaults.json": (223, "9d63cc1e4fb32d46c348688146a9e8b10356a7bc3e8c1eabb9c483bac7c6e592"),
    "optimizer_parameter_groups.json": (50510, "c6d630043c63dfcb055b022b9198db860c609966dd5b99dde8f30f36011ce318"),
    "order_plan.json": (1248506, "16fdeae7d6fd984b2ad368aaf268157400f1bdfafea26e7d9a5df95e6e99f445"),
    "startup.json": (1772, "97827c7167f4a3179fd5efff3470641dc7164b8942253c8d7bbad99efec5bb26"),
    "training_start_rng.json": (455, "a8e641bc32bdb6344f4ba57248698f25cb32c010ff688832efb60d6a9a1e3252"),
    "metrics.jsonl": (2820400, "95b48ba1b55dcaa79f4173c08ec6d4a408b3a5a391554bdf354a18f204d15727"),
}
CHECKPOINT_READBACK = {
    "m8_initial_file_sha256": "669d35206663a8ddf1acc4aaa3f93ebada9788cfa7741091ee96d61d963fea4d",
    "m8_initial": "42971c521138087deb159677e3136207351182b2435f61a4af038bd45a12768e",
    "t8_initial": "a0a784fbb3733824074c29d4025ced20d739286c40b7a28325b023ef8ddbe238",
    "t8_final": "8d8d0100dad4f169cdf71e4b0eee6691a4dd993e804c728ad4a61ce8d8170d39",
    "common_keys": 218,
    "replacement_count": 22,
    "common_ledger": "fd895f013e2049e7a39d5895e50cf0a2fa1c00a3dad07794511d6b28fe8f97b3",
    "m8_keys": 416,
    "t8_keys": 306,
    "epoch": 99,
    "updates": 3900,
    "optimizer_states": 295,
    "bn": {"increase_dim.1.num_batches_tracked": 3900},
    "rng": ["python", "numpy", "torch_cpu", "torch_cuda"],
}
NO_ADAMW_STATE = {
    "base_model.encoder.norm.weight",
    "base_model.encoder.norm.bias",
    *(f"base_model.query_ranking.{layer}.{suffix}" for layer in (0, 2, 4) for suffix in ("weight", "bias")),
}


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def verified(path, digest, size=None):
    raw = path.read_bytes()
    check(sha256(raw).hexdigest() == digest and (size is None or len(raw) == size), str(path))
    return json.loads(raw) if path.suffix == ".json" else raw


def main():
    q = verified(ARM / "PV_MQ_T8_D_request_v1.json", REQUEST)
    launch = verified(TRANSPORT / "PV_MQ_T8_D_single_launch_receipt_v1.json", LAUNCH)
    verified(TRANSPORT / "PV_MQ_T8_D_independent_post_install_audit_v1.json", INSTALL)
    m8 = verified(M8 / "PV_MQ_M8_D_formal_freeze_audit_v1.json", M8_AUDIT)
    controls = {key: verified(PAIR / Path(q["controls"][key]["path"]).name, q["controls"][key]["sha256"], q["controls"][key]["bytes"])
                for key in ("pair", "order", "exposure", "rows", "role")}
    t = {name: verified(HERE / name, digest, size) for name, (size, digest) in FILES.items()
         if (HERE / name).is_file()}
    check(len(t) == 8, "local evidence inventory")
    m = {name: verified(M8 / name, m8["files"][name]) for name in (
        "startup.json", "training_start_rng.json", "initialization.json", "metrics.jsonl",
        "exposure.json", "optimizer_actual_defaults.json", "optimizer_parameter_groups.json", "completion.json")}
    pair, order = controls["pair"], controls["order"]
    readback = CHECKPOINT_READBACK
    start, initial, done = (t[name] for name in ("startup.json", "initialization.json", "completion.json"))
    check(q["m8_formal_audit_sha256"] == M8_AUDIT and q["m8_initial"] == m8["initial_checkpoint"], "M8 audit binding")
    check(launch["request_sha256"] == start["request_sha256"] == REQUEST
          and launch["installation_audit_sha256"] == INSTALL and launch["attempts_started"] == 1
          and launch["automatic_retry"] is False, "launch chain")
    check(start["backend"] == m["startup.json"]["backend"]
          and start["construction"] == m["startup.json"]["construction"] == pair["initial_state"]["construction"]
          and start["readiness"]["gpu"]["uuid"] == m["startup.json"]["readiness"]["gpu"]["uuid"] == q["device"]["uuid"]
          and start["readiness"]["asset_count"] == 63, "shared backend, construction and GPU")
    expected = pair["initial_state"]
    check(readback["common_ledger"] == expected["common_ledger_sha256"] == m8["common_ledger_sha256"]
          and readback["m8_initial_file_sha256"] == start["m8_initial_sha256"] == m8["initial_checkpoint"]["sha256"]
          and start["initial_file_sha256"] == FILES["initial_state.pth"][1]
          and readback["m8_initial"] == expected["expected_per_arm_sha256"]["M8"] == m["initialization.json"]["persistent_state_sha256"]
          and readback["t8_initial"] == expected["expected_per_arm_sha256"]["T8"] == initial["persistent_state_sha256"]
          and start["replacement_count"] == readback["replacement_count"] == 22, "checkpoint initialization chain")
    rng = t["training_start_rng.json"]
    check(rng == m["training_start_rng.json"] == m8["start_rng"] == q["m8_start_rng"]
          and FILES["training_start_rng.json"][1] == m8["start_rng_file_sha256"]
          and all(rng[k] == v for k, v in pair["rng"]["cpu_reference"].items()), "paired runtime RNG")
    order_sha = sha256(json.dumps(order, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    check(FILES["order_plan.json"][1] == q["controls"]["order"]["sha256"] == m8["order_file_sha256"]
          and order_sha == m8["order_canonical_sha256"] == initial["order_sha256"] == done["order_sha256"]
          == t["exposure.json"]["order_sha256"], "full frozen order identity")
    counts = dict(forward=3900, backward=3900, clip=3900, step=3900, lr_scheduler=100, bn_scheduler=100)
    check(done["counts"] == m["completion.json"]["counts"] == counts
          and done["optimizer_updates"] == readback["updates"] == 3900 and done["traversals"] == 100
          and done["case_exposures"] == 31200 and done["checkpoint_sha256"] == FILES["ckpt-last.pth"][1]
          and done["scq_prime_run_identity"] == q["run_identity"]
          and not any(done[k] for k in ("bncal_executed", "evaluation_executed", "resume")), "T8 termination")
    check(t["optimizer_actual_defaults.json"] == m["optimizer_actual_defaults.json"], "AdamW defaults")
    source = {row["case_id"]: row["source_id"] for row in controls["rows"]}
    t_rows, m_rows = ([json.loads(line) for line in arm["metrics.jsonl"].splitlines()] for arm in (t, m))
    check(len(source) == 315 and len(order["epochs"]) == 100 and len(t_rows) == len(m_rows) == 3900, "ledger dimensions")
    cases_seen, sources_seen, dropped = Counter(), Counter(), Counter()
    step = 0
    for epoch, record in enumerate(order["epochs"]):
        check(record["epoch"] == epoch and len(record["batches"]) == 39 and len(record["dropped"]) == 3
              and Counter(case for batch in record["batches"] for case in batch) + Counter(record["dropped"]) == Counter(source.keys()),
              f"epoch inventory {epoch}")
        dropped.update(record["dropped"])
        for batch, cases in enumerate(record["batches"]):
            sources = [source[case] for case in cases]
            for row in (t_rows[step], m_rows[step]):
                check((row["step"], row["epoch"], row["batch"]) == (step + 1, epoch, batch)
                      and len(cases) == 8 and row["case_ids"] == cases and row["source_ids"] == sources
                      and row["optimizer_step_committed"] is True, f"batch identity {step + 1}")
                check(row["LR"] == [1e-4 * max(.9 ** (epoch / 21), .02)] * 2
                      and row["BN_momentum"] == max(.9 * .5 ** (epoch / 21), .01)
                      and row["clip_max_norm"] == 10 and row["loss_denoise"] == 0
                      and all(math.isfinite(row[key]) and row[key] >= 0 for key in (
                          "loss", "loss_sparse", "loss_dense", "loss_reconstruction", "grad_norm_before_clip")),
                      f"step numerics {step + 1}")
            cases_seen.update(cases)
            sources_seen.update(sources)
            step += 1
    exp = controls["exposure"]["per_arm"]
    for arm in (t, m):
        seen = arm["exposure.json"]
        check(dict(cases_seen) == seen["case"] == exp["by_case"]
              and dict(sources_seen) == seen["source"] == exp["by_source"]
              and dict(dropped) == seen["dropped_case"]
              and {case: dropped[case] for case in source} == exp["dropped_by_case"], "exposure ledger")
    overlap = controls["role"]["overlap_cases"]
    check(len(overlap) == 30 and sum(cases_seen[case] for case in overlap) == exp["br_ho_exposures"]
          and sum(dropped[case] for case in overlap) == exp["br_ho_dropped"], "overlap exposure")
    for arm, slots in ((t, readback["optimizer_states"]), (m, m8["final_checkpoint"]["optimizer_states"])):
        groups = arm["optimizer_parameter_groups.json"]
        names = {row["name"] for row in groups}
        check(len(groups) == len(names) and NO_ADAMW_STATE <= names and len(names - NO_ADAMW_STATE) == slots
              and {row["weight_decay"] for row in groups} == {0., .0005}, "optimizer slots and weight decay")
    result = dict(
        status="T8_D_FORMAL_READONLY_FREEZE_AUDIT_PASS",
        request_sha256=REQUEST, launch_sha256=LAUNCH, installation_audit_sha256=INSTALL,
        m8_audit_sha256=M8_AUDIT, run_identity=q["run_identity"], gpu_uuid=q["device"]["uuid"],
        output_directory=REMOTE, files={name: dict(bytes=size, sha256=digest) for name, (size, digest) in FILES.items()},
        checkpoint_readback=readback, runtime_rng=rng, order_canonical_sha256=order_sha,
        optimizer_checkpoint_readback=dict(t8_configured=303, m8_configured=413,
                                           steps_of_all_allocated_states=3900,
                                           same_parameters_without_state=sorted(NO_ADAMW_STATE)),
        full_batches_matched=step, epochs=100, cases=len(cases_seen), sources=len(sources_seen),
        exposures_per_arm=sum(cases_seen.values()), dropped_per_arm=sum(dropped.values()),
        exposure_by_case=dict(cases_seen), exposure_by_source=dict(sources_seen), dropped_by_case=dict(dropped),
        br_ho_cases=len(overlap), br_ho_exposures_per_arm=exp["br_ho_exposures"], br_ho_dropped_per_arm=exp["br_ho_dropped"],
        elapsed_seconds=done["elapsed_seconds"], counts=counts, server_writes=0, new_training_steps=0,
    )
    out = HERE / "PV_MQ_T8_D_formal_freeze_audit_v1.json"
    with out.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
    print(result["status"], result["sources"], sha256(out.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()

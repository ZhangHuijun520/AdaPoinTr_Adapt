"""Freeze the Fold C pair using the audited Fold D measurement lifecycle."""

import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

from verify_resource_c_readiness import HERE, MQ, OUTPUT, SCOPE_SHA, STAGE, WALL, assets, core, frozen, local, read, record, remote

READY = HERE / "PV_MQ_MT_C_resource_readiness_v1.json"
READY_SHA = "ed110a19b7394262299a6ad403118c5849474e691884580eb88a533cd15986e8"
D = MQ / "resource_fd_preparation_v1"
ENTRY = "pv_mq_resource_c_once.py"
LAUNCH = "launch_pv_mq_resource_c_once.sh"
REQUEST = "PV_MQ_MT_C_resource_request_v1.json"


def write(path, data):
    if path.exists():
        assert path.read_bytes() == data, path
    else:
        with path.open("xb") as f:
            f.write(data)


def encode(q):
    return (json.dumps(q, sort_keys=True, allow_nan=False) + "\n").encode()


def build_sources(previous):
    code = (D / "pv_mq_resource_d_once.py").read_text(encoding="utf-8")
    substitutions = {
        "pv_mq_resource_d_": "pv_mq_resource_c_",
        "PV_MQ_MT_D_resource_request": "PV_MQ_MT_C_resource_request",
        "PV_MQ_MT_D_RESOURCE_ONCE_V1": "PV_MQ_MT_C_RESOURCE_ONCE_V1",
        'q["fold"] == "D"': 'q["fold"] == "C"',
        'fold="D"': 'fold="C"',
        '("device", "hostname", "uid", "python", "batch")': '("device", "hostname", "uid", "python")',
        "native, assets = p0.collect_native_assets(old)": """native, assets = p0.collect_native_assets(q)
    need(native["run"]["fold"] == "C" and native["implementation"]["oasg_entry"] == q["foldc_constructor"]
         and all(native[k] == q["batch"][k] for k in ("data_root", "order", "point_manifest")), "Fold C historical training source")
    exact(q["foldc_adapter"])""",
        'p0.prepare_modules(native, Path(q["stage"]), old)': 'source("pv_mq_resource_foldc_adapter", q["foldc_adapter"]).prepare_modules(p0, native, Path(q["stage"]), old)',
        'p0.load_batch(old, np, mods["training_runtime"])': '''p0.load_batch(q, np, mods["training_runtime"])
                for value, key in ((x, "d8_stack_sha256"), (y, "g8_stack_sha256")):
                    need(sha(value.numpy().tobytes(order="C")) == q["batch"][key], "Fold C stacked batch bytes")''',
        "native, _ = p0.collect_native_assets(old)": "native, _ = p0.collect_native_assets(q)",
        "and q[\"limits\"][\"wall_s\"] == 3300 and": '''and q["limits"]["wall_s"] == 3300 and
         q["input_scope_sha256"] == "''' + SCOPE_SHA + '''" and
         q["readiness_sha256"] == "''' + READY_SHA + '''" and''',
    }
    for before, after in substitutions.items():
        assert before in code, before
        code = code.replace(before, after)
    launch_path = D / "launch_pv_mq_resource_d_once.sh"
    launch = launch_path.read_text(encoding="utf-8").replace("pv_mq_resource_d_", "pv_mq_resource_c_")
    launch = launch.replace("PV_MQ_MT_D_resource_request", "PV_MQ_MT_C_resource_request")
    for previous_path in (D / "pv_mq_resource_d_once.py", launch_path):
        assert record(previous_path)["sha256"] == previous["payload"][previous_path.name]["sha256"]
    compile(code, str(HERE / ENTRY), "exec")
    write(HERE / ENTRY, code.encode())
    write(HERE / LAUNCH, launch.encode())


def compile_request():
    scope, budget, audit, train, checkpoints, _ = local()
    ready = frozen(READY, READY_SHA)
    assert ready["scope_sha256"] == SCOPE_SHA
    d_pin = scope["inference"]["historical_binding"]
    d = frozen(Path(d_pin["path"]), d_pin["sha256"])
    pair_pin = scope["evidence"]["pair"]
    pair = frozen(Path(pair_pin["path"]), pair_pin["sha256"])
    native_pin = pair["historical_training_request"]
    native = frozen(Path(native_pin["path"]), native_pin["sha256"])
    assert native["order"]["sha256"] == scope["training"]["selection_order"]["sha256"]
    assert native["point_manifest"]["sha256"] == scope["evidence"]["point_manifest"]["sha256"]
    assert native["data_root"] == pair["C_data_root"] and ready["checkpoints"] == checkpoints
    assert native["implementation"]["oasg_entry"] == pair["C_entry"]
    t, m = audit["T8"], audit["M8"]
    mr = m["model_state_readback"]
    assert record(Path(native_pin["path"])) == native_pin
    assert mr["optimizer_steps"] == t["checkpoint_readback"]["opt_steps"] == [3900]
    assert m["terminal"]["counts"]["step"] == t["terminal"]["counts"]["step"] == 3900
    assert ready["window"]["prediction_resource_remaining_seconds"] >= WALL + 20
    build_sources(d)
    payload = {name:record(HERE / name, PurePosixPath(STAGE) / name) for name in (ENTRY,LAUNCH)}
    rows = [{k:r[k] for k in ("case_id","bytes","sha256")} |
            dict(path=r["remote_path"],partial_sha256=r["d8_row_bytes_sha256"],target_sha256=r["g8_row_bytes_sha256"])
            for r in scope["training"]["cases"]]
    assert [r["path"] for r in rows] == [r["path"] for r in ready["training"]]
    j0 = frozen(Path(scope["evidence"]["j0"]["path"]), scope["evidence"]["j0"]["sha256"])
    roster_pin = scope["evidence"]["bridge_roster_identity"]
    roster = frozen(Path(roster_pin["path"]), roster_pin["sha256"])
    sealed = sorted({a["source_id"] for split in ("CA","HO_identity_only") for a in roster[split]})
    batch = {k:native[k] for k in ("order","point_manifest","data_root")} | dict(
        cases=rows, sealed_sources=sealed,
        sealed_cases=sorted(set(j0["folds"]["C"]["BR_CA_overlap"] + j0["folds"]["C"]["BR_HO_overlap"])),
        d8_stack_sha256=scope["training"]["d8_stack_sha256"],g8_stack_sha256=scope["training"]["g8_stack_sha256"])
    for arm, pin in checkpoints.items():
        pin["state_sha256"] = (m["final_checkpoint"] if arm=="M8" else t["t8_final"])["state_sha256"]
    q = {k:d[k] for k in ("arms","automatic_retry","cases","per_arm_calls","updates_per_arm","input_precision","limits",
                           "cold_policy","e2e_policy","dispatch_policy","p0_worker","p0_request","seed")}
    q.update(schema="PV_MQ_MT_C_RESOURCE_ONCE_V1",status="PENDING_EXPLICIT_AUTHORIZATION",
             stage=STAGE,output=OUTPUT,fold="C",schedule=scope["inference"]["schedule"],inputs=scope["inference"]["inputs"],
             batch=batch,checkpoints=checkpoints,foldc_adapter=train["T8"]["payload"]["pv_mq_t8_c_train.py"],
             foldc_constructor=pair["C_entry"],historical_train_request=train["T8"]["historical_train_request"],
             construction=train["T8"]["initial_state"]["construction"],payload=payload,
             optimizer_slots=dict(M8=mr["optimizer_slots"],T8=t["checkpoint_readback"]["opt_slots"]),
             saved_train_wall_seconds={arm:a["terminal"]["elapsed_seconds"] for arm,a in audit.items()},
             prior_prediction_seconds=budget["budget_seconds"]["accounted_worker_wall"]["Native210"],
             source_pins={k:v["sha256"] for k,v in budget["evidence"].items()},
             input_scope_sha256=SCOPE_SHA,readiness_sha256=READY_SHA,resource_window=ready["window"])
    q.update({k:train["T8"][k] for k in ("hostname","uid","device","python","parent_devices")})
    assert q["construction"]["run_identity"] == dict(variant="A",fold="C",seed=q["seed"])
    return q


def check_remote_dependencies(q):
    observed = core(q)
    assert observed["gpu"] == q["device"] and observed["host"] == q["hostname"] and not observed["compute_apps"]
    assert not any(observed["targets_present"].values()) and observed["gpu_free_mib"] >= q["limits"]["min_gpu_free_mib"]
    keys = ("p0_worker","p0_request","foldc_adapter","python")
    assert len(assets([q[k] for k in keys[:2]], False)) == 2
    assert len(assets([q[k] for k in keys[2:]] + [q["batch"]["order"],q["batch"]["point_manifest"]], False)) == 4
    result = remote(f"""
import json
from pathlib import Path
import hashlib
p={q['p0_worker']!r};a=Path(p['path']);b=a.read_bytes()
assert a.resolve(strict=True)==a and len(b)==p['bytes'] and hashlib.sha256(b).hexdigest()==p['sha256']
g={{'__name__':'fold_c_resource_readonly'}}
exec(compile(b,str(a),'exec'),g)
e=g['exact'];old=json.loads(e({q['p0_request']!r}).read_bytes())
native,pins=g['collect_native_assets']({{'historical_train_request':{q['historical_train_request']!r}}})
assert native['run']['fold']=='C' and native['implementation']['oasg_entry']=={q['foldc_constructor']!r}
pins+=[old['payload']['attention_8k.py'],native['order'],native['point_manifest']]
for r in pins:e(r)
print(json.dumps(dict(native_asset_paths=len({{r['path'] for r in pins}}),model_calls=0,remote_writes=0)))
""")
    assert result["native_asset_paths"] > 0 and result["model_calls"] == result["remote_writes"] == 0
    return result


def check_cpu(q):
    spec = importlib.util.spec_from_file_location("resource_c_contract", HERE / ENTRY)
    worker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(worker)
    assert q["schedule"] == worker.expected_schedule() and q["per_arm_calls"] == worker.PER_ARM
    with TemporaryDirectory(dir=HERE) as directory:
        folder = Path(directory).resolve()
        path = folder / REQUEST
        sample = dict(q,stage=str(folder))
        raw = encode(sample)
        path.write_bytes(raw)
        assert worker.read_request(path, hashlib.sha256(raw).hexdigest(), stage=str(folder)) == sample
        for key,value in (("fold","D"),("readiness_sha256","0"*64)):
            bad = encode(dict(sample, **{key:value}))
            path.write_bytes(bad)
            try:
                worker.read_request(path, hashlib.sha256(bad).hexdigest(), stage=str(folder))
            except ValueError as e:
                assert str(e) == "frozen measurement scope"
            else:
                raise ValueError(f"invalid {key} accepted")
    return dict(status="CPU_REQUEST_AND_SCHEDULE_PASS", wrong_fold_and_readiness_rejected=True, model_calls=0)


if __name__ == "__main__":
    request = compile_request()
    evidence = dict(cpu=check_cpu(request), remote=check_remote_dependencies(request))
    proof = HERE / "PV_MQ_MT_C_resource_request_contract_v1.json"
    write(proof, encode(evidence))
    request["request_contract_sha256"] = record(proof)["sha256"]
    path = HERE / REQUEST
    write(path, encode(request))
    pin = record(path)
    write(path.with_suffix(".json.sha256"),f"{pin['sha256']}  {path.name}\n".encode())
    print(json.dumps(dict(request=pin, **evidence)))

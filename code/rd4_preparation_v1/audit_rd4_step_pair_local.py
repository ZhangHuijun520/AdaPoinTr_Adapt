"""Audit archived RD-4 Step3 checkpoints and gradients without model execution."""

import hashlib
import json
import math
import runpy
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import torch


HERE = Path(__file__).resolve().parent
ARCHIVE = Path("E:/ResearchBackups/AdaPoinTr/OASG_PV_SSM_A3_RD4/step_pair_v1")


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(4 << 20), b""):
            h.update(b)
    return h.hexdigest()


def dump(path, value):
    with path.open("x", encoding="utf-8") as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write("\n")


def load_tensor(name):
    return torch.load(ARCHIVE/name, map_location="cpu", weights_only=True, mmap=True)


def compare_gradients(a, b):
    assert a.keys() == b.keys()
    rows = {}
    for name in a:
        assert a[name].shape == b[name].shape and a[name].dtype == b[name].dtype
        x, y = a[name].double(), b[name].double()
        assert torch.isfinite(x).all() and torch.isfinite(y).all()
        changed = int((x != y).sum())
        diff = y-x
        norm, delta = float(x.norm()), float(diff.norm())
        rows[name] = dict(changed=changed, elements=x.numel(), max_abs=float(diff.abs().max()) if diff.numel() else 0.,
                          relative_l2=delta/max(norm,1e-8), reference_l2=norm, difference_l2=delta)
    return rows


def grad_summary(rows):
    return dict(tensors=len(rows), changed_tensors=sum(v["changed"]>0 for v in rows.values()),
                changed_elements=sum(v["changed"] for v in rows.values()),
                max_abs=max(v["max_abs"] for v in rows.values()),
                global_relative_l2=math.sqrt(sum(v["difference_l2"]**2 for v in rows.values()))/
                max(math.sqrt(sum(v["reference_l2"]**2 for v in rows.values())),1e-8))


def main():
    torch.set_num_threads(2)
    assert torch.version.cuda is None and not torch.cuda.is_initialized()
    inventory_path = HERE/"RD4_step_pair_remote_inventory_v1.json"
    inventory = read(inventory_path)
    paths = {p.relative_to(ARCHIVE).as_posix() for p in ARCHIVE.rglob("*") if p.is_file()}
    assert paths == set(inventory)
    for key, v in inventory.items():
        p = ARCHIVE/key
        assert p.stat().st_size == v["bytes"] and sha(p) == v["sha256"],key
    qpath = HERE/"RD4_step_pair_request_v1.json"
    q = read(qpath)
    request = sha(qpath)
    prior = read(HERE/"RD4_P0B_audit_resume_and_step2_local_preparation_v1.json")["single_step"]
    step2 = Path(prior["local_path"])
    assert step2.stat().st_size == q["step2"]["bytes"] and sha(step2) == q["step2"]["sha256"]
    launch_path = HERE/"RD4_step_pair_launch_receipt_v1.json"
    terminal_path = HERE/"RD4_step_pair_terminal_readback_v1.json"
    launch, terminal = read(launch_path), read(terminal_path)
    assert launch["request_sha256"] == terminal["request_sha256"] == request and launch["returncode"] == 1
    audit = HERE/"step_pair_transport_vpnyvv_v1/RD4_step_pair_formal_readonly_post_install_audit_v1.json"
    assert launch["install_audit_sha256"] == sha(audit)
    c, gate = [read(ARCHIVE/n) for n in ("completion.json","original_gate.json")]
    for n, d in (("completion.json",c),("original_gate.json",gate)):
        assert inventory[n]["sha256"] == terminal["records"][n]["sha256"]
        assert terminal["records"][n]["content"] == d
    assert c["status"] == "STOPPED" and c["request_sha256"] == request and c["scope"] == q["scope"]
    assert gate["status"] == "FAIL" and c["submitted"] == dict(forward=2,backward=2,updates=2)
    calls = dict(chamfer_forward=2,chamfer_backward=2,mst_forward=2,mst_backward=2)
    pair_rows = []
    for lane in "AB":
        p = ARCHIVE/lane
        assert read(p/"before.json") == q["expected_step3_prestate"]
        attempt = read(p/"attempt.json")
        assert all(attempt[k] == v for k,v in q["step3_identity"].items())
        assert read(p/"forward.json") == read(p/"backward.json") == {"attempted":1}
        assert read(p/"submitted.json") == dict(identity=q["step3_identity"],updates_submitted=1)
        row = read(p/"done.json")
        assert all(row[k] == 1 for k in ("forward","backward","updates")) and row["calls"] == calls
        guard,clip,cp = (read(p/n) for n in ("gradient_guard.json","clipped.json","checkpoint.json"))
        assert guard["calls"] == calls
        for name, rec in (("raw_gradients.pt",guard["raw"]),("clipped_parameter_gradients.pt",clip),("step3.pt",cp)):
            info = inventory[lane+"/"+name]
            assert rec["bytes"] == info["bytes"] and rec["sha256"] == info["sha256"]
            if "missing" in rec:
                assert not rec["missing"] and not rec["nonfinite"]
        rt = read(p/"runtime_libraries.json")
        assert rt["request_sha256"] == request and not rt["violations"]
        objective=read(p/"objective.json")
        assert objective["finite"] and len(objective["totals"]) == 5
        pair_rows.append(dict(done=row,objective=objective["totals"],clip=clip["clip_norm"],after=read(p/"after.json"),
                              checkpoint=cp,module_origins=read(p/"module_origins.json")))
    assert [p["done"] for p in pair_rows] == c["rows"] and c["rows"][0]["pid"] != c["rows"][1]["pid"]
    construct=read(HERE/"RD4_P0B_request_v1.json")
    for row in pair_rows:
        assert row["module_origins"] == {k:v["path"] for k,v in construct["modules"].items()}

    hist=HERE.parents[1]/"oasg_pv_ssm_a3_20261213_v2/p0c_preparation_v1/c_step3_replay_preparation_v1/run_p0c_c_step3_replay_once.py"
    assert sha(hist) == "546e9e50025bd9b8fcfe97c52c2c6f16d5d27e70e094e62b9f8f127790aaa407"
    comp=runpy.run_path(str(hist))["compare_replay"]
    a,b=[load_tensor(l+"/step3.pt") for l in "AB"]
    assert a["identity"] == b["identity"] == q["step3_identity"]
    assert [a["loss"],b["loss"]] == [p["objective"][0] for p in pair_rows]
    linked={}
    for ids,names in zip(a["optimizer"]["param_groups"],q["parameter_groups"],strict=True):
        linked.update(zip(ids["params"],names,strict=True))
    assert set(linked) == a["optimizer"]["state"].keys() == b["optimizer"]["state"].keys()
    assert all(float(s["step"]) == 3 for cp in (a,b) for s in cp["optimizer"]["state"].values())
    states = comp(b,a,torch)
    first = gate["first_gate_error"].removesuffix(" recovery tolerance")
    assert not states["passed"] and first in states["failed_keys"]
    failed=Counter()
    for key in states["failed_keys"]:
        parts=key.split(".")
        category=parts[-1] if key.startswith("optimizer.state.") else parts[0]
        failed[category]+=1
        if category in ("exp_avg","exp_avg_sq"):
            states["per_key"][key]["parameter"]=linked[int(parts[2])]
    del a,b
    grads={}
    for label,name in (("raw","raw_gradients.pt"),("clipped","clipped_parameter_gradients.pt")):
        a,b=[load_tensor(l+"/"+name) for l in "AB"]
        grads[label]=compare_gradients(a,b)
        del a,b
    raw_coords={k:v for k,v in grads["raw"].items() if k.startswith("@")}
    raw_parameters={k:v for k,v in grads["raw"].items() if not k.startswith("@")}
    assert set(raw_coords)=={"@Q128","@P16"} and set(raw_parameters)==set(grads["clipped"])
    summary=dict(raw_coordinate_gradients=grad_summary(raw_coords),raw_parameter_gradients=grad_summary(raw_parameters),
                 clipped_parameter_gradients=grad_summary(grads["clipped"]))
    loss_names=("total","cdz_q128","cdz_p16","mst_q128","mst_p16")
    objective_diffs={k:dict(A=x,B=y,abs=abs(x-y)) for k,x,y in
                     zip(loss_names,pair_rows[0]["objective"],pair_rows[1]["objective"],strict=True)}
    affected = {v["parameter"] for k,v in states["per_key"].items() if not v["passed"] and "parameter" in v}
    affected_gradients={name:{key:values[name] for key,values in grads.items()} for name in sorted(affected)}
    stage=("forward_objective" if any(v["abs"]>0 for v in objective_diffs.values()) else
           "pre_clip_coordinate_gradient" if summary["raw_coordinate_gradients"]["changed_tensors"] else
           "pre_clip_parameter_gradient" if summary["raw_parameter_gradients"]["changed_tensors"] else
           "clip" if summary["clipped_parameter_gradients"]["changed_tensors"] else "terminal_state")
    record=dict(status="AUDIT_PASS_ORIGINAL_GATE_FAILED",at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
                request_sha256=request,inventory_sha256=sha(inventory_path),archive=ARCHIVE.as_posix(),
                files_verified=len(inventory),bytes_verified=sum(v["bytes"] for v in inventory.values()),
                verified_step2_sha256=q["step2"]["sha256"],
                counts=c["submitted"],native_calls={k:2*v for k,v in calls.items()},rows=pair_rows,
                original_first_failed_key=first,failed_keys=states["failed_keys"],failed_by_category=dict(failed),
                failed_key_metrics={k:states["per_key"][k] for k in states["failed_keys"]},
                loss_gate=states["per_key"]["loss"],objective_diffs=objective_diffs,
                gradient_summary=summary,coordinate_gradient_metrics=raw_coords,first_observable_difference=stage,
                failed_optimizer_parameter_gradients=affected_gradients,
                limitations="No per-run forward geometry or directed MST arrays saved. Scalar equality cannot prove forward tensors equal.",
                new_cuda_calls=0,new_updates=0)
    dump(HERE/"RD4_step_pair_independent_state_per_key_v1.json",states)
    dump(HERE/"RD4_step_pair_independent_gradients_per_key_v1.json",grads)
    final=HERE/"RD4_step_pair_formal_readonly_failure_audit_v1.json"
    dump(final,record)
    print(json.dumps({k:v for k,v in record.items() if k not in (
        "rows","failed_keys","failed_key_metrics","failed_optimizer_parameter_gradients")}))


if __name__ == "__main__":
    main()

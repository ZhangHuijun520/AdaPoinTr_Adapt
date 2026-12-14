"""Independent CPU reconstruction from archived RD-2 outputs."""
import hashlib
import json
import math
import runpy
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
ARCHIVE = Path("E:/ResearchBackups/AdaPoinTr/OASG_PV_SSM_A3_RD2/vpnyvv_C_pair_v1")
HIST = HERE.parents[1] / "oasg_pv_ssm_a3_20261213_v2/p0c_preparation_v1/c_step3_replay_preparation_v1"
PHASES = ("continuous1", "continuous2", "continuous3", "restore3")
U,R = "continuous3","restore3"
TARGET = ("base_model.grouper.layer4.1.bias","base_model.input_proj.0.bias")


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda:f.read(4<<20),b""):
            h.update(block)
    return h.hexdigest()


def dump(p,v):
    with p.open("x",encoding="utf-8") as f:
        json.dump(v,f,indent=2,allow_nan=False)
        f.write("\n")


def tensor(p):
    return torch.load(p, map_location="cpu", weights_only=True, mmap=True)


def metric(a,b):
    assert a.shape==b.shape and a.dtype==b.dtype
    if a.is_floating_point():
        assert bool(torch.isfinite(a).all() and torch.isfinite(b).all())
    x,y=a.flatten().double(),b.flatten().double()
    diff=y-x
    absolute,i=diff.abs().max(0)
    sq=float(diff.square().sum())
    ref=float(x.square().sum())
    return dict(elements=x.numel(),changed=int((x!=y).sum()),sign_flips=int(((x*y)<0).sum()),
                max_abs=float(absolute),diff_l2=math.sqrt(sq),ref_l2=math.sqrt(ref),
                rel_l2=math.sqrt(sq)/max(math.sqrt(ref),1e-8),max_index=int(i),
                continuous=float(x[i]),resumed=float(y[i]))


def summary(rows):
    assert rows
    return dict(tensors=len(rows), changed_tensors=sum(r["changed"]!=0 for r in rows.values()),
                elements=sum(r["elements"] for r in rows.values()),
                changed_elements=sum(r["changed"] for r in rows.values()),
                sign_flips=sum(r["sign_flips"] for r in rows.values()),
                max_abs=max(r["max_abs"] for r in rows.values()),
                global_rel_l2=math.sqrt(sum(r["diff_l2"]**2 for r in rows.values()))/
                    max(math.sqrt(sum(r["ref_l2"]**2 for r in rows.values())),1e-8))


def category(key):
    if key.startswith("model."):
        return "model"
    if key.startswith("optimizer.state."):
        return key.rsplit(".",1)[-1]
    return key.split(".")[0]


def compare_geometry(u,r):
    out={}
    assert u.keys()==r.keys()=={"chamfer","mst","coords"}
    for i,branch in enumerate(("Q128","P16")):
        assert len(u["chamfer"][i])==4 and len(u["mst"][i])==3
        for k,label in enumerate(("prediction_to_gt_squared","gt_to_prediction_squared",
                                  "prediction_to_gt_nn","gt_to_prediction_nn")):
            out[f"{branch}.{label}"]=metric(u["chamfer"][i][k],r["chamfer"][i][k])
        for k,label in enumerate(("mst_assignment","mst_dist","mst_group_accumulator")):
            out[f"{branch}.{label}"]=metric(u["mst"][i][k],r["mst"][i][k])
        out[branch+".coords"]=metric(u["coords"]["@"+branch],r["coords"]["@"+branch])
    return out


def adamw_targets(q,s2,a,b,ga,gb):
    ids={n:i for names,group in zip(q["parameter_groups"],s2["optimizer"]["param_groups"],strict=True)
         for n,i in zip(names,group["params"],strict=True)}
    grouped={i:g for g in s2["optimizer"]["param_groups"] for i in g["params"]}
    out={}
    for name in TARGET:
        oid=ids[name]; group=grouped[oid]
        b1,b2=group["betas"]; lr=group["lr"]; eps=group["eps"]; wd=group["weight_decay"]
        prior=s2["optimizer"]["state"][oid]
        assert float(prior["step"])==2
        state0=s2["model"][name].double()
        row=dict(optimizer_id=oid,betas=[b1,b2],step=3,lr=lr,eps=eps,wd=wd,
                 target_clipped_gradient=metric(ga[name],gb[name]),
                 target_model=metric(a["model"][name],b["model"][name]))
        for tag,after,grad in (("continuous",a,ga),("resumed",b,gb)):
            actual=after["optimizer"]["state"][oid]
            assert float(actual["step"])==3
            g=grad[name].double()
            m0=prior["exp_avg"].double(); v0=prior["exp_avg_sq"].double()
            m_actual=actual["exp_avg"].double(); v_actual=actual["exp_avg_sq"].double()
            m=m0*b1 + g*(1-b1)
            v=v0*b2 + g.square()*(1-b2)
            den=(v_actual/(1-b2**3)).sqrt()+eps
            expected_theta=state0*(1-lr*wd)-lr*(m_actual/(1-b1**3))/den
            i=row["target_model"]["max_index"]
            row[tag]=dict(m_recalc_abs=float((m-m_actual).abs().max()),
                          v_recalc_abs=float((v-v_actual).abs().max()),
                          theta_recalc_abs=float((expected_theta-after["model"][name].double()).abs().max()),
                          clipped_gradient_at_largest_parameter_difference=float(g.flatten()[i]),
                          denom_at_largest_parameter_difference=float(den.flatten()[i]))
        out[name]=row
    return out


def main():
    assert torch.version.cuda is None and not torch.cuda.is_initialized()
    torch.set_num_threads(2)
    manifest=read(ARCHIVE/"remote_evidence_manifest_v1.json")
    checked=read(ARCHIVE/"local_archive_verification_v1.json")
    assert checked["status"]=="PASS" and sha(ARCHIVE/"remote_evidence_manifest_v1.json")==checked["manifest_sha256"]
    for key,row in manifest["files"].items():
        p=ARCHIVE/key
        assert p.stat().st_size==row["bytes"] and sha(p)==row["sha256"],key
    q=read(ARCHIVE/"control/installed_request.json")
    assert sha(ARCHIVE/"control/installed_request.json")==manifest["request_sha256"]
    assert sha(ARCHIVE/"control/installed_entry.py")==q["entry"]["sha256"]
    assert (ARCHIVE/"control/launch.exit").read_text().strip()=="1"
    assert read(ARCHIVE/"control/completion.json")["status"]=="FAIL"
    runtime_gate=read(ARCHIVE/"results/original_gate.json"); assert runtime_gate["status"]=="FAIL"
    s=ARCHIVE/"results"
    flags={}
    for phase in PHASES:
        p=s/phase
        attempt=read(p/"attempt.json")
        step=q["steps"][int(phase[-1])-1]
        assert {k:attempt[k] for k in step}==step
        assert read(p/"submitted.json")==dict(identity=step,updates_submitted=1)
        assert read(p/"done.json")==dict(forward=1,backward=1,updates=1)
        assert read(p/"forward.json")==read(p/"backward.json")=={"attempted":1}
        guard=read(p/"gradient_guard.json")
        assert guard["calls"]==dict(chamfer_forward=2,chamfer_backward=2,mst_forward=2,mst_backward=2)
        assert not guard["raw"]["nonfinite"] and not guard["raw"]["missing"]
        if phase in (U,R):
            clip=read(p/"clipped.json")
            assert not clip["nonfinite"] and not clip["missing"]
            assert sha(p/"clipped_parameter_gradients.pt")==clip["sha256"]
            assert sha(p/"raw_gradients.pt")==guard["raw"]["sha256"]
        flags[phase]=dict(attempt_ns=attempt["started_monotonic_ns"],loss=read(p/"objective.json"),
                          before=read(p/"before.json"),after=read(p/"after.json"),call_counts=guard["calls"])
    assert list(sorted(PHASES,key=lambda k:flags[k]["attempt_ns"]))==list(PHASES)
    assert flags[U]["before"]==flags[R]["before"]==flags["continuous2"]["after"]["digests"]
    assert all(read(s/(n+"_initial.json"))==q["expected_init"] for n in ("continuous","restore"))
    cps=[]
    for phase,name in (("continuous2","step2.pt"),(U,"step3.pt"),(R,"step3.pt")):
        p=s/phase/name
        meta=read(p.parent/"checkpoint.json")
        assert meta==dict(bytes=p.stat().st_size,sha256=sha(p))
        cps.append(tensor(p))
    cp2,u,r=cps
    assert cp2["identity"]==q["steps"][1] and u["identity"]==r["identity"]==q["steps"][2]
    original=HIST/"run_p0c_c_step3_replay_once.py"
    assert sha(original)=="546e9e50025bd9b8fcfe97c52c2c6f16d5d27e70e094e62b9f8f127790aaa407"
    comparator=runpy.run_path(str(original))["compare_replay"]
    states=comparator(r,u,torch)
    assert not states["passed"]
    first=runtime_gate["first_gate_error"].removesuffix(" recovery tolerance")
    assert first in states["failed_keys"]
    bound_history=read(HIST/"c_step3_readonly_audit_v1/replay_comparison.json")
    old=set(bound_history["failed_keys"]); new=set(states["failed_keys"])
    raw={}
    for label,n in (("raw","raw_gradients.pt"),("clipped","clipped_parameter_gradients.pt")):
        x,y=[tensor(s/phase/n) for phase in (U,R)]
        assert x.keys()==y.keys()
        raw[label]={k:metric(x[k],y[k]) for k in x}
    geometry=compare_geometry(*[tensor(s/phase/"geometry.pt") for phase in (U,R)])
    maths=adamw_targets(q,cp2,u,r,*[tensor(s/phase/"clipped_parameter_gradients.pt") for phase in (U,R)])
    audit=dict(
        status="PASS_AUDIT_NEW_GPU_ORIGINAL_GATE_FAIL",at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        request_sha256=manifest["request_sha256"],archive_manifest_sha256=checked["manifest_sha256"],
        audited_files=len(manifest["files"]),bytes=checked["bytes"],cuda_context_created=False,
        counts=dict(forward=4,backward=4,updates=4),
        phases=flags,runtime_first_failed_key=first,original_gate_pass=states["passed"],original_loss=states["per_key"]["loss"],
        state_key_count=len(states["per_key"]),state_failed=len(new),state_failed_by_kind=dict(Counter(category(k) for k in new)),
        fail_relative_only=sum(x.get("abs_pass") is True and x.get("rel_pass") is False
                               for k,x in states["per_key"].items() if k in new),
        old_failed=len(old),shared_failed=len(old&new),only_new=sorted(new-old),only_old=sorted(old-new),
        model_key_failures={k:states["per_key"][k] for k in new if k.startswith("model.")},
        raw_summary=summary(raw["raw"]),clipped_summary=summary(raw["clipped"]),geometry=geometry,adamw=maths)
    assert not torch.cuda.is_initialized()
    dump(HERE/"RD2_independent_state_per_key_v1.json",states)
    dump(HERE/"RD2_independent_gradient_per_key_v1.json",raw)
    dump(HERE/"RD2_formal_readonly_failure_audit_v1.json",audit)
    print("AUDIT PASS; original FAIL",len(new),audit["state_failed_by_kind"],"shared",len(old&new),flush=True)


if __name__=="__main__":
    main()

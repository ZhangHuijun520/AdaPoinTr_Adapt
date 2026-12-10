"""Derive a new single-attempt P0 request without altering the frozen model."""
import ast
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys

from gradient_guard import ADA_UNUSED_ENCODER_NORM

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"p0_cuda_preparation_v1"
OLD_NAME="PV1_CB_P0_CUDA_mrb8dn_request_v1.json"
OLD_SHA="3b3f6d90a053be90cf703910831873469e8a907063a1ee4bea9a077bd2d5df46"
NEW_NAME="PV1_CB_P0_CUDA_mrb8dn_request_v2.json"
ROOT=PurePosixPath("/home/jovyan/pv1_cb_p0_mrb8dn_v2")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pin(path):
    b=path.read_bytes()
    return dict(path=str(path),bytes=len(b),sha256=sha(b))


def write(path,data):
    with path.open("x",encoding="utf8",newline="\n") as f:
        f.write(json.dumps(data,indent=2,ensure_ascii=False)+"\n")


def derive(source, old_root):
    def change(old,new):
        nonlocal source
        assert source.count(old)==1,old
        source=source.replace(old,new,1)
    change("ROOT = Path(__file__).resolve().parent",
           f"HERE = Path(__file__).resolve().parent\nROOT = Path({old_root!r})")
    change("    import cb_adapter as cb","    import cb_adapter as cb\n    from gradient_guard import gradient_parameters")
    begin=source.index('        rank={id(p) for p in model.base_model.query_ranking.parameters()}')
    stop=source.index('        norm=torch.nn.utils.clip_grad_norm_(',begin)
    source=source[:begin]+"        params=gradient_parameters(arm,model,torch)\n"+source[stop:]
    change(f'f=ROOT/"{OLD_NAME}"',f'f=HERE/"{NEW_NAME}"')
    change('q["schema"]=="PV1_CB_P0_CUDA_ONCE_V1"','q["schema"]=="PV1_CB_P0_CUDA_ONCE_V2"')
    change('check(ROOT==Path(q["install_root"])','check(HERE==Path(q["install_root"])')
    change('shutil.disk_usage(ROOT).free','shutil.disk_usage(HERE).free')
    change('*q["payload"]]:','*q["reused_assets"],*q["payload"]]:')
    change('sys.path[:0]=[str(ROOT),q["provider_root"]]','sys.path[:0]=[str(HERE),str(ROOT),q["provider_root"]]')
    ast.parse(source)
    return source.encode()


def main():
    old_path=OLD/OLD_NAME
    old=old_path.read_bytes()
    assert sha(old)==OLD_SHA
    q=json.loads(old)
    audit_path=HERE.parent/"p0_ada_c_grad_preparation_v1/post_diagnostic_readonly_freeze_v1/ADA_C_GRAD_formal_readonly_diagnostic_audit_v1.json"
    audit=json.loads(audit_path.read_bytes())
    assert audit["status"]=="FORMAL_READONLY_DIAGNOSTIC_AUDIT_PASS"
    findings=audit["parameters"]
    assert tuple(findings["unexpected_missing"])==ADA_UNUSED_ENCODER_NORM and findings["nonfinite_parameters"]==0
    fail_path=OLD/"post_failure_readonly_freeze_v1/PV1_CB_P0_CUDA_mrb8dn_failure_audit_v1.json"
    failure=json.loads(fail_path.read_bytes())
    assert failure["request_sha256"]==OLD_SHA and failure["status"]=="FORMAL_READONLY_FAILURE_AUDIT_PASS_P0_FAILED"
    old_root=PurePosixPath(q["install_root"])
    frozen_worker=next(x for x in q["payload"] if x["path"]==str(old_root/"run_p0_cuda.py"))
    worker=(OLD/"run_p0_cuda.py").read_bytes()
    assert (len(worker),sha(worker))==(frozen_worker["bytes"],frozen_worker["sha256"])
    entry=HERE/"run_p0_cuda_v2.py"
    content=derive(worker.decode(),str(old_root))
    if entry.exists():
        assert entry.read_bytes()==content
    else:
        with entry.open("xb") as f:
            f.write(content)
    r=subprocess.check_output([sys.executable,"-B",str(HERE/"verify_cpu_guard.py")],timeout=150)
    cpu=json.loads(r.splitlines()[-1])
    assert cpu["status"]=="CPU_GUARD_REGRESSION_PASS"
    cpu_path=HERE/"P0_v2_gradient_guard_cpu_contract.json"
    cpu["bindings"]={f:pin(HERE/f)["sha256"] for f in
                     ("run_p0_cuda_v2.py","gradient_guard.py","verify_cpu_guard.py","freeze_request.py")}
    write(cpu_path,cpu)
    rows=failure["remote_inventory"]["files"]
    reused=[dict(path=str(old_root/n),bytes=length,sha256=h) for n,(length,h) in sorted(rows.items())]
    assert len(reused)==19
    new_files=[entry,HERE/"gradient_guard.py"]
    local=[dict(local=pin(f),remote=str(ROOT/f.name)) for f in new_files]
    payload=[x["local"]|{"path":x["remote"]} for x in local]
    revised=q|dict(schema="PV1_CB_P0_CUDA_ONCE_V2",install_root=str(ROOT),output=str(ROOT/"run"),
                   payload=payload,reused_assets=reused,previous_request_sha256=OLD_SHA,
                   previous_failure=pin(fail_path),isolated_diagnostic_audit=pin(audit_path),
                   revised_cpu_contract=pin(cpu_path),
                   allowed_additional_missing=list(ADA_UNUSED_ENCODER_NORM))
    assert all(revised[k]==q[k] for k in ("readiness","limits","counts","seed","provider_root","automatic_retry","scope"))
    f=HERE/NEW_NAME
    write(f,revised)
    local.append(dict(local=pin(f),remote=str(ROOT/f.name)))
    write(HERE/"PV1_CB_P0_CUDA_mrb8dn_install_scope_v2.json",dict(status="PENDING_SEPARATE_INSTALL_AND_EXECUTION",
          request=pin(f),files=local,directories=[str(ROOT)]))
    print(json.dumps(dict(request_sha256=pin(f)["sha256"],reused_files=len(reused),
                          new_files=len(local),counts=revised["counts"])))


if __name__=="__main__":
    main()

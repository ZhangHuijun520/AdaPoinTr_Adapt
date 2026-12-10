"""Bind the successful CPU contract and the original failed C-fold request."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys

from derive_diagnostic import derive

HERE=Path(__file__).resolve().parent
ORIGINAL=HERE.parent/"p0_cuda_preparation_v1"
OLD_REQ="PV1_CB_P0_CUDA_mrb8dn_request_v1.json"
OLD_SHA="3b3f6d90a053be90cf703910831873469e8a907063a1ee4bea9a077bd2d5df46"
FAIL_SHA="a57ca24064b9bb9116941ea0ef6aba91b3a1cbc893f95b1f8817a3e450c30a45"
ROOT=PurePosixPath("/home/jovyan/pv1_cb_p0_ada_c_grad_mrb8dn_v1")
NAME="PV1_CB_P0_ADA_C_GRAD_request_v1.json"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pin(path):
    b=path.read_bytes()
    return dict(path=str(path),bytes=len(b),sha256=sha(b))


def write(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(data,indent=2,ensure_ascii=False)+"\n")


def main():
    old=(ORIGINAL/OLD_REQ).read_bytes()
    assert sha(old)==OLD_SHA
    q=json.loads(old)
    previous=PurePosixPath(q["install_root"])
    failure=ORIGINAL/"post_failure_readonly_freeze_v1/PV1_CB_P0_CUDA_mrb8dn_failure_audit_v1.json"
    audit=json.loads(failure.read_bytes())
    assert audit["status"]=="FORMAL_READONLY_FAILURE_AUDIT_PASS_P0_FAILED"
    assert audit["request_sha256"]==OLD_SHA and audit["observed_sha256"]==FAIL_SHA
    audit_files=audit["remote_inventory"]["files"]
    source_pin=next(x for x in q["payload"] if x["path"]==str(previous/"run_p0_cuda.py"))
    base=(ORIGINAL/"run_p0_cuda.py").read_bytes()
    assert (len(base),sha(base))==(source_pin["bytes"],source_pin["sha256"])
    program=derive(base.decode(),str(previous)).encode()
    launcher=HERE/"run_ada_c_grad_once.py"
    if launcher.exists():
        assert launcher.read_bytes()==program
    else:
        with launcher.open("xb") as f:
            f.write(program)
    output=subprocess.check_output([sys.executable,"-B",str(HERE/"verify_cpu_evidence.py")],timeout=100)
    tests=json.loads(output.splitlines()[-1])
    assert tests["status"]=="ARTIFICIAL_CPU_EVIDENCE_PASS"
    cpu=HERE/"ADA_C_GRAD_artificial_cpu_evidence_v1.json"
    write(cpu,tests)
    assets=[]
    for name,(length,digest) in sorted(audit_files.items()):
        assets.append(dict(path=str(previous/name),bytes=length,sha256=digest))
    assert len(assets)==19 and len(q["readiness"]["batches"]["C"]["rows"])==8
    payload_files=[launcher,HERE/"gradient_evidence.py"]
    installs=[dict(local=pin(f),remote=str(ROOT/f.name)) for f in payload_files]
    request=dict(schema="PV1_CB_P0_ADA_C_GRAD_ONCE_V1",seed=q["seed"],provider_root=q["provider_root"],
                 readiness=dict(environment=q["readiness"]["environment"]),
                 batch=q["readiness"]["batches"]["C"],install_root=str(ROOT),output=str(ROOT/"run"),
                 counts=dict(forward_train=1,forward_eval=0,backward=1,step=0),
                 limits=dict(worker_wall_s=360,hard_wall_s=420,disk_min_bytes=5*(1<<30)),
                 automatic_retry=False,original_request_sha256=OLD_SHA,failed_completion_sha256=FAIL_SHA,
                 failure_audit=pin(failure),cpu_contract=pin(cpu),assets=assets,
                 payload=[x["local"] | {"path":x["remote"]} for x in installs])
    f=HERE/NAME
    write(f,request)
    installs.append(dict(local=pin(f),remote=str(ROOT/NAME)))
    write(HERE/"ADA_C_GRAD_pending_install_scope_v1.json",dict(request=pin(f),files=installs,
                                                              directories=[str(ROOT)],status="PENDING_AUTHORIZATION"))
    print(pin(f)["sha256"],len(assets),len(installs))


if __name__=="__main__":
    main()

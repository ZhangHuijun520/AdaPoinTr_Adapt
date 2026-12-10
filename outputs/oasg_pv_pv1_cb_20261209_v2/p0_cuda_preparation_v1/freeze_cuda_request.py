"""Freeze the pending CUDA request after local contract and live readiness."""
import hashlib
import json
from pathlib import Path, PurePosixPath

from readonly_probe import HOST, PROVIDER_ROOT, TARGET

HERE = Path(__file__).resolve().parent
CPU = HERE.parent/"p0_cpu_v1"


def read(f):
    return json.loads(f.read_bytes())


def frozen(path):
    b=path.read_bytes()
    return dict(path=str(path),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def write(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(data,indent=2,ensure_ascii=False)+"\n")


def main():
    ready=HERE/"PV1_CB_P0_remote_readonly_mrb8dn_v2.json"
    rr=read(ready)
    assert rr["status"]=="REMOTE_READONLY_PASS" and rr["environment"]["host"]==HOST
    assert rr["environment"]["target_absent"]==[TARGET,TARGET+"/run"]
    assert rr["environment"]["disk_free"]["/home/jovyan"]>=5*(1<<30)
    for fold,index in (("C",0),("D",2)):
        v=rr["batches"][fold]
        assert v["epoch"]==0 and v["batch"]==index and len(v["rows"])==8
    check=CPU/"P0_artificial_cpu_contract_v1.json"
    tests=read(check)
    assert tests["status"]=="CPU_CONTRACTS_VERIFIED"
    for f,dig in tests["bindings"].items():
        assert frozen(CPU/f)["sha256"]==dig
    j0=HERE.parent/"j0_readonly_freeze_v1/PV1_CB_J0_local_freeze_receipt_v1.json"
    wrapper=read(j0)["chamfer"]["archived_wrapper"]
    assert frozen(Path(wrapper["path"]))["sha256"]==wrapper["sha256"]
    sources=read(CPU/"P0_frozen_sources_v1.json")
    root=PurePosixPath(TARGET)
    entries={f:CPU/f for f in ("pcn_port.py","cb_adapter.py")}
    entries["run_p0_cuda.py"]=HERE/"run_p0_cuda.py"
    entries["extensions/chamfer_dist/__init__.py"]=Path(wrapper["path"])
    for r in sources["ada"]:
        path=CPU/r["path"]
        assert frozen(path)["sha256"]==r["sha256"]
        entries[r["path"]]=path
    empty=HERE/"isolated_package_init.py"
    entries.update({f+"/__init__.py":empty for f in ("extensions","ada_source/models","ada_source/utils")})
    local=[dict(local_file=frozen(p),remote_file=str(root/target)) for target,p in sorted(entries.items())]
    payload=[dict(bytes=x["local_file"]["bytes"],sha256=x["local_file"]["sha256"],path=x["remote_file"]) for x in local]
    q=dict(schema="PV1_CB_P0_CUDA_ONCE_V1",readiness=rr,readonly_receipt=frozen(ready),
           cpu_contract=frozen(check),j0=frozen(j0),provider_root=PROVIDER_ROOT,
           install_root=TARGET,output=TARGET+"/run",payload=payload,seed=2026120801,
           limits=dict(worker_wall_s=1140,hard_wall_s=1200,disk_min_bytes=5*(1<<30),steps_per_arm_fold=5),
           counts=dict(forward_train=24,forward_eval=4,backward=24,step=20),automatic_retry=False,
           authority="Single CUDA technical admission only, no production training",
           scope=["C and D, PCN8 and Ada8-DN", "One zero-update backward and one eval per arm/fold",
                  "At most five complete AdamW steps per arm/fold on a fresh disposable instance"])
    name="PV1_CB_P0_CUDA_mrb8dn_request_v1.json"
    target=HERE/name
    write(target,q)
    fp=frozen(target)
    local.append(dict(local_file=fp,remote_file=str(root/name)))
    dirs={str(parent) for e in local for parent in PurePosixPath(e["remote_file"]).parents
          if parent==root or root in parent.parents}
    write(HERE/"PV1_CB_P0_CUDA_mrb8dn_install_scope_v1.json",
          dict(status="PENDING_SEPARATE_INSTALL_AND_EXECUTION",host=HOST,request=fp,files=local,create_directories=sorted(dirs)))
    print(fp["sha256"],len(local),len(dirs))


if __name__=="__main__":
    main()

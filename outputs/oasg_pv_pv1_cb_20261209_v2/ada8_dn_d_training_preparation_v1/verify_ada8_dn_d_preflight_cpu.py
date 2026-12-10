"""Exercise the Ada production parent/child entry against the real Fold D ledgers."""
import json
import runpy
import sys
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from unittest.mock import patch

p=Path(__file__).resolve().parent
b=p.parent
old=b/"pcn8_d_training_preparation_v2"
q=json.loads((old/"PV1_CB_PCN8_D_mrb8dn_request_v2.json").read_bytes())
scope=json.loads((b/"pcn8_d_training_preparation_v1/PV1_CB_PCN8_D_mrb8dn_pending_install_scope_v1.json").read_bytes())
files={a["remote"]:Path(a["local"]["path"]) for a in scope["files"]}
keys=("order","roster","exposure")
entry=p/"train_ada8_dn_d.py"
ns=runpy.run_path(str(entry))["main"].__globals__
pair=p/"PV1_CB_PCN8_D_pair_for_ADA8_DN_D_v1.json"
pair_data=json.loads(pair.read_bytes())
q.update(schema="PV1_CB_ADA8_DN_D_3900_ONCE_V1",arm="Ada8-DN",
         pair_status=pair_data["status"],pcn_audit_sha256=pair_data["pcn_audit_sha256"],
         provider_root="CPU fixture only")
reader=ns["exact"]
pin=lambda f:dict(path=str(f),bytes=len(f.read_bytes()),sha256=ns["sha"](f.read_bytes()))
rows=json.loads(files[q["roster"]["path"]].read_bytes())
row_pins={r["remote_path"]:[r["bytes"],r["sha256"]] for r in rows}
remote_checks=[]
workers=[]
def exact(a):
    path=a["path"]
    if path in row_pins:
        assert [a["bytes"],a["sha256"]]==row_pins[path]
        remote_checks.append(path)
        return b""
    if path in files:
        assert [a["bytes"],a["sha256"]]==[pin(files[path])[k] for k in ("bytes","sha256")]
        return reader(a|{"path":str(files[path])})
    return reader(a)
with TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    target=root/ns["REQUEST"]
    def write():
        target.write_text(json.dumps(q),encoding="utf-8")
        return pin(target)["sha256"]
    q.update(install_root=str(root),output=str(root/"run"),reused_assets=[],
             payload=[pin(entry),pin(pair),*(q[k] for k in keys)],pcn_pair_receipt=pin(pair))
    q["gpu_environment"]["python"]=pin(Path(sys.executable).resolve())
    q["limits"]["disk_min_bytes"]=0
    digest=write()
    def worker(request,order,roster,exposure):
        assert request["digest"]==digest and roster==rows
        assert len(ns["verify_order"](order,roster,exposure))==315
        assert exposure==json.loads(files[q["exposure"]["path"]].read_bytes())["per_arm"]
        workers.append(request["digest"])
    def gpu(args,**kwargs):
        if "--query-gpu=uuid,driver_version" in args:
            return ", ".join(q["gpu_environment"]["gpu"][i] for i in (0,2))
        assert "--query-compute-apps=pid" in args
        return ""
    def child(args,**kwargs):
        assert args[-2:]==[digest,"--child"] and kwargs["check"]
        with patch.object(sys,"argv",[str(entry),digest,"--child"]),patch.object(sys,"path",sys.path[:]):
            ns["main"]()
    with patch.dict(ns,HERE=root,exact=exact,run=worker), \
         patch.object(ns["socket"],"gethostname",return_value=q["gpu_environment"]["host"]), \
         patch.object(ns["subprocess"],"check_output",side_effect=gpu), \
         patch.object(ns["subprocess"],"run",side_effect=child):
        with patch.object(sys,"argv",[str(entry),digest]):
            ns["main"]()
        assert remote_checks==list(row_pins) and workers==[digest]
        bad=root/"bad-pair.json"
        bad.write_text(json.dumps(pair_data|{"observed_exposures":31201}),encoding="utf-8")
        q["pcn_pair_receipt"]=pin(bad)
        with patch.object(sys,"argv",[str(entry),write()]):
            try:
                ns["main"]()
            except ValueError as e:
                assert str(e)=="PCN8_D pairing receipt"
            else:
                raise AssertionError("altered exposure accepted")
        assert remote_checks==list(row_pins) and workers==[digest] and not (root/"run").exists()
print(json.dumps(dict(status="ADA8_DN_D_PRODUCTION_ENTRY_CPU_PASS",entry_sha256=pin(entry)["sha256"],
                      real_frozen_ledgers=True,verified_batches=3900,mocked_remote_point_reads=315,
                      parent_preflight=True,child_preflight=True,altered_pair_rejected=True,cuda_calls=0)))

"""With the archived pairing receipts, prepare the Fold C dual-arm Native request."""

import json
from pathlib import Path, PurePosixPath
import sys

import pv_mq_foldc_native210_once as worker
from derive_foldc_native210_entry import ENTRY, LAUNCH, OUTPUT, REQUEST, SCOPE, STAGE

HERE = Path(__file__).resolve().parent
MQ = HERE.parent
PAIR = MQ / "foldc_pair_contract_v1"
T = MQ / "t8_c_training_preparation_v1"
M = MQ / "m8_c_training_preparation_v1"
D = MQ / "native_mt210_preparation_v1"
sys.path.insert(0, str(D))
from freeze_native210_request import frozen, record, remote

PAIR_SHA = "fa527d4a08fcac809eb7329fbafc0e274e70189081a4cab230382bd6a7c2ce28"
T_REQ = "5cee3584394f74a55c20bc3019ee84b5c5c019317a97e938061a46dad8aaae6e"
T_AUDIT = "12317eeddacc66b207437d461c1b9f7634310871ed382ba53f0c64debd59e08c"
M_AUDIT = "1f7e08df24e4966204c4e5bc87afa2878757707076ac8da849be132a6f9e358b"
D_REQ = "b81a40523b921e60f2680e6673c9afc32536c03643e4bab650089dd66a2b12f6"
CPU = "PV_MQ_MT_C_native210_CPU_contract_v1.json"
READY = "PV_MQ_MT_C_native210_readiness_v1.json"


def build():
    pair = frozen(PAIR / "PV_MQ_FOLDC_pair_contract_v1.json", PAIR_SHA)
    m = frozen(M / "post_training_freeze_audit_v1/PV_MQ_M8_C_formal_pair_freeze_audit_v1.json", M_AUDIT)
    t = frozen(T / "post_training_freeze_audit_v1/PV_MQ_T8_C_formal_freeze_audit_v1.json", T_AUDIT)
    tr = frozen(T / "PV_MQ_T8_C_request_v1.json", T_REQ)
    dr = frozen(D / "PV_MQ_MT_D_native210_request_v1.json", D_REQ)
    worker.need(m["status"] == "M8_C_FORMAL_READONLY_PAIR_FREEZE_AUDIT_PASS"
                and t["status"] == "T8_C_FORMAL_READONLY_FREEZE_AUDIT_PASS"
                and m["t8_audit_sha256"] == T_AUDIT and m["pair_contract_sha256"] == t["pair_contract_sha256"] == PAIR_SHA
                and t["request_sha256"] == T_REQ and m["full_batches_matched"] == t["full_batches_matched"] == 3900
                and m["same_rng"] == t["rng_start"] and m["mother"] == t["shared_m8_initial"]
                and tr["device"] == dr["device"], "full C training pair lineage")
    d = pair["rows"]["dev"]
    roster = frozen(PAIR / d["path"], d["sha256"])
    rows = [dict(case_id=r["case_id"], source_id=r["source_id"],
                 input=dict(path=r["remote_path"], bytes=r["bytes"], sha256=r["sha256"]),
                 partial_array_sha256=r["d8_row_bytes_sha256"], normalization=r["normalization"], n_input=8192)
            for r in roster["rows"]]
    root = PurePosixPath(pair["C_development_root"]) / "points"
    scope = dict(fold="C", cases=roster["case_ids"], inputs=rows, source_ids=roster["source_ids"],
                 diagnostics=roster["diagnostics"], case_count=105, source_count=21,
                 source_provenance=dict(C_pair_contract_sha256=PAIR_SHA, C_development_scope_sha256=d["sha256"]))
    worker.read_scope(scope, root)
    worker.need(set(scope["diagnostics"]) == worker.DIAGNOSTICS and len(scope["source_ids"]) == 21
                and set(scope["source_ids"]) == {r["source_id"] for r in rows}, "C diagnostic scope and sources")
    stage = PurePosixPath(STAGE)
    q = {k:dr[k] for k in ("arms","automatic_retry","batch_size","counts","device","hostname","label_access",
                            "limits","observer","parent_devices","p0_request","p0_worker","precision","python","seed","uid")}
    q.update(schema="PV_MQ_MT_C_NATIVE210_ONCE_V1", status="PENDING_EXPLICIT_AUTHORIZATION", fold="C",
             stage=STAGE, output=OUTPUT, input_root=str(root), construction=tr["initial_state"]["construction"],
             foldc_adapter=tr["payload"]["pv_mq_t8_c_train.py"], foldc_constructor=pair["C_entry"],
             historical_train_request=tr["historical_train_request"],
             checkpoints=dict(M8=m["final_checkpoint"], T8=t["t8_final"]),
             m8_audit_sha256=M_AUDIT, t8_audit_sha256=T_AUDIT,
             payload={name:record(HERE/name,stage/name) for name in (ENTRY,LAUNCH)})
    return q, scope


def server(q, scope):
    core = remote(f"""
import json,os,shutil,sys,socket,hashlib
from pathlib import Path
a={q['p0_worker']!r};p=Path(a['path'])
assert p.resolve(strict=True)==p and p.stat().st_size==a['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==a['sha256']
g={{'__name__':'pv_mq_c_readonly'}}
exec(compile(p.read_bytes(),str(p),'exec'),g)
e=g['exact'];old=json.loads(e({q['p0_request']!r}).read_bytes())
n,a=g['collect_native_assets']({{'historical_train_request':{q['historical_train_request']!r}}})
for r in a+[old['payload']['attention_8k.py'],{q['observer']!r},{q['foldc_adapter']!r}]:e(r)
assert e(old['python'])==Path(sys.executable).resolve()
targets={[STAGE,OUTPUT]!r}
assert not any(os.path.lexists(x) for x in targets)
parents={{x:[Path(x).stat().st_dev,shutil.disk_usage(x).free] for x in ('/tmp','/home/jovyan')}}
p=Path('/sys/fs/cgroup/memory')
mem=int((p/'memory.limit_in_bytes').read_text())-int((p/'memory.usage_in_bytes').read_text())
print(json.dumps(dict(host=socket.gethostname(),uid=os.getuid(),gpu=g['device'](old),parents=parents,
 host_available_bytes=mem,dependency_count=len(a),targets=targets)))
""")
    p = remote(f"""
import json,hashlib
from pathlib import Path
pins={q['checkpoints']!r}
rows={{}}
for arm,r in pins.items():
 p=Path(r['path'])
 assert p.resolve(strict=True)==p and p.is_file() and p.stat().st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256']
 rows[arm]=dict(bytes=p.stat().st_size,sha256=h.hexdigest())
print(json.dumps(rows))
""")
    limits = q["limits"]
    worker.need(core["host"] == q["hostname"] and core["uid"] == q["uid"]
                and all(core["gpu"][k] == v for k,v in q["device"].items()) and set(core["targets"]) == {STAGE,OUTPUT}
                and {key: v[0] for key,v in core["parents"].items()} == q["parent_devices"]
                and min(v[1] for v in core["parents"].values()) >= limits["min_disk_bytes"]
                and core["host_available_bytes"] >= limits["min_host_available_bytes"], "C readiness and mounts")
    verified = []
    for start in range(0,105,15):
        rows = scope["inputs"][start:start+15]
        names = [PurePosixPath(r["input"]["path"]).name for r in rows]
        result = remote(f"""
import hashlib,json,sys
from pathlib import Path
sys.path.append('/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages')
import numpy as np
root=Path({q['input_root']!r})
def sha(b):return hashlib.sha256(b).hexdigest()
rows=[]
for n in {names!r}:
 p=root/n
 assert p.resolve(strict=True)==p and p.is_file()
 b=p.read_bytes()
 with np.load(p,allow_pickle=False) as f:
  x=np.ascontiguousarray(f['partial'])
  assert x.shape==(8192,3) and x.dtype==np.float32 and np.isfinite(x).all()
  rows.append([n,len(b),sha(b),sha(x.tobytes())])
print(json.dumps(dict(count=len(rows),sha256=sha(json.dumps(rows,separators=(',',':')).encode()))))
""")
        expected = [[n,r["input"]["bytes"],r["input"]["sha256"],r["partial_array_sha256"]]
                    for n,r in zip(names,rows,strict=True)]
        worker.need(result == dict(count=len(rows),sha256=worker.digest(json.dumps(expected,separators=(",",":")).encode())),
                    f"D8 hash identity at {start}")
        verified.append(dict(offset=start,**result))
    return dict(stage="FOLDC_NATIVE210_SERVER_READY", core=core, checkpoints=p, inputs_verified=sum(x["count"] for x in verified),
                batches=verified, labels_opened=0, remote_writes=0)


def main():
    q, scope = build()
    cpu_path = HERE / CPU
    cpu = json.loads(cpu_path.read_bytes())
    worker.need(cpu["status"] == "FOLDC_NATIVE210_CPU_CONTRACT_PASS"
                and cpu["entry_sha256"] == worker.file_hash(HERE / ENTRY), "Fold C CPU admission")
    ready = server(q, scope)
    worker.need(ready["inputs_verified"] == 105, "C input completeness")
    worker.emit(HERE / SCOPE, scope)
    worker.emit(HERE / READY, ready)
    q["payload"][SCOPE] = record(HERE / SCOPE, PurePosixPath(STAGE) / SCOPE)
    q["cpu_contract_sha256"] = worker.file_hash(cpu_path)
    q["readiness_sha256"] = worker.file_hash(HERE / READY)
    worker.verify_contract(q, PurePosixPath(STAGE), PurePosixPath(OUTPUT))
    request = HERE / REQUEST
    worker.emit(request, q)
    digest = worker.file_hash(request)
    with (HERE / (REQUEST + ".sha256")).open("x", encoding="ascii", newline="\n") as f:
        f.write(f"{digest}  {REQUEST}\n")
    print(json.dumps(dict(request_sha256=digest, input_cases=105, checkpoints=ready["checkpoints"], gpu=ready["core"]["gpu"])))


if __name__ == "__main__":
    main()

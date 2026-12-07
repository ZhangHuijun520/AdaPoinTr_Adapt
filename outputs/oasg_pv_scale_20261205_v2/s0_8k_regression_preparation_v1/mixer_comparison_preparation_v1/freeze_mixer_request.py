"""Use the audited S0 constructor and preflight for the fixed 8K measurement."""
import hashlib
import io
import json
from pathlib import Path
import tarfile

p=Path(__file__).resolve().parent
v3=p.parent/"gradient_attribution_preparation_v1/transport_v8ot2r_v3"
worker="run_s0_mixer_8k_v1.py"
launch="launch_s0_mixer_8k_v1.sh"
request="s0_mixer_8k_request_v1.json"
out="/home/jovyan/pv_scale_s0_8k_mixer_v1"
schedule=[["MIX",3,20,30],["NET",3,20,30],["F_B",2,5,20]]
counts={"session_iterations":700,"topology_extra_forwards":2,"dispatch_extra_forwards":1,"optimizer_steps":0}
sha=lambda b:hashlib.sha256(b).hexdigest()
enc=lambda x:(json.dumps(x,indent=2,allow_nan=False)+"\n").encode()
old=json.loads((v3/"request_v3.json").read_bytes())
raw=(v3/"run_attribution_once_v3.py").read_bytes()
assert sha(raw)==old["payload"]["run_attribution_once_v3.py"]
before=raw.decode().split("def run(",1)[0]
before=before.replace('OUT = Path("/home/jovyan/pv_scale_s0_grad_attr_v2")',
                      f'OUT = Path("{out}")\nSCHEDULE = {schedule!r}')
start=before.index("COUNTS = ")
stop=before.index("\n\n\ndef exact_hash",start)
limits={"wall_s":900,"start_gpu_free_mib":20480,"reserved_mib":20000,"min_disk_bytes":8*2**30}
before=before[:start]+f"COUNTS = {counts!r}\nLIMITS = {limits!r}"+before[stop:]
before=before.replace("request_v3.json",request).replace("PV_SCALE_S0_GRAD_ATTR_ONCE_V2","PV_SCALE_S0_MIXER_8K_ONCE_V1")
before=before.replace('"attribution_math_v1.py", "launch_attribution_v3.sh"',f'"attention_8k.py", "{launch}"')
before=before.replace("    legacy.OUT = OUT","""    need(q["schedule"] == SCHEDULE and len(replay_rows(q)) == 3)
    for row in replay_rows(q):
        exact(row["path"], row["sha256"])
    legacy.OUT = OUT""")
before+="\n\ndef replay_rows(q):\n    return q['replay']\n\n\n"
end=raw.decode().split('if __name__ == "__main__":',1)[1].replace("S0_ATTRIBUTION_READONLY_PREFLIGHT_PASS","S0_MIXER_8K_PREFLIGHT_PASS")
full=(before+(p/"measurement_body.py").read_text(encoding="utf-8")+'\n\nif __name__ == "__main__":'+end).encode()
ns={"__file__":worker}
exec(compile(full,worker,"exec"),ns)
assert ns["COUNTS"]==counts and ns["SCHEDULE"]==schedule and ns["OUT"].as_posix()==out
launch_bytes=(v3/"launch_attribution_v3.sh").read_bytes().replace(
      b"run_attribution_once_v3.py",worker.encode()).replace(b"request_v3.json",request.encode())
files={worker:full,"attention_8k.py":(p/"attention_8k.py").read_bytes(),launch:launch_bytes}
scope=json.loads((p.parent.parent/"g0_s0_preparation_v1/PV_SCALE_S0_no_HO_batch_freeze_v1.json").read_bytes())
assets=json.loads((p.parent/"asset_receipt_v1.json").read_bytes())
replay=[]
root="/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/"
for row in scope["three_inference_cases"]:
    cid=row["case_id"]
    rec=row["frozen_8K"]
    local=Path(rec["path"])
    assert sha(local.read_bytes())==rec["sha256"]
    import numpy as np
    with np.load(local,allow_pickle=False) as f:
        array_sha=sha(f["partial"].tobytes())
    replay.append(dict(case=cid,path=root+cid+"_8192.npz",sha256=rec["sha256"],partial_sha256=array_sha))
assert [r["case"] for r in replay]==[f"train__00{i}__bilateral" for i in range(3)]
cpu=(p/"cpu_contract_receipt.json").read_bytes()
assert json.loads(cpu)["status"]=="PASS"
q={k:old[k] for k in ("status","hostname","gpu_uuid","stage","previous_request_sha256","previous_completion_sha256","automatic_retry")}
q.update(schema="PV_SCALE_S0_MIXER_8K_ONCE_V1",output=out,limits=limits,counts=counts,schedule=schedule,replay=replay,
         weights="D2 A shared tensors and Mamba; seed 2026120502 for T SDPA",loss="frozen original get_loss",
         scope="8K hot MIX/NET/F+B with dispatch probe; geometry accuracy is outside scope",
         cpu_contract_sha256=sha(cpu),payload={n:sha(b) for n,b in files.items()})
files[request]=enc(q)
dest=p/"transport_v1"
dest.mkdir()
for n,b in files.items():
    (dest/n).write_bytes(b)
archive=dest/"PV_SCALE_S0_MIXER_8K_transport_v1.tar.gz"
with tarfile.open(archive,"x:gz") as t:
    for n,b in files.items():
        i=tarfile.TarInfo(n)
        i.size,i.mode=len(b),0o600
        t.addfile(i,io.BytesIO(b))
with tarfile.open(archive) as t:
    assert t.getnames()==list(files)
    assert all(t.extractfile(n).read()==b for n,b in files.items())
mapping=dict(hostname=q["hostname"],create_directories=[],overwrite=False,request_sha256=sha(files[request]),
             archive_sha256=sha(archive.read_bytes()),upload_source="/home/jovyan/"+archive.name,
             members=[dict(member=n,destination=q["stage"]+"/"+n,bytes=len(b),sha256=sha(b)) for n,b in files.items()])
(dest/"transport_mapping.json").write_bytes(enc(mapping))
print(mapping["request_sha256"])

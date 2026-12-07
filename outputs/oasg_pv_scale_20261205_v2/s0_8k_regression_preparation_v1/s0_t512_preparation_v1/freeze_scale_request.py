"""Freeze T=256/512 inference, retaining only the real host and asset preflight."""
import hashlib
import io
import json
from pathlib import Path
import tarfile

p=Path(__file__).resolve().parent
old=p.parent/"mixer_comparison_preparation_v1/transport_v1"
req_old=old/"s0_mixer_8k_request_v1.json"
parent=json.loads(req_old.read_bytes())
worker="run_s0_t512_once.py"
launcher="launch_s0_t512_once.sh"
req="s0_t512_request.json"
out="/home/jovyan/pv_scale_s0_t512_inference_v1"
schedule=[["MIX",0,256],["MIX",0,512],["NET",8192,256],["NET",16384,256],["NET",16384,512]]
counts={"session_iterations":1500,"measured_iterations":900,"topology_forwards":18,
        "dispatch_probe_forwards":3,"loss_calls":0,"gradient_calls":0,"optimizer_steps":0}
sha=lambda b:hashlib.sha256(b).hexdigest()
encode=lambda o:(json.dumps(o,indent=2,allow_nan=False)+"\n").encode()
source=(old/"run_s0_mixer_8k_v1.py").read_bytes()
assert sha(source)==parent["payload"]["run_s0_mixer_8k_v1.py"]
text=source.decode()
header=text.split("def run(",1)[0].replace('OUT = Path("/home/jovyan/pv_scale_s0_8k_mixer_v1")',f'OUT = Path("{out}")')
header=header.replace(f"SCHEDULE = {parent['schedule']!r}",f"SCHEDULE = {schedule!r}")
header=header.replace(f"COUNTS = {parent['counts']!r}",f"COUNTS = {counts!r}")
header=header.replace("s0_mixer_8k_request_v1.json",req).replace("PV_SCALE_S0_MIXER_8K_ONCE_V1","PV_SCALE_S0_T512_INFERENCE_V1")
header=header.replace('"attention_8k.py", "launch_s0_mixer_8k_v1.sh"',f'"attention_scaled.py", "token_scale.py", "{launcher}"')
header=header.replace('len(replay_rows(q)) == 3','len(replay_rows(q)) == 6 and q["cases"] == ["train__000__bilateral", "train__001__bilateral", "train__002__bilateral"]')
tail=text[text.index('if __name__ == "__main__":'):].replace("S0_MIXER_8K_PREFLIGHT_PASS","S0_T512_PREFLIGHT_PASS")
blob=(header+(p/"scaled_measurement.py").read_text(encoding="utf-8")+"\n\n"+tail).encode()
ns={"__file__":worker}
exec(compile(blob,worker,"exec"),ns)
assert ns["SCHEDULE"]==schedule and ns["COUNTS"]==counts and ns["OUT"].as_posix()==out
launch=(old/"launch_s0_mixer_8k_v1.sh").read_bytes()
assert sha(launch)==parent["payload"]["launch_s0_mixer_8k_v1.sh"]
launch=launch.replace(b"run_s0_mixer_8k_v1.py",worker.encode()).replace(b"s0_mixer_8k_request_v1.json",req.encode())
files={worker:blob,launcher:launch,**{n:(p/n).read_bytes() for n in ("attention_scaled.py","token_scale.py")}}
for n,b in files.items():
    if n.endswith(".py"):
        compile(b,n,"exec")
cpu=(p/"cpu_length_contract_receipt.json").read_bytes()
assert json.loads(cpu)["status"]=="PASS_CPU_LENGTH_CONTRACT"
replay=[]
root="/home/jovyan/adapointr_work/PoinTr/data/"
for item in json.loads(cpu)["fixed_inputs"]:
    cid=item["case_id"]
    for key in ("frozen_8K","historical_input_only_16K"):
        identity=item[key]
        n=identity["rows"]
        replay.append(dict(case=cid,rows=n,path=root+f"bcsp_geov1_foldd_{n}_seed0_v1/points/{cid}_{n}.npz",
                           sha256=identity["file_sha256"],partial_sha256=identity["partial_sha256"]))
q={k:parent[k] for k in ("status","hostname","gpu_uuid","stage","previous_request_sha256","previous_completion_sha256","automatic_retry","limits")}
q.update(schema="PV_SCALE_S0_T512_INFERENCE_V1",output=out,counts=counts,schedule=schedule,replay=replay,
         cases=[r["case"] for r in replay[::2]],warmup_per_session=20,measurements_per_session=30,
         scope="fixed 8K/16K input identity, FP32 inference only; MIX uses synthetic tokens",
         weights=parent["weights"],cpu_receipt_sha256=sha(cpu),payload={n:sha(b) for n,b in files.items()})
files[req]=encode(q)
dest=p/"transport_v1"
dest.mkdir()
for n,b in files.items():
    (dest/n).write_bytes(b)
bundle=dest/"PV_SCALE_S0_T512_inference_transport_v1.tar.gz"
with tarfile.open(bundle,"x:gz") as arc:
    for n,b in files.items():
        i=tarfile.TarInfo(n)
        i.size,i.mode=len(b),0o600
        arc.addfile(i,io.BytesIO(b))
with tarfile.open(bundle) as arc:
    assert arc.getnames()==list(files)
    assert all(arc.extractfile(n).read()==b for n,b in files.items())
mapping=dict(hostname=q["hostname"],overwrite=False,create_directories=[],request_sha256=sha(files[req]),
             archive_sha256=sha(bundle.read_bytes()), upload_source="/home/jovyan/"+bundle.name,
             members=[dict(member=n,destination=q["stage"]+"/"+n,bytes=len(b),sha256=sha(b)) for n,b in files.items()])
(dest/"transport_mapping.json").write_bytes(encode(mapping))
print(mapping["request_sha256"])

"""Bind the audited local evidence and independently recheck the runtime assets."""

import base64
import json
from pathlib import Path, PurePosixPath
import subprocess
import zlib

import pv_mq_native210_once as worker

HERE = Path(__file__).resolve().parent
MQ = HERE.parent
OUTPUTS = MQ.parent
SCOPE = "PV_MQ_MT_D_native210_scope_v1.json"
READY = "PV_MQ_MT_D_native210_readiness_v1.json"
INPUT_ROOT = PurePosixPath("/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points")
PY = "/opt/conda/envs/adapointr-mamba/bin/python3.10"
P0 = MQ / "p0_cuda_preparation_v1"
INFER = MQ / "p0_inference_preparation_v1"
M8_HASH = "547f68f8e9070e62c4c68e0a496b868199d1047a02c9f240615e901696b0c944"
T8_HASH = "7701b613607baf22d526dfa8302264b711f5cbde4ea8a10ce50695c9129c47fb"


def record(path, target=None):
    return dict(path=target.as_posix() if target else str(path), bytes=path.stat().st_size, sha256=worker.file_hash(path))


def frozen(path, sha):
    worker.need(worker.file_hash(path) == sha, f"upstream evidence: {path.name}")
    return json.loads(path.read_bytes())


def scope():
    j0 = MQ / "j0_readonly_v1"
    binding = json.loads((j0 / "PV_MQ_J0_readonly_receipt_v1.json").read_bytes())
    j0_asset = frozen(j0 / "PV_MQ_J0_asset_manifest_v1.json", binding["outputs"]["PV_MQ_J0_asset_manifest_v1.json"])
    candidate_path = j0 / "PV_MQ_J0_candidate_contract_v1.json"
    candidate = frozen(candidate_path, binding["outputs"][candidate_path.name])
    old_path = OUTPUTS / "bcsp_ncp_p0_20261130_v2/training_preparation_v1/d_native525_preparation_v1/NCP_NRSKT_D_native525_scope_v1.json"
    historical = json.loads(old_path.read_bytes())
    d = candidate["folds"]["D"]
    ids = d["dev_cases"]
    train_sources = set(d["train_sources"])
    manifest_pin = j0_asset["D/point_manifest"]
    manifest_path = Path(manifest_pin["path"])
    raw = manifest_path.read_bytes()
    worker.need(worker.digest(raw) == manifest_pin["sha256"], "J0 D point manifest identity")
    manifest = {r["case_id"]: r for r in map(json.loads, raw.splitlines())}
    worker.need(ids == historical["case_ids"] and ids == [r["case_id"] for r in historical["inputs"]],
                "J0 and previously audited Fold D Native case order")
    for row in historical["inputs"]:
        old = manifest[row["case_id"]]
        worker.need(row["source_id"] == old["source_id"] and row["source_id"] not in train_sources
                    and row["input"]["sha256"] == old["sha256"] and row["normalization"] == old["normalization"]
                    and row["n_input"] == old["n_input"] == 8192
                    and old["normalization_source"] == "defective_bbox", f"D-only input {row['case_id']}")
    result = dict(fold="D", cases=ids, inputs=historical["inputs"],
                  diagnostics=sorted(worker.DIAGNOSTICS), case_count=105, source_count=21,
                  source_provenance=dict(j0=record(candidate_path), native=record(old_path),
                                         point_manifest=manifest_pin["sha256"]))
    worker.read_scope(result, INPUT_ROOT)
    return result


def lineage():
    m = frozen(MQ / "m8_d_training_preparation_v1/post_training_freeze_audit_v1/PV_MQ_M8_D_formal_freeze_audit_v1.json", M8_HASH)
    t = frozen(MQ / "t8_d_training_preparation_v1/post_training_freeze_audit_v1/PV_MQ_T8_D_formal_freeze_audit_v1.json", T8_HASH)
    pair_path = MQ / "foldd_pair_contract_v1/PV_MQ_FOLDD_pair_contract_v1.json"
    pair = frozen(pair_path, m["pair_contract_sha256"])
    worker.need(t["m8_audit_sha256"] == M8_HASH and m["full_batches_matched"] == t["full_batches_matched"] == 3900
                and t["run_identity"] == dict(fold="D", variant="T8", seed=worker.SEED)
                and t["checkpoint_readback"]["common_ledger"] == m["common_ledger_sha256"]
                and m["start_rng"] == t["runtime_rng"], "paired training audit chain")
    m_final = m["final_checkpoint"]
    checkpoints = dict(
        M8={k: m_final[k] for k in ("path", "bytes", "sha256")} | dict(state_sha256=m_final["independently_recomputed_state_sha256"]),
        T8=dict(path=t["output_directory"] + "/ckpt-last.pth", **t["files"]["ckpt-last.pth"],
                state_sha256=t["checkpoint_readback"]["t8_final"]),
    )
    return pair, checkpoints


def remote(code):
    packed = base64.b64encode(zlib.compress(code.encode(), 9)).decode()
    command = f"{PY} -I -S -B -c 'import zlib,base64;exec(zlib.decompress(base64.b64decode(\"{packed}\")))'"
    worker.need(len(command.encode()) <= 2048, "split read-only server calls")
    run = subprocess.run(["wsl.exe", "-d", "Ubuntu-20.04", "--exec", "/home/zhj/.local/bin/hpc5000",
                          "exec", "--timeout", "40", "--", command], capture_output=True, timeout=55)
    stdout = run.stdout.decode("utf8", errors="replace").strip()
    worker.need(run.returncode == 0, stdout + run.stderr.decode("utf8", errors="replace"))
    return json.loads(stdout.splitlines()[-1])


def readiness(rows, checkpoints, p0, worker_pin, request_pin, observer):
    core = remote(f"""
import json,os,socket,shutil,sys
from pathlib import Path
import hashlib
def exact(r):
 p=Path(r['path'])
 assert p.resolve(strict=True)==p and p.stat().st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 return p
pins={repr([request_pin, worker_pin, observer, p0["python"], *checkpoints.values()])}
rq,worker,*more=[exact(r) for r in pins]
q=json.loads(rq.read_bytes())
g={{'__name__':'p0_reused','__file__':str(worker)}}
exec(compile(worker.read_bytes(),str(worker),'exec'),g)
native,assets=g['collect_native_assets'](q)
for row in assets+[q['payload']['attention_8k.py']]:exact(row)
p=Path('/sys/fs/cgroup/memory')
mem=int((p/'memory.limit_in_bytes').read_text())-int((p/'memory.usage_in_bytes').read_text())
q['limits']['min_gpu_free_mib']=20480
targets={repr([worker.STAGE.as_posix(),worker.OUTPUT.as_posix()])}
assert not any(os.path.lexists(x) for x in targets)
parents={{str(Path(x).parent):[Path(x).parent.stat().st_dev,shutil.disk_usage(Path(x).parent).free] for x in targets}}
print(json.dumps(dict(host=socket.gethostname(),uid=os.getuid(),gpu=g['device'](q),parents=parents,targets=targets,
                      host_available_bytes=mem,dependency_count=len(assets)+1,python=str(Path(sys.executable).resolve()))))
""")
    batches = []
    for start in range(0, len(rows), 15):
        part = rows[start:start + 15]
        names = [PurePosixPath(r["input"]["path"]).name for r in part]
        code = f"""
import json,sys,hashlib
from pathlib import Path
sys.path.append('/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages')
import numpy as np
root=Path({str(INPUT_ROOT)!r})
names={names!r}
result=[]
for n in names:
 p=root/n
 assert p.resolve(strict=True)==p
 b=p.read_bytes()
 with np.load(p,allow_pickle=False) as data:
  x=np.ascontiguousarray(data['partial'])
  assert x.shape==(8192,3) and x.dtype==np.float32 and np.isfinite(x).all()
  result.append([n,len(b),hashlib.sha256(b).hexdigest(),hashlib.sha256(x.tobytes()).hexdigest()])
print(json.dumps(result))
"""
        measured = remote(code)
        expected = [[name, r["input"]["bytes"], r["input"]["sha256"], r["partial_array_sha256"]]
                    for name, r in zip(names, part)]
        worker.need(measured == expected, f"server D8 file or array drift, row {start}")
        batches.append(dict(first_index=start, count=len(part),
                            rows_sha256=worker.digest(json.dumps(measured, separators=(",", ":")).encode())))
    return dict(core=core, input_batches=batches, inputs_verified=sum(r["count"] for r in batches))


def main():
    plan = scope()
    pair, checkpoints = lineage()
    old_path = P0 / "PV_MQ_P0_CUDA_request_v1.json"
    old = json.loads(old_path.read_bytes())
    prior = json.loads((INFER / "PV_MQ_P0_INFERENCE_request_v1.json").read_bytes())
    worker_pin = prior["p0_worker"]
    request_pin = prior["p0_request"]
    observer = prior["payload"]["s0_native_observer_v1.py"]
    worker.need(worker.file_hash(old_path) == request_pin["sha256"]
                and worker.file_hash(P0 / "pv_mq_p0_once.py") == worker_pin["sha256"]
                and worker.file_hash(INFER / "s0_native_observer_v1.py") == observer["sha256"], "local P0 pins")
    ready = readiness(plan["inputs"], checkpoints, old, worker_pin, request_pin, observer)
    resource = ready["core"]
    minimum_disk = 2 * 2**30
    minimum_host = 12 * 2**30
    worker.need(resource["host"] == old["hostname"] and resource["uid"] == old["uid"]
                and set(resource["targets"]) == {worker.STAGE.as_posix(), worker.OUTPUT.as_posix()}
                and ready["inputs_verified"] == 105
                and resource["host_available_bytes"] >= minimum_host
                and min(value[1] for value in resource["parents"].values()) >= minimum_disk,
                "resource and identity readiness")
    for name, content in ((SCOPE, plan), (READY, ready)):
        worker.emit(HERE / name, content)
    transport = ["pv_mq_native210_once.py", "launch_pv_mq_native210_once.sh", SCOPE]
    q = dict(schema="PV_MQ_MT_D_NATIVE210_ONCE_V1", status="PENDING_EXPLICIT_AUTHORIZATION",
             fold="D", seed=worker.SEED, arms=list(worker.ARMS), counts=worker.COUNTS,
             precision="FP32", batch_size=1, automatic_retry=False, label_access=False,
             hostname=old["hostname"], uid=old["uid"], device=old["device"], python=old["python"],
             parent_devices={p: row[0] for p, row in resource["parents"].items()},
             input_root=str(INPUT_ROOT), stage=worker.STAGE.as_posix(), output=worker.OUTPUT.as_posix(),
             construction=pair["initial_state"]["construction"], checkpoints=checkpoints,
             p0_worker=worker_pin, p0_request=request_pin, observer=observer,
             m8_audit_sha256=M8_HASH, t8_audit_sha256=T8_HASH,
             readiness_sha256=worker.file_hash(HERE / READY),
             cpu_contract_sha256=worker.file_hash(HERE / "PV_MQ_MT_D_native210_CPU_contract_v1.json"),
             payload={name: record(HERE / name, worker.STAGE / name) for name in transport},
             limits=dict(wall_s=3300, min_gpu_free_mib=20480, peak_reserved_bytes=20 * 2**30,
                         max_rss_bytes=8 * 2**30, min_host_available_bytes=minimum_host,
                         min_disk_bytes=minimum_disk, max_output_bytes=512 * 2**20))
    worker.emit(HERE / worker.REQUEST, q)
    print(worker.file_hash(HERE / worker.REQUEST))


if __name__ == "__main__":
    main()

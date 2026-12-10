"""Bind the frozen P4 request after local regression and bounded server checks."""

import base64
import json
import math
from pathlib import Path
import runpy
import sys
import zlib

from p4_launch_once import HERE, REQUEST, digest, input_pins, planned_jobs, require, validate_schedule, write_exclusive

ROOT = HERE.parent
SCOPE = HERE / "PV1_CB_P4_same_gpu_measurement_request_preparation_v1.json"
CPU = HERE / "PV1_CB_P4_CPU_contract_v1.json"
LIVE = HERE / "PV1_CB_P4_remote_measurement_readonly_v1.json"
INSTALL = "/home/jovyan/pv1_cb_p4_resource_mrb8dn_v1"


def read(p):
    return json.loads(p.read_bytes())


def local_pin(p, remote=None):
    return dict(path=remote or str(p),bytes=p.stat().st_size,sha256=digest(p))


def config():
    m = read(SCOPE)
    require(digest(SCOPE) == "884b6d47097dbd61618b4a020e496216cd35f076159634e82be5f8fce137e5b0",
            "preparation SHA256")
    validate_schedule(m)
    c = read(Path(m["constructor_request"]["path"]))
    require(digest(Path(m["constructor_request"]["path"])) == m["constructor_request"]["sha256"]
            and digest(Path(m["constructor_audit"]["path"])) == m["constructor_audit"]["sha256"],
            "construction evidence")
    n = read(ROOT/"native_cd420_preparation_v1/PV1_CB_CD_native420_request_v1.json")
    require(digest(ROOT/"native_cd420_preparation_v1/pv1_cb_native420_once.py") == n["payload"][0]["sha256"],
            "frozen Native baseline implementation")
    train = {}
    for arm,sub,entry in (("PCN8","pcn8_c","train_pcn8_c.py"),("Ada8-DN","ada8_dn_c","train_ada8_dn_c.py")):
        path = next(ROOT.glob(f"{sub}_training_preparation_v1/*_request_v1.json"))
        j = read(path)
        require(digest(path) == m["folds"]["C"]["checkpoints"][arm]["training_request_sha256"],"training request SHA")
        train[arm] = next(p for p in j["payload"] if p["path"].endswith("/"+entry))
        require(digest(path.parent/entry) == train[arm]["sha256"],"baseline optimizer source")
    baseline = dict(model_root=n["model_root"],provider_root=n["provider_root"],environment=n["environment"],
                    site_packages=str(Path(n["environment"]["ops"]["torch"]["path"]).parent.parent).replace("\\","/"),
                    native_entry=n["payload"][0],training_entry=train)
    # Keep a single identity per remote path and reject competing bindings.
    assets = {}
    for pin in (*c["reused_assets"],*c["helpers"].values(),c["entry"],c["attention_pin_change"]["replacement"],
                *n["runtime"],baseline["native_entry"],*train.values()):
        identity = {k:pin[k] for k in ("path","bytes","sha256")}
        require(assets.setdefault(pin["path"],identity)==identity,"conflicting runtime identity")
    entries = [local_pin(HERE/name,INSTALL+"/"+name) for name in ("p4_launch_once.py","p4_measure_once.py")]
    return dict(schema="PV1_CB_P4_SAME_GPU_MEASUREMENT_REQUEST_V1",
                status="PENDING_SEPARATE_INSTALL_AND_SINGLE_EXECUTION_AUTHORIZATION",
                execution_authorized=False,automatic_retry=False,python=c["python"],seed=c["seed"],
                install_root=INSTALL,output=INSTALL+"/run",payload=entries,worker=entries[1],
                construction={k:c[k] for k in ("entry","folds","helpers","attention_pin_change")},
                measurement=m,measurement_scope=local_pin(SCOPE),baseline=baseline,
                limits=dict(disk_min_bytes=2<<30,host_available_min_bytes=12<<30,min_gpu_free_mib=20480,
                            unit_rss_max_bytes=8<<30,unit_file_max_bytes=4<<20),
                remote_assets=list(assets.values()))


STATUS = """import json,os,shutil,socket,subprocess
from pathlib import Path
assert socket.gethostname()==HOST
def smi(flag):
 return subprocess.check_output(['nvidia-smi',flag,'--format=csv,noheader,nounits'],text=True,timeout=8).strip()
def mem():
 avail=int(next(l for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')).split()[1])*1024
 for limit,used in [('/sys/fs/cgroup/memory.max','/sys/fs/cgroup/memory.current'),('/sys/fs/cgroup/memory/memory.limit_in_bytes','/sys/fs/cgroup/memory/memory.usage_in_bytes')]:
  if Path(limit).is_file() and Path(limit).read_text().strip().isdigit():
   avail=min(avail,int(Path(limit).read_text())-int(Path(used).read_text()))
 return avail
print('PV1_CB_READONLY='+json.dumps(dict(host=HOST,gpu=smi('--query-gpu=uuid,driver_version,memory.total,memory.free').split(', '),
 jobs=smi('--query-compute-apps=pid'),disk_free=shutil.disk_usage('/home/jovyan').free,host_available=mem(),
 install_absent=not os.path.lexists(ROOT),output_absent=not os.path.lexists(ROOT+'/run'))))
"""
HASH = """import json,hashlib,socket
from pathlib import Path
assert socket.gethostname()==HOST
result=[]
for name in PATHS:
 p=Path(name)
 assert p.resolve(strict=True)==p and p.is_file(),name
 h=hashlib.sha256()
 with p.open('rb') as stream:
  for chunk in iter(lambda:stream.read(2**20),b''): h.update(chunk)
 result.append([p.stat().st_size,h.hexdigest()])
print('PV1_CB_READONLY='+json.dumps(result))
"""


def chunk_calls(paths, host):
    def build(batch):
        return f"HOST={host!r}\nPATHS={batch!r}\n"+HASH
    batch = []
    for path in paths:
        source = build(batch+[path])
        if len(base64.b64encode(zlib.compress(source.encode(),9))) > 1670:
            require(bool(batch),"single asset call does not fit")
            yield batch,build(batch)
            batch = []
        batch.append(path)
    if batch:
        yield batch,build(batch)


def probe(q):
    remote = runpy.run_path(str(ROOT/"p0_cuda_preparation_v1/readonly_probe.py"))["run_remote"]
    host = q["measurement"]["measurement_device"]["host"]
    source = f"HOST={host!r}\nROOT={INSTALL!r}\n"+STATUS
    device = q["measurement"]["measurement_device"]
    limits = q["limits"]
    def snapshot():
        obs = remote(source)
        require(obs["gpu"][:2]==[device["uuid"],device["driver"]] and not obs["jobs"]
                and int(obs["gpu"][3])>=limits["min_gpu_free_mib"]
                and obs["disk_free"]>=limits["disk_min_bytes"]
                and obs["host_available"]>=limits["host_available_min_bytes"]
                and obs["install_absent"] and obs["output_absent"],"live device, storage and targets")
        return obs
    start = snapshot()
    pins = {p["path"]:p for p in (q["python"],*q["remote_assets"],*input_pins(q["measurement"]))}
    observed = {}
    for paths, script in chunk_calls(list(pins),host):
        rows = remote(script,timeout=50)
        for path,(size,sha) in zip(paths,rows,strict=True):
            require((size,sha)==(pins[path]["bytes"],pins[path]["sha256"]),f"live asset mismatch: {path}")
            observed[path] = dict(bytes=size,sha256=sha)
        print(f"Verified {len(observed)}/{len(pins)} remote paths",flush=True)
    return dict(start=start,end=snapshot(),assets=observed,server_writes=0,model_calls=0,
                window_required_seconds=2*(q["measurement"]["budget"]["planned_per_fold_hard_timeout_seconds"]
                                             +q["measurement"]["budget"]["termination_grace_per_fold_seconds"]),
                future_gpu_reservation_verified=False,
                availability_basis="GPU idle and unchanged at both read-only observations; reservation not exposed")


def main():
    q = config()
    cpu = read(CPU)
    require(cpu["status"]=="CPU_CONTRACT_PASS" and cpu["entry_files"]==q["payload"], "CPU regression pins")
    if sys.argv[1:] == ["--probe"]:
        write_exclusive(LIVE,probe(q))
        return
    require(not sys.argv[1:], "optional --probe only")
    live = read(LIVE)
    expected = {p["path"]:(p["bytes"],p["sha256"]) for p in (q["python"],*q["remote_assets"],*input_pins(q["measurement"]))}
    require({k:(v["bytes"],v["sha256"]) for k,v in live["assets"].items()}==expected, "observed asset set")
    q.update(cpu_validation=local_pin(CPU),remote_readiness=local_pin(LIVE),
             authorization_scope="A single run, after independent no-overwrite installation audit and live preflight.",
             runtime_window="Requires a continuous window for both folds. Confirm availability again at launch.")
    target=HERE/REQUEST
    write_exclusive(target,q)
    require(read(target)==q,"final request readback")
    print(target,digest(target),len(expected))


if __name__=="__main__":
    main()

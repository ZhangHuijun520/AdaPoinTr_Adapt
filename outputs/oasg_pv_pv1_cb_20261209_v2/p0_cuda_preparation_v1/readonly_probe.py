"""Inspect the currently connected HPC environment without remote file writes."""

import base64
import argparse
import json
from pathlib import Path
import subprocess
import zlib

HERE = Path(__file__).resolve().parent
PYTHON = "/opt/conda/envs/adapointr-mamba/bin/python"
MODEL_ROOT = "/home/jovyan/adapointr_work/PoinTr"
PROVIDER_ROOT = MODEL_ROOT + "/third_party/r1b_pointnet2_cp310_b5ceb6d_v2_20261018/provider"
HOST = "shu-common-25721452-notebook-mrb8dn-0"
TARGET = "/home/jovyan/pv1_cb_p0_mrb8dn_v1"
CLIENT = ["wsl.exe","-d","Ubuntu-20.04","--exec","/home/zhj/.local/bin/hpc5000"]
MARK = "PV1_CB_READONLY="


def run_remote(src, timeout=30):
    program = base64.b64encode(zlib.compress(src.encode(),9)).decode()
    cmd = f"""{PYTHON} -I -B -c "import base64,zlib;exec(zlib.decompress(base64.b64decode('{program}')))" """
    assert len(cmd.encode()) <= 2048, "long readonly call"
    try:
        result = subprocess.run(CLIENT+["exec","--timeout",str(timeout),"--",cmd],
                                capture_output=True,timeout=timeout+15)
    except subprocess.TimeoutExpired:
        raise RuntimeError("Remote bounded readonly command timed out") from None
    stdout = result.stdout.decode(errors="replace")
    lines = [line for line in stdout.splitlines() if line.startswith(MARK)]
    if result.returncode or len(lines)!=1:
        error = result.stderr.decode(errors="replace").replace("\x00","")
        raise RuntimeError(f"Remote readonly check failed ({result.returncode}): {stdout[-1200:]} {error[-1400:]}")
    return json.loads(lines[0][len(MARK):])


def read(path):
    return json.loads(Path(path).read_bytes())


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--inputs-only",action="store_true")
    args=parser.parse_args()
    j0 = read(HERE.parent/"j0_readonly_freeze_v1/PV1_CB_J0_local_freeze_receipt_v1.json")
    p0 = read(HERE.parent/"p0_cpu_v1/P0_artificial_cpu_contract_v1.json")
    assert p0["status"]=="CPU_CONTRACTS_VERIFIED"
    base = f"""import socket,json,hashlib,os
from pathlib import Path
assert socket.gethostname()=={HOST!r},socket.gethostname()
def inspect(p):
 p=Path(p).resolve(strict=True)
 return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.file_digest(p.open("rb"),"sha256").hexdigest()) if hasattr(hashlib,"file_digest") else dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def emit(value):
 print({MARK!r}+json.dumps(value,sort_keys=True))
"""
    assets = None if args.inputs_only else run_remote(base+f"""
import shutil,subprocess,sys,importlib.util
from unittest.mock import patch
sys.path.insert(0,{PROVIDER_ROOT!r})
import torch
assert list((Path({PROVIDER_ROOT!r})/"pointnet2_ops").glob("_ext*.so")), "no prebuilt PointNet2; import suppressed"
with patch("torch.utils.cpp_extension.load",side_effect=RuntimeError("JIT prohibited")):
 from pointnet2_ops import pointnet2_utils
assert importlib.util.find_spec("chamfer") is None
fps=pointnet2_utils.furthest_point_sample
provider=__import__(getattr(fps,"__self__",fps).__module__,fromlist=["*"])
ops={{"pointnet2":inspect(pointnet2_utils.__file__),
      "fps_provider":inspect(provider.__file__),"torch":inspect(torch.__file__),
      "torch_binary":inspect(torch._C.__file__)}}
for name,module in list(sys.modules.items()):
 path=getattr(module,"__file__","") or ""
 if path.endswith(".so") and ("pointnet2" in name or name.endswith("._ext") and "pointnet" in path):
  ops[name]=inspect(path)
for name in ("numpy","yaml","timm","easydict","einops"):
 ops[name]=inspect(importlib.util.find_spec(name).origin)
def cmd(*a): return subprocess.check_output(a,text=True,timeout=8).strip()
gpu=cmd("nvidia-smi","--query-gpu=uuid,name,driver_version,memory.total,memory.free","--format=csv,noheader,nounits").splitlines()
assert len(gpu)==1
assert not cmd("nvidia-smi","--query-compute-apps=pid","--format=csv,noheader,nounits")
targets=[{TARGET!r},{TARGET!r}+"/run"]
assert not any(os.path.lexists(t) for t in targets)
emit(dict(host=socket.gethostname(),gpu=gpu[0].split(", "),python=inspect(sys.executable),
 torch_version=torch.__version__,cuda_build=torch.version.cuda,ops=ops,compute_apps=0,
 disk_free={{p:shutil.disk_usage(p).free for p in ("/home/jovyan","/tmp")}},target_absent=targets))
""")
    if assets is not None:
        assert any(k.startswith("pointnet2") and v["path"].endswith(".so") for k,v in assets["ops"].items())
    frozen_batches = {}
    for fold, idx in (("C",0),("D",2)):
        paths = j0["folds"][fold]["training"]
        order = read(paths["order"]["path"])["epochs"][0]["batches"][idx]
        rows = {r["case_id"]:r for r in read(paths["training_rows"]["path"])}
        pins = [rows[c] for c in order]
        assert len(pins)==8 and all(not r["br_ho_overlap"] for r in pins)
        verified = []
        for at in range(0,8,4):
            subset = pins[at:at+4]
            result = run_remote(base+f"""
import numpy as np
pins={[(r['case_id'],r['remote_path']) for r in subset]!r}
out=[]
for c,path in pins:
 p=Path(path)
 assert p.resolve(strict=True)==p and p.is_file()
 d=inspect(p)
 with np.load(p,allow_pickle=False) as z:
  assert set(z.files)=={{"partial","implant"}}
  a,b=z["partial"],z["implant"]
  assert a.shape==b.shape==(8192,3) and a.dtype==b.dtype==np.float32
  assert np.isfinite(a).all() and np.isfinite(b).all()
 out.append(dict(case_id=c,file=d,d8=hashlib.sha256(a.tobytes()).hexdigest(),g8=hashlib.sha256(b.tobytes()).hexdigest()))
emit(out)
""")
            for expected, actual in zip(subset,result,strict=True):
                assert (actual["case_id"],actual["file"]["sha256"],actual["file"]["bytes"],
                        actual["d8"],actual["g8"])==(expected["case_id"],expected["sha256"],expected["bytes"],
                                                     expected["d8_row_bytes_sha256"],expected["g8_row_bytes_sha256"])
            verified.extend(result)
        frozen_batches[fold] = dict(epoch=0,batch=idx,rows=verified)
    print(json.dumps(dict(status="REMOTE_INPUTS_PASS" if args.inputs_only else "REMOTE_READONLY_PASS",
                          environment=assets,batches=frozen_batches),indent=2))


if __name__=="__main__":
    main()

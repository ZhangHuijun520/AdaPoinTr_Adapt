"""Remote FC-only stage for CA50. No raw input or reference reader."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import sys
import tarfile
import time

import numpy as np


def exact(record):
    p=Path(record["path"])
    if p.resolve(strict=True)!=p or p.stat().st_size!=record["bytes"]:
        raise ValueError("bound runtime path")
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(2**20),b""):
            h.update(b)
    if h.hexdigest()!=record["sha256"]:
        raise ValueError("bound runtime hash")
    return p


def load(record,name):
    p=exact(record)
    spec=importlib.util.spec_from_file_location(name,p)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def produce(q,control,request_hash,authorization_hash):
    d=q["device"]
    if (socket.gethostname()!=d["hostname"] or os.getuid()!=d["uid"] or
            os.environ.get("CUDA_VISIBLE_DEVICES")!=d["gpu_uuid"]):
        raise ValueError("bound FC device")
    rows=q["rows"]
    if len(rows)!=50 or len({r["case_id"] for r in rows})!=50:
        raise ValueError("FC count")
    archive=Path(q["result_archive"])
    out=archive.parent
    if out.parent.resolve(strict=True)!=out.parent or os.path.lexists(out):
        raise ValueError("fresh remote result parent")
    pilot=load(control["pilot_kernel"],"ca50_frozen_pilot")
    kernel=load(control["production_kernel"],"ca50_fc_kernel")
    allowed={r["cache"]["path"] for r in rows}|{r["path"] for r in q["native_scope"]["checkpoints"].values()}
    def guard(event,args):
        if event=="open" and not isinstance(args[0],int):
            path=Path(os.fsdecode(args[0])).resolve()
            if path.suffix.lower() in (".npz",".npy",".nrrd",".pth",".pt") and str(path) not in allowed:
                raise PermissionError("remote FC observation only")
    sys.addaudithook(guard)
    out.mkdir()
    with (out/"attempt.json").open("x",encoding="utf-8") as f:
        json.dump(dict(request_sha256=request_hash,authorization_sha256=authorization_hash),f)
    seen=[]
    begun=time.monotonic()
    try:
        model,torch,fc,device=pilot.model_worker(dict(q,bindings=q["model_entry_bindings"],
                                             limits={"gpu_allocated_bytes":12*2**30}))
        before=fc.fingerprint(model)
        temp=archive.with_suffix(".tmp")
        with temp.open("xb") as stream,tarfile.open(fileobj=stream,mode="w|gz") as tar:
            for row in rows:
                cache=kernel.checked_cache(exact(row["cache"]),row["array_hashes"])
                result=kernel.replay_S(cache,model,torch,fc,device)
                if torch.cuda.max_memory_allocated(device)>12*2**30:
                    raise ValueError("CUDA cap")
                blob=io.BytesIO()
                np.savez(blob,S=result)
                raw=blob.getvalue()
                name=row["case_id"]+".npz"
                member=tarfile.TarInfo(name)
                member.size=len(raw)
                tar.addfile(member,io.BytesIO(raw))
                seen.append(dict(name=name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
        if fc.fingerprint(model)!=before:
            raise ValueError("model/RNG stability")
        if temp.stat().st_size>32*2**20:
            raise ValueError("result archive size")
        with tarfile.open(temp,"r:gz") as t:
            actual=[dict(name=x.name,bytes=x.size,sha256=hashlib.sha256(t.extractfile(x).read()).hexdigest())
                    for x in t if x.isfile()]
        if actual!=seen:
            raise ValueError("FC archive readback")
        os.rename(temp,archive)
        sha=hashlib.sha256(archive.read_bytes()).hexdigest()
        completion=dict(counts=dict(S_FC=50,S_native=0,training=0),files=seen,
                        request_sha256=request_hash,archive=dict(path=str(archive),bytes=archive.stat().st_size,sha256=sha),
                        wall_s=time.monotonic()-begun)
        with (out/"completion.json").open("x",encoding="utf-8") as f:
            json.dump(completion,f,allow_nan=False)
        return completion
    except BaseException as error:
        with (out/"failure.json").open("x",encoding="utf-8") as f:
            json.dump(dict(error=str(error),completed=len(seen),request_sha256=request_hash),f)
        raise


if __name__=="__main__":
    if not (sys.flags.isolated and sys.dont_write_bytecode):
        raise ValueError("isolated startup")
    ctl,sha,req,auth=sys.argv[1:]
    raw=Path(ctl).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha or not all(len(x)==64 for x in (req,auth)):
        raise ValueError("control identity")
    control=json.loads(raw)
    q=json.loads(exact(control["remote_scope"]).read_bytes())
    result=produce(q,control,req,auth)
    print(json.dumps({k:result[k] for k in ("counts","archive","request_sha256")}),flush=True)

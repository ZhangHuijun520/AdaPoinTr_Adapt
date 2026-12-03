"""Content-bound RT205 transport and local materialization phase adapters."""
import ast
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile

import numpy as np


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def record(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(2**20),b""):
            h.update(b)
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h.hexdigest())


def exact(r):
    p=Path(r["path"])
    require(p.is_absolute() and p.resolve(strict=True)==p and p.is_file() and record(p)==r,"bound file identity")
    return p


def read(r):
    return json.loads(exact(r).read_bytes())


def load(r,name):
    spec=importlib.util.spec_from_file_location(name,exact(r))
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def previous(e,name):
    r=read(e["prior_receipts"][-1])
    require(r["name"]==name and r["request_sha256"]==e["request_sha256"],"previous phase identity")
    return r


def call(args,seconds):
    return subprocess.run(args,capture_output=True,check=True,timeout=seconds).stdout.decode("utf8").strip()


def remote_exec(q,argv,seconds):
    ident='test "$(hostname)" = '+shlex.quote(q["device"]["hostname"])
    command=ident+" && "+shlex.join(argv)
    require(len(command.encode())<=2048,"bounded remote command")
    return call(q["client"]+["exec","--timeout",str(seconds),"--",command],seconds+3)


def dispatch(q,e):
    previous(e,"device_and_installation")
    sec=e["seconds"]-5
    require(sec>0,"remote timeout reserve")
    d=q["device"]
    argv=["timeout","-k","1",str(sec),"env","CUDA_VISIBLE_DEVICES="+d["gpu_uuid"],
          "CUBLAS_WORKSPACE_CONFIG=:4096:8","OMP_NUM_THREADS=1","MKL_NUM_THREADS=1","CUDA_CACHE_DISABLE=1",
          d["python"],"-I","-B",q["remote_entry"]["path"],q["remote_control"]["path"],
          q["remote_control"]["sha256"],e["request_sha256"],e["authorization_sha256"]]
    # Verify the remote entry itself before allowing the isolated stage to start.
    receipt=json.loads(remote_exec(q,["/bin/sh","-c",
        'set -e; test "$(sha256sum -- "$1" | cut -d " " -f 1)" = "$2"; shift 2; exec "$@"',
        "check",q["remote_entry"]["path"],q["remote_entry"]["sha256"],*argv],sec+1))
    expected=dict(S_FC=205,S_native=0,training=0)
    archive=receipt["archive"]
    require(receipt["counts"]==expected and receipt["request_sha256"]==e["request_sha256"]
            and archive["path"]==q["archive"] and 0<archive["bytes"]<=32*2**20
            and len(archive["sha256"])==64,"remote FC completion contract")
    return dict(counts=expected,remote_archive=archive,new_output_bytes=archive["bytes"])


def stable_path(p):
    require(p.is_absolute() and p.parent.resolve(strict=True)==p.parent and not os.path.lexists(p),"fresh output")
    return p


def receive(q,e):
    prior=previous(e,"remote_fc")
    r=prior["remote_archive"]
    require(r["path"]==q["archive"] and r["bytes"]<=32*2**20,"return archive scope")
    paths=q["case_paths"]
    require(len(paths)==205 and len(set(paths))==205,"return case contract")
    # Check identity again before transfer.
    remote_exec(q,["true"],min(8,e["seconds"]-5))
    p=stable_path(Path(q["local_archive"]))
    sec=e["seconds"]-10
    require(sec>0,"return timeout reserve")
    local="/mnt/"+p.drive[0].lower()+"/"+p.as_posix()[3:] if os.name=="nt" else str(p)
    call(q["client"]+["get","--timeout",str(sec),r["path"],local],sec+3)
    raw=record(p)
    require(raw["bytes"]==r["bytes"] and raw["sha256"]==r["sha256"],"returned archive identity")
    dest=stable_path(Path(q["returned_root"]))
    with tarfile.open(exact(raw),"r:gz") as tar:
        members=tar.getmembers()
        require([m.name for m in members]==[c+".npz" for c in paths]
                and all(m.isfile() and not m.issparse() and 0<m.size<110000 for m in members),"ordered S members")
        require(raw["bytes"]+sum(m.size for m in members)<=e["remaining_output_bytes"],"returned output cap")
        dest.mkdir()
        records={}
        for cid,m in zip(paths,members,strict=True):
            target=dest/m.name
            require(str(target)==paths[cid],"S output path")
            data=tar.extractfile(m).read()
            with np.load(io.BytesIO(data),allow_pickle=False) as z:
                require(z.files==["S"] and z["S"].shape==(8192,3)
                        and z["S"].dtype==np.float32 and np.isfinite(z["S"]).all(),"S-only member")
            records[cid]=atomic(target,data)
    return dict(counts={"returned_S":205},returned=records,
                new_output_bytes=raw["bytes"]+sum(r["bytes"] for r in records.values()))


def atomic(p,data):
    stable_path(p)
    temp=p.with_suffix(p.suffix+".tmp")
    with temp.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    require(temp.read_bytes()==data,"atom readback")
    os.rename(temp,p)
    return dict(path=str(p),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def save_npz(path,data,budget):
    buf=io.BytesIO()
    np.savez_compressed(buf,**data)
    require(buf.tell()<=budget,"local case output cap")
    return atomic(Path(path),buf.getvalue())


def case_stage(j):
    """One local domain per isolated subprocess."""
    spec=j["spec"]
    mode=j["mode"]
    budget=j["budget"]
    if mode=="project":
        with np.load(exact(spec["point_stager_source"]),allow_pickle=False) as z:
            d=z["partial"]
        require(hashlib.sha256(d.tobytes()).hexdigest()==spec["partial_sha256"],"D partial hash")
        with np.load(exact(spec["source_visible_cache"]),allow_pickle=False) as z:
            cache={k:z[k] for k in ("H","Q","P0","parent_id")}
        require({k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in cache.items()}==spec["array_hashes"],
                "projected cache tensors")
        return save_npz(j["target"],dict(partial=d,**cache),budget)
    cfg=j["dependencies"]
    k=load(cfg["kernel"],"rt205_case_kernel")
    timing=load(cfg["timing"],"rt205_case_timing")
    targets=[Path(spec["output"])]
    if mode=="visible":
        allow={j["projected"]["path"],j["returned"]["path"]}
    else:
        allow={r["path"] for r in spec["reference_inputs"].values()}|{j["visible"]["path"]}
        targets.append(Path(spec["reference_output"]))
    permitted_outputs={str(t) for t in targets}|{str(t.with_suffix(t.suffix+".tmp")) for t in targets}
    def guard(event,args):
        if event=="open" and not isinstance(args[0],int):
            path=str(Path(os.fsdecode(args[0])).resolve())
            mode=args[2]
            if path.lower().endswith((".npz",".npy",".nrrd",".pth",".pt")) and path not in permitted_outputs:
                require(path in allow and not mode & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC),
                        "cross-domain asset read denied")
    sys.addaudithook(guard)
    if mode=="visible":
        with np.load(exact(j["projected"]),allow_pickle=False) as a, np.load(exact(j["returned"]),allow_pickle=False) as b:
            require(set(a.files)==set(k.CACHE_KEYS)|{"partial"} and b.files==["S"],"visible member boundary")
            src=exact(cfg["fps"])
            node,=[n for n in ast.parse(src.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name=="fps"]
            ns={"np":np}
            exec(compile(ast.Module(body=[node],type_ignores=[]),str(src),"exec"),ns)
            value=k.visible_case(a["partial"],{x:a[x] for x in k.CACHE_KEYS},b["S"],
                frame=spec["normalization"],fps=ns["fps"],timing=timing)
        return save_npz(spec["output"],value,budget)
    require(mode=="supervision","case phase")
    pilot=load(cfg["pilot"],"rt205_case_pilot")
    row=dict(spec["reference_inputs"],reference_expectation=spec["reference_expectation"])
    ref,_=k.reference_case(row,pilot,cfg["reader"],cfg["metrics"])
    require(pilot.sha(np.column_stack((ref["affine"],ref["origin"])).tobytes())==spec["affine_sha256"],"supervision affine")
    r=save_npz(spec["reference_output"],ref,budget)
    with np.load(exact(j["visible"]),allow_pickle=False) as z:
        labels=k.supervision_case(z["world"],z["F"],ref,timing)
    s=save_npz(spec["output"],labels,budget-r["bytes"])
    return dict(reference=r,supervision=s)


def materialize(q,e):
    returned=previous(e,"return_S")["returned"]
    visible=read(q["visible_binding"])["rows"]
    supervision=read(q["supervision_binding"])["rows"]
    require(len(visible)==len(supervision)==len(returned)==205 and len(q["reuse5"])==5,"local RT counts")
    import time
    deadline=time.monotonic()+e["seconds"]-2
    cfg={key:q[key] for key in ("kernel","pilot","timing","fps","reader","metrics")}
    cases=list(q["reuse5"])
    for r in cases:
        exact(r["visible"])
        exact(r["supervision"])
    used=0
    def stage(job):
        left=int(deadline-time.monotonic())
        require(left>0,"local phase deadline")
        proc=subprocess.run([sys.executable,"-I","-B",str(Path(__file__)),"--case"],
            input=json.dumps(job),text=True,capture_output=True,timeout=left)
        if proc.returncode:
            raise RuntimeError(proc.stderr[-12000:])
        return json.loads(proc.stdout)
    for v,s in zip(visible,supervision,strict=True):
        cid=v["case_id"]
        require(cid==s["case_id"] and s["selection_input"]==v["output"],"local phase pairing")
        require(str(exact(returned[cid]))==v["verified_S_path"],"returned case path")
        for target in (s["output"],s["reference_output"],v["output"],v["D_only_path"]):
            path=Path(target)
            require(path.parent.parent==Path(e["receipt_path"]).parent,"case output inside journal")
            path.parent.mkdir(exist_ok=True)
        v=dict(v,array_hashes=q["array_hashes"][cid])
        cap=e["remaining_output_bytes"]-used
        projected=stage(dict(mode="project",spec=v,target=v["D_only_path"],budget=cap))
        used+=projected["bytes"]
        vv=stage(dict(mode="visible",spec={k:v[k] for k in ("normalization","output")},
            projected=projected,returned=returned[cid],dependencies={k:cfg[k] for k in ("kernel","timing","fps")},
            budget=e["remaining_output_bytes"]-used))
        used+=vv["bytes"]
        sup=stage(dict(mode="supervision",spec=s,visible=vv,dependencies={k:cfg[k] for k in
                  ("kernel","timing","pilot","reader","metrics")},budget=e["remaining_output_bytes"]-used))
        used+=sum(z["bytes"] for z in sup.values())
        cases.append(dict(case_id=cid,visible=vv,**sup))
    require([r["case_id"] for r in cases]==q["case_order"],"RT210 order")
    return dict(counts=dict(reference_pairs=205,visible_cases=205,supervision_cases=205),
                new_output_bytes=used,cases=cases)


if __name__=="__main__":
    require(sys.flags.isolated and sys.dont_write_bytecode,"isolated stage")
    e=json.load(sys.stdin)
    if sys.argv[1:]==["--case"]:
        print(json.dumps(case_stage(e),allow_nan=False))
        sys.exit(0)
    q=read(e["phase_control"])
    actions=dict(remote_fc=dispatch,return_S=receive,local_materialization=materialize)
    require(e["name"]==q["phase"],"phase control identity")
    outcome=actions[e["name"]](q,e)
    payload=dict(outcome,name=e["name"],request_sha256=e["request_sha256"])
    raw=json.dumps(payload,allow_nan=False).encode()
    rec=atomic(Path(e["receipt_path"]),raw)
    print(json.dumps(dict(status="COMPLETE",name=e["name"],request_sha256=e["request_sha256"],
                          counts=outcome["counts"],receipt=rec)))


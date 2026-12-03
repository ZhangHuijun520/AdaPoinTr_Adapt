"""Single-use HO55 visible request. Explicitly excludes supervision and CA."""
import argparse
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import time

import numpy as np
import psutil


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def record(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(2**20),b""):h.update(b)
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h.hexdigest())


def exact(r):
    p=Path(r["path"])
    need(p.is_absolute() and p.resolve(strict=True)==p and p.is_file() and record(p)==r,"asset identity")
    return p


def read(r):
    return json.loads(exact(r).read_bytes())


def load(r,name):
    sp=importlib.util.spec_from_file_location(name,exact(r))
    m=importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def freeze(path,data):
    with path.open("x",encoding="utf8",newline="\n") as f:
        json.dump(data,f,allow_nan=False,indent=2);f.write("\n")


def remote_json(raw):
    prefix="CPR_HO55_JSON "
    records=[line[len(prefix):] for line in raw.splitlines() if line.startswith(prefix)]
    need(len(records)==1,"one bounded HO55 read-only receipt")
    return json.loads(records[0])


def preflight(q,links):
    rem=q["remote"]
    rows=q["install_mapping"]
    gpu=links.remote_exec(rem,["nvidia-smi","-i",q["device"]["gpu_uuid"],
         "--query-gpu=uuid,driver_version,memory.total,memory.free","--format=csv,noheader,nounits"],20)
    vals=[x.strip() for x in gpu.split(",")]
    d=q["device"]
    need(len(vals)==4 and vals[0]==d["gpu_uuid"] and vals[1]==d["driver"]
         and int(vals[2])==d["total_mib"] and int(vals[3])*2**20*.8>=12*2**30,"HO GPU admission")
    source="""import sys,os,json,hashlib,shutil
out,uid,exe,*paths=sys.argv[1:]
assert os.getuid()==int(uid) and os.path.realpath(sys.executable)==exe
assert not os.path.lexists(out) and shutil.disk_usage('/home/jovyan').free>=16*2**30
rows=[]
for p in paths:
 assert os.path.realpath(p)==p and os.path.isfile(p)
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1048576),b''): h.update(b)
 rows.append([os.stat(p).st_size,h.hexdigest()])
print('CPR_HO55_JSON '+json.dumps(rows))"""
    for i in range(0,len(rows),7):
        batch=rows[i:i+7]
        seen=remote_json(links.remote_exec(rem,[d["python"],"-I","-B","-c",source,
                   rem["root"],str(d["uid"]),d["python"],*(x["path"] for x in batch)],25))
        need(seen==[[x["bytes"],x["sha256"]] for x in batch],"installed runtime or cache hashes")


def remote_run(q,links,rh,ah,seconds):
    r,d=q["remote"],q["device"]
    cmd=["timeout","-k","1",str(seconds-8),"env","CUDA_VISIBLE_DEVICES="+d["gpu_uuid"],
      "CUBLAS_WORKSPACE_CONFIG=:4096:8","OMP_NUM_THREADS=1","MKL_NUM_THREADS=1","CUDA_CACHE_DISABLE=1",
      d["python"],"-I","-B",r["entry"]["path"],r["control"]["path"],r["control"]["sha256"],rh,ah]
    # Read the committed on-server receipt independently of runtime stdout.
    links.remote_exec(r,cmd,seconds-5)
    source="""import os,sys,json
p=sys.argv[1]
assert os.path.realpath(p)==p and os.path.isfile(p) and os.stat(p).st_size<65536
with open(p,'rb') as f:q=json.load(f)
print('CPR_HO55_JSON '+json.dumps(q,separators=(',',':')))"""
    c=remote_json(links.remote_exec(r,[d["python"],"-I","-B","-c",source,r["completion"]],15))
    need(c["request_sha256"]==rh and c["counts"]==dict(S_FC=55,S_native=0,training=0)
         and c["archive"]["path"]==r["archive"] and 0<c["archive"]["bytes"]<32*2**20
         and [x["name"] for x in c["files"]]==[x["case_id"]+".npz" for x in q["rows"]],"remote S freeze")
    return c


def fetch(q,links,out,commit):
    remote=commit["archive"]
    path=links.stable_path(out/"S_outputs.tar.gz")
    dest="/mnt/"+path.drive[0].lower()+"/"+path.as_posix()[3:]
    links.call(q["remote"]["client"]+["get","--timeout","75",remote["path"],dest],82)
    got=record(path)
    need(got["sha256"]==remote["sha256"] and got["bytes"]==remote["bytes"],"S archive identity")
    selected={}
    with tarfile.open(path,"r:gz") as t:
        m=t.getmembers()
        need(len(m)==55,"S archive member count")
        for atom,expected in zip(m,commit["files"],strict=True):
            need(atom.isfile() and not atom.issparse() and atom.name==expected["name"] and atom.size==expected["bytes"]
                 and 0<atom.size<100000,"S archive member")
            data=t.extractfile(atom).read()
            need(hashlib.sha256(data).hexdigest()==expected["sha256"],"S member hash")
            with np.load(io.BytesIO(data),allow_pickle=False) as z:
                need(z.files==["S"] and z["S"].shape==(8192,3) and z["S"].dtype==np.float32
                     and np.isfinite(z["S"]).all(),"S only")
            selected[atom.name.removesuffix(".npz")]=links.atomic(out/"returned_S"/atom.name,data)
    return got,selected


def run(q,rh,ah):
    begun=time.monotonic()
    need(q["schema"]=="bcsp-cpr-p1-ho55-visible-v1" and q["status"]=="AWAITING_EXPLICIT_AUTHORIZATION"
         and q["execution_authorized"] is False,"frozen HO request")
    need(q["scope"]==dict(S_FC=55,S_native=0,visible_cases=55,readout_calls=825,same_k_controls=715,
               training=0,HO_labels=0,CA_cases=0),"HO55 visible scope")
    need(len(q["rows"])==55 and len({x["case_id"] for x in q["rows"]})==55 and len(q["install_mapping"])==58,"HO scope")
    bind=read(q["installed_audit"])
    need(bind["status"]=="HO55_VISIBLE_INSTALL_FORMAL_AUDIT_PASS" and bind["device"]==q["device"]
         and bind["files"]==q["install_mapping"],"separate installation audit")
    need(Path(sys.executable).resolve()==Path(q["python"]).resolve(strict=True),"local Python")
    out=Path(q["output"])
    need(out.parent.resolve(strict=True)==out.parent and not os.path.lexists(out)
         and shutil.disk_usage(out.parent).free>=16*2**30,"fresh output/storage")
    links=load(q["modules"]["linked"],"ca_linked")
    for key in ("CA_lock","HO_asset_binding"):
        exact(q["evidence"][key])
    lock=read(q["evidence"]["CA_lock"])
    need(q["selected_policy"]=={k:lock[k] for k in ("config","arm","tau_r","tau_b","tau_i")},"locked CA policy")
    preflight(q,links)
    out.mkdir()
    freeze(out/"attempt.json",dict(request_sha256=rh,authorization_sha256=ah))
    for stage in ("visible","scores","returned_S","projected","normalized"):
        (out/stage).mkdir()
    rows=[]
    used=0
    p=psutil.Process()
    peak=0
    def check():
        nonlocal peak
        peak=max(peak,p.memory_info().rss)
        need(peak<=8*2**30 and time.monotonic()-begun<1020 and used<=2*2**30
             and shutil.disk_usage(out).free>=8*2**30,"HO resource cap")
    try:
        remote=remote_run(q,links,rh,ah,300)
        freeze(out/"remote_fc_receipt.json",remote)
        archive,selected=fetch(q,links,out,remote)
        used=archive["bytes"]+sum(r["bytes"] for r in selected.values())
        score=load(q["modules"]["score"],"ho_readout_score")
        policy=load(q["modules"]["policy"],"ho_frozen_policy")
        head=load(q["modules"]["readout"],"ca_readout")
        sys.path.insert(0,q["torch_root"])
        import torch
        need(torch.__version__==q["torch_version"] and torch.version.cuda is None
             and Path(torch.__file__).resolve().is_relative_to(Path(q["torch_root"])),"bound CPU Torch")
        torch.set_num_threads(1)
        models=score.readout(torch,head.model,exact,q["heads"])
        for v in q["rows"]:
            check()
            cid=v["case_id"]
            job=dict(row=v,returned=selected[cid],modules=q["modules"],transform=q["transform"],
                     output=str(out),budget=2*2**30-used)
            left=int(1020-(time.monotonic()-begun))
            need(left>0,"remaining HO budget")
            proc=subprocess.run([sys.executable,"-I","-B",str(Path(__file__)),"--feature-case"],
                    input=json.dumps(job),capture_output=True,text=True,timeout=left)
            if proc.returncode:
                raise RuntimeError(proc.stderr[-12000:])
            step=json.loads(proc.stdout)
            used+=sum(x["bytes"] for x in step.values())
            with np.load(exact(step["normalized"]),allow_pickle=False) as z:
                values=score.score(z["features"],z["F"],z["B0_B5"],z["clipped"],cid,torch,models,head)
            values.update(policy.proposals(values,q["selected_policy"],q["per_arm_policies"],score.policy))
            result=links.save_npz(str(out/"scores"/(cid+".npz")),values,2*2**30-used)
            used+=result["bytes"]
            rows.append(dict(case_id=cid,source_id=v["source_id"],returned=selected[cid],scores=result,**step))
        check()
        freeze(out/"completion.json",dict(status="HO55_VISIBLE_COMPLETE_AWAITING_FREEZE",request_sha256=rh,
             counts=q["scope"],rows=rows,elapsed_s=time.monotonic()-begun,sampled_rss_bytes=peak,
             output_bytes=used,HO_labels_access=0,CA_access=0,selected_policy=q["selected_policy"],control_order=policy.CONTROLS))
    except BaseException as error:
        freeze(out/"failure.json",dict(status="FAILED_STOP_NO_RETRY",request_sha256=rh,error=str(error),rows=rows,
                                       elapsed_s=time.monotonic()-begun))
        raise


def feature_case(job):
    q=job["modules"]
    links=load(q["linked"],"ca_case_links")
    kernel=load(q["kernel"],"ca_case_kernel")
    baseline=load(q["baseline"],"ca_case_baseline")
    v=job["row"];out=Path(job["output"]);cid=v["case_id"]
    case=dict(point_stager_source=v["point"],partial_sha256=v["partial_sha256"],
              source_visible_cache=v["cache"],array_hashes=v["cache_member_sha256"])
    cap=job["budget"]
    d=links.case_stage(dict(mode="project",spec=case,target=str(out/"projected"/(cid+".npz")),budget=cap))
    visible_job=dict(mode="visible",spec=dict(output=str(out/"visible"/(cid+".npz")),normalization=v["frame"]),
        projected=d,returned=job["returned"],dependencies={k:q[k] for k in ("kernel","timing","fps")},budget=cap-d["bytes"])
    proc=subprocess.run([sys.executable,"-I","-B",q["linked"]["path"],"--case"],input=json.dumps(visible_job),
                        capture_output=True,text=True,timeout=30)
    if proc.returncode:
        raise RuntimeError(proc.stderr[-12000:])
    vis=json.loads(proc.stdout)
    with np.load(exact(job["transform"]),allow_pickle=False) as z: tf={k:z[k] for k in z.files}
    with np.load(exact(vis),allow_pickle=False) as z:
        x=kernel.h_features(z["G30_D10"],z["H_parent"],tf)
        x,clip=kernel.normalize(x,tf["normalization_mean"],tf["normalization_scale"])
        data=dict(features=x,F=z["F"],B0_B5=baseline.scores(z["G30_D10"],cid),clipped=clip)
    n=links.save_npz(str(out/"normalized"/(cid+".npz")),data,cap-d["bytes"]-vis["bytes"])
    return dict(projected=d,visible=vis,normalized=n)


if __name__=="__main__":
    if sys.argv[1:]==["--feature-case"]:
        need(sys.flags.isolated and sys.dont_write_bytecode,"isolated feature phase")
        print(json.dumps(feature_case(json.load(sys.stdin)),allow_nan=False))
        sys.exit(0)
    p=argparse.ArgumentParser()
    for k in ("request","request-sha256","authorization","authorization-sha256"):
        p.add_argument("--"+k,required=True)
    a=p.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode,"isolated entry")
    qb=Path(a.request).read_bytes();ab=Path(a.authorization).read_bytes()
    need(hashlib.sha256(qb).hexdigest()==a.request_sha256 and hashlib.sha256(ab).hexdigest()==a.authorization_sha256,
         "exact request authorization hashes")
    q=json.loads(qb)
    need(json.loads(ab)==dict(request_sha256=a.request_sha256,explicit_user_authorization=True),"separate authorization")
    need(exact(q["entry"])==Path(__file__).resolve(),"entry identity")
    for r in q["evidence"].values():exact(r)
    run(q,a.request_sha256,a.authorization_sha256)

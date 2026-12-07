"""Bounded local G0 pilot. Launch only with the frozen authorized request digest."""
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[key]="1"

import nrrd
import numpy as np
import psutil
import scipy
from scipy.spatial import cKDTree

HERE=Path(__file__).resolve().parent
PREP=HERE.parent
sys.path.insert(0,str(PREP))
import g0_sampling_v1 as sampling

REQUEST=HERE/"PV_SCALE_G0_pilot5_request_v1.json"
OUTPUT=HERE/"G0_pilot5_once_v1"
SCOPE=PREP/"PV_SCALE_G0_pilot5_scope_v1.json"
TAUS=(.5,1.,2.,3.,5.)
LIMITS=dict(case_wall_seconds=180,stage_wall_seconds=900,case_rss_bytes=8*2**30,
            min_available_ram_bytes=4*2**30,min_disk_bytes=10*2**30,output_bytes=128*2**20)
BIND={"entry":Path(__file__),"sampler":PREP/"g0_sampling_v1.py","scope":SCOPE,
      "preparation":PREP/"PV_SCALE_G0_S0_preparation_receipt_v1.json",
      "artificial":HERE/"G0_pilot_artificial_validation_v1.json"}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def identity(path):
    with path.open("rb") as f:
        h=hashlib.sha256()
        for block in iter(lambda:f.read(2**20),b""): h.update(block)
    return dict(bytes=path.stat().st_size,sha256=h.hexdigest())


def check(path,old):
    got=identity(Path(path))
    if any(got[k]!=old[k] for k in ("bytes","sha256") if k in old):
        raise ValueError(f"frozen identity changed: {Path(path).name}")
    return got


def load(path):
    return json.loads(Path(path).read_bytes())


def put(path,record):
    with path.open("x",encoding="utf-8") as f:
        json.dump(record,f,indent=2,allow_nan=False);f.write("\n")


def row_ids(req):
    return [r["case_id"] for r in req["rows"]]


def check_request(req):
    if (row_ids(req)!=["train__023__"+k for k in ("bilateral","frontoorbital","parietotemporal","random_1","random_2")]
            or req["output"]!=str(OUTPUT) or req["limits"]!=LIMITS or req["automatic_retry"] is not False
            or req["call_cap"]!=5 or set(req["assets"])!=set(BIND)):
        raise ValueError("unapproved request scope")
    env=dict(python=sys.version.split()[0],exe=sys.executable,numpy=np.__version__,scipy=scipy.__version__,
             pynrrd=nrrd.__version__,psutil=psutil.__version__)
    if env!=req["environment"]:raise ValueError("runtime version mismatch")
    for key,path in BIND.items():check(path,req["assets"][key])
    scope=load(SCOPE)["ordered_inputs"]
    if [{k:v for k,v in r.items() if k!="file_identities"} for r in req["rows"]]!=scope:
        raise ValueError("scope rows changed")
    for r in req["rows"]:
        for role in ("D","G","old_point_bank"):
            check(r[role]["path"],r["file_identities"][role])


def mask_from_asset(row,role):
    record=row[role]
    check(record["path"],row["file_identities"][role])
    array,header=nrrd.read(record["path"],index_order="F")
    key={"D":"defective","G":"implant"}[role]
    grid=dict(shape=list(map(int,header["sizes"])),axes=np.asarray(header["space directions"],float).tolist(),
              origin=np.asarray(header.get("space origin",[0,0,0]),float).tolist(),units=header.get("space units"))
    if grid!=row["expected_grid"][key] or tuple(grid["shape"])!=array.shape:
        raise ValueError("original grid mismatch")
    return array!=0,grid


def p95(d,w=None):
    o=np.argsort(d,kind="stable")
    if w is None:
        return float(d[o[int(np.ceil(.95*len(d)))-1]])
    c=np.cumsum(w[o]);return float(d[o[min(np.searchsorted(c,.95*c[-1]),len(d)-1)]])


def analyze(points,G,D,A,o):
    face=sampling.exposure(G,A,o)
    other=face.voxel.copy()
    other[np.arange(len(other)),face.axis]+=face.side
    valid=((other>=0)&(other<np.array(D.shape))).all(1)
    j=np.zeros(len(other),bool)
    j[valid]=D[tuple(other[valid].T)]
    if not j.any() or j.all():raise ValueError("empty E or J reference")
    offsets=np.asarray([[u*A[(k+1)%3]+v*A[(k+2)%3] for u in (-.25,.25) for v in (-.25,.25)] for k in range(3)])
    a2=(face.centers[:,None,:]+offsets[face.axis]).reshape(-1,3)
    ref=cKDTree(a2)
    out={}
    for label,p in points.items():
        tree=cKDTree(p)
        d=tree.query(face.centers,workers=2)[0]
        rev=ref.query(p,workers=2)[0]
        nn=tree.query(p,k=2,workers=2)[0][:,1]
        metrics=dict(rows=len(p),duplicate_rows=len(p)-len(np.unique(p,axis=0)),reverse_A2_p95_mm=p95(rev),
                     reverse_far20=float(np.mean(rev>20)),nearest_other_percentiles_mm=np.percentile(nn,[10,50,90]).tolist(),
                     forward={})
        for tag,idx in (("E",~j),("J",j)):
            w=face.area[idx]
            metrics["forward"][tag]=dict(area_mm2=float(w.sum()),p95_mm=p95(d[idx],w),
                coverage={str(t):float(w[d[idx]<=t].sum()/w.sum()) for t in TAUS})
        out[label]=metrics
    for tag in ("E","J"):
        a,b,c=[out[label]["forward"][tag] for label in ("R8","R16","R32")]
        assert a["p95_mm"]+1e-12>=b["p95_mm"] and b["p95_mm"]+1e-12>=c["p95_mm"]
        assert all(a["coverage"][str(t)]<=b["coverage"][str(t)]+1e-12 and b["coverage"][str(t)]<=c["coverage"][str(t)]+1e-12 for t in TAUS)
    return out


def run_case(row,path):
    D,gD=mask_from_asset(row,"D")
    G,gG=mask_from_asset(row,"G")
    if gD!=gG:raise ValueError("D/G coordinate mismatch")
    A=np.asarray(gG["axes"]);o=np.asarray(gG["origin"])
    norm=row["normalization"]; center=np.asarray(norm["center"]);scale=norm["scale"]
    master,key=sampling.sample_G_nested(G,D,A,o,row["case_id"],center,scale)
    assert key==row["seed_R_G"]
    old=row["old_point_bank"]
    check(old["path"],row["file_identities"]["old_point_bank"])
    with np.load(old["path"],allow_pickle=False) as z:
        g8=z["implant"]
    if g8.shape!=(8192,3) or g8.dtype!=np.float32 or sha(g8.tobytes())!=row["G8_target_sha256"]:
        raise ValueError("G8 ordered rows mismatch")
    qs=sampling.prefixes(master)
    # Compare the representation that would actually be stored and fed forward.
    worlds={"historical_G8":g8.astype(float)*scale+center}
    worlds.update({label:qs[n]["normalized"].astype(float)*scale+center for label,n in
                   zip(("R8","R16","R32"),sampling.COUNTS)})
    max_error=float(np.max(np.abs(worlds["R32"]-master["world"])))
    if max_error>max(1e-6,2e-6*scale):raise ValueError("roundtrip tolerance")
    result=analyze(worlds,G,D,A,o)
    with (path/"R32_master.npz").open("xb") as f:np.savez_compressed(f,**master)
    put(path/"result.json",dict(case_id=row["case_id"],RNG=key,grid=gG,roundtrip_max_mm=max_error,
         outputs=dict(master=identity(path/"R32_master.npz"),
         prefixes={str(n):sha(qs[n]["normalized"].tobytes()) for n in qs}),metrics=result))


def resource_floor():
    if psutil.virtual_memory().available<LIMITS["min_available_ram_bytes"] or shutil.disk_usage(HERE).free<LIMITS["min_disk_bytes"]:
        raise RuntimeError("startup resource floor")


def run(req,expected):
    check_request(req);resource_floor()
    OUTPUT.mkdir()
    put(OUTPUT/"attempt_started.json",dict(request_sha256=expected,order=row_ids(req)))
    start=time.monotonic(); rows=[]; fault=None
    try:
        for i,row in enumerate(req["rows"]):
            resource_floor()
            cell=OUTPUT/row["case_id"]
            cell.mkdir()
            put(cell/"dispatch.json",dict(request_sha256=expected,index=i,case_id=row["case_id"]))
            with (cell/"worker.log").open("xb") as log:
                proc=subprocess.Popen([sys.executable,"-B",str(Path(__file__)),"_worker",expected,str(i)],stdout=log,stderr=subprocess.STDOUT)
                t=time.monotonic(); peak=0
                try:
                    while proc.poll() is None:
                        try: peak=max(peak,psutil.Process(proc.pid).memory_info().rss)
                        except psutil.NoSuchProcess: break
                        if (peak>LIMITS["case_rss_bytes"] or time.monotonic()-t>LIMITS["case_wall_seconds"]
                                or time.monotonic()-start>LIMITS["stage_wall_seconds"]):
                            raise RuntimeError("wall or RSS limit")
                        time.sleep(.05)
                finally:
                    killed=proc.poll() is None
                    if killed:proc.kill()
                    proc.wait()
                    rows.append(dict(case_id=row["case_id"],exit_code=proc.returncode,killed=killed,
                                     wall_seconds=time.monotonic()-t,observed_peak_RSS=peak))
            if proc.returncode or killed:raise RuntimeError(f"case stopped: {row['case_id']}")
            if sum(p.stat().st_size for p in OUTPUT.rglob("*") if p.is_file())>LIMITS["output_bytes"]:
                raise RuntimeError("output byte limit")
            check(cell/"R32_master.npz",load(cell/"result.json")["outputs"]["master"])
    except BaseException as e:
        fault=f"{type(e).__name__}: {e}"
        raise
    finally:
        put(OUTPUT/"completion.json",dict(request_sha256=expected,status="COMPLETE" if not fault and len(rows)==5 else "FAILED_STOP",
              error=fault,cases=rows,completed=sum(x["exit_code"]==0 and not x["killed"] for x in rows),HO_reads=0,
              model_calls=0,SAP_calls=0,automatic_retry=False,wall_seconds=time.monotonic()-start))


if __name__=="__main__":
    raw=REQUEST.read_bytes(); expected=sha(raw); args=sys.argv[1:]
    if len(args)<2 or args[1]!=expected:raise SystemExit("Supply authorized complete SHA256.")
    req=json.loads(raw)
    if args[0]=="run" and len(args)==2:
        run(req,expected)
    elif args[0]=="_worker" and len(args)==3:
        i=int(args[2])
        if not 0<=i<5:raise ValueError("index scope")
        row=req["rows"][i]
        cell=OUTPUT/row["case_id"]
        if (load(OUTPUT/"attempt_started.json")!=dict(request_sha256=expected,order=row_ids(req))
                or load(cell/"dispatch.json")!=dict(request_sha256=expected,index=i,case_id=row["case_id"])):
            raise ValueError("missing dispatch binding")
        with (cell/"worker_started").open("xb"):pass
        run_case(row,cell)
    else:raise SystemExit("invalid invocation")

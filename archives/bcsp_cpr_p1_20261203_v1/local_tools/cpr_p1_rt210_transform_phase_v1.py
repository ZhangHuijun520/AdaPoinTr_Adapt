"""RT210 visible-only transform phase invoked by the RT205 one-use supervisor."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

import numpy as np
from scipy.linalg import svd


def exact(record):
    p=Path(record["path"])
    if not p.is_absolute() or p.resolve(strict=True)!=p or p.stat().st_size!=record["bytes"]:
        raise ValueError("input path or size")
    h=hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda:f.read(2**20),b""):
            h.update(block)
    if h.hexdigest()!=record["sha256"]:
        raise ValueError("input hash")
    return p


def write_arrays(path, cap, **arrays):
    path=Path(path)
    if path.parent.resolve(strict=True)!=path.parent or os.path.lexists(path):
        raise ValueError("fresh transform output")
    temp=path.with_suffix(".tmp")
    if sum(z.nbytes for z in arrays.values())+4096>cap:
        raise ValueError("phase output limit")
    with temp.open("xb") as f:
        np.savez(f,**arrays)
        f.flush()
        os.fsync(f.fileno())
    with np.load(temp,allow_pickle=False) as f:
        if set(f.files)!=set(arrays) or not all(np.array_equal(f[k],v) for k,v in arrays.items()):
            raise ValueError("transform atom readback")
    h=hashlib.sha256()
    with temp.open("rb") as f:
        for block in iter(lambda:f.read(2**20),b""):
            h.update(block)
    os.rename(temp,path)
    return dict(path=str(path),sha256=h.hexdigest(),bytes=path.stat().st_size)


def run(q, envelope):
    src=exact(q["kernel"])
    spec=importlib.util.spec_from_file_location("rt205_transform_kernel",src)
    k=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(k)
    previous=json.loads(exact(envelope["prior_receipts"][-1]).read_bytes())
    if previous["name"]!="local_materialization" or previous["request_sha256"]!=envelope["request_sha256"]:
        raise ValueError("materialization input receipt")
    cases=previous["cases"]
    if len(cases)!=210 or [r["case_id"] for r in cases]!=q["case_order"]:
        raise ValueError("RT210 transform order")
    visible=[exact(r["visible"]) for r in cases]
    for row,path in zip(cases,visible,strict=True):
        cid=row["case_id"]
        if str(path)!=q["case_paths"][cid][0] or row["supervision"]["path"]!=q["case_paths"][cid][1]:
            raise ValueError("exact RT-only path")
    def read(p,key):
        with np.load(p,allow_pickle=False) as z:
            return z[key]
    H=np.concatenate([read(path,"H_parent") for path in visible],axis=0)
    transform=k.fit_H(H,svd=svd,**q["pca_numerics"])
    del H
    def features():
        for p in visible:
            yield k.h_features(read(p,"G30_D10"),read(p,"H_parent"),transform)
    mean,scale=k.fit_normalization(features())
    cap=envelope["remaining_output_bytes"]
    m=write_arrays(q["transform_path"],cap,H_mean=transform["H_mean"],H_basis=transform["H_basis"],
        singular=transform["singular"],normalization_mean=mean,normalization_scale=scale)
    used=m["bytes"]
    outputs=[]
    norm_root=Path(q["case_paths"][q["case_order"][0]][2]).parent
    if norm_root.parent!=Path(envelope["receipt_path"]).parent or os.path.lexists(norm_root):
        raise ValueError("fresh normalized directory")
    norm_root.mkdir()
    for row,feat in zip(cases,features(),strict=True):
        value,clipped=k.normalize(feat,mean,scale)
        dst=q["case_paths"][row["case_id"]][2]
        if Path(dst).parent!=norm_root:
            raise ValueError("normalized directory binding")
        output=write_arrays(dst,cap-used,features=value,clipped=clipped)
        used+=output["bytes"]
        outputs.append(dict(row,normalized=output))
    counts={"normalized_cases":210}
    final=dict(counts=dict(S_FC=205,S_native=0,reference_pairs=205,visible_cases=205,
          supervision_cases=205,normalized_cases=210,training=0),cases=outputs,transform=m)
    report=dict(name="transform",request_sha256=envelope["request_sha256"],counts=counts,
                new_output_bytes=used,production=final)
    rp=Path(envelope["receipt_path"])
    with rp.open("x",encoding="utf8",newline="\n") as f:
        json.dump(report,f,allow_nan=False)
        f.write("\n")
    raw=rp.read_bytes()
    return dict(status="COMPLETE",name="transform",request_sha256=envelope["request_sha256"],counts=counts,
         receipt=dict(path=str(rp),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))


if __name__=="__main__":
    e=json.load(sys.stdin)
    if not (sys.flags.isolated and sys.dont_write_bytecode and e["name"]=="transform"
            and os.environ.get("MKL_NUM_THREADS")=="1"):
        raise ValueError("isolated transform startup")
    print(json.dumps(run(json.loads(exact(e["phase_control"]).read_bytes()),e)))



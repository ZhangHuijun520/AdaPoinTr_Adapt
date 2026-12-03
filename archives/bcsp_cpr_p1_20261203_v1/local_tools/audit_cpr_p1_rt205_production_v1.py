"""Formal read-only audit entry. Freeze control binds all paths and receipt hashes."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np


def exact(record):
    path = Path(record["path"])
    if not path.is_absolute() or path.resolve(strict=True)!=path or not path.is_file():
        raise ValueError("audit asset path")
    with path.open("rb") as stream:
        digest=hashlib.sha256()
        for block in iter(lambda:stream.read(2**20),b""):
            digest.update(block)
        if digest.hexdigest()!=record["sha256"] or path.stat().st_size!=record["bytes"]:
            raise ValueError(f"audit asset identity {path.name}")
    return path


def audit(control):
    kernel=exact(control["kernel"])
    spec=importlib.util.spec_from_file_location("rt205_audit_kernel",kernel)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    complete=json.loads(exact(control["production_completion"]).read_bytes())
    expected_counts=dict(S_FC=205,S_native=0,reference_pairs=205,visible_cases=205,
                         supervision_cases=205,normalized_cases=210,training=0)
    if complete["request_sha256"]!=control["production_request_sha256"] or complete["counts"]!=expected_counts:
        raise ValueError("RT205 completion binding")
    expected=control["case_order"]
    if len(expected)!=210 or [r["case_id"] for r in complete["cases"]]!=expected:
        raise ValueError("RT210 ordered membership")
    transform_path=exact(complete["transform"])
    if str(transform_path)!=control["transform_path"]:
        raise ValueError("transform output path")
    with np.load(transform_path,allow_pickle=False) as t:
        names={"H_mean","H_basis","singular","normalization_mean","normalization_scale"}
        if not names.issubset(t.files):
            raise ValueError("transform fields")
        transform={k:t[k] for k in names}
    basis=transform["H_basis"]
    if (basis.shape!=(32,384) or transform["H_mean"].shape!=(384,)
            or transform["singular"].shape!=(384,) or transform["normalization_mean"].shape!=(70,)
            or transform["normalization_scale"].shape!=(70,)
            or not all(np.isfinite(v).all() for v in transform.values())
            or not (transform["normalization_scale"]>0).all()):
        raise ValueError("transform shape/finiteness")
    np.testing.assert_allclose(basis@basis.T,np.eye(32),rtol=0,atol=1e-10)
    if not (basis[np.arange(32),np.argmax(np.abs(basis),axis=1)]>0).all():
        raise ValueError("PCA sign contract")
    rows=[]
    for index,r in enumerate(complete["cases"]):
        v=exact(r["visible"])
        s=exact(r["supervision"])
        n=exact(r["normalized"])
        if [str(v),str(s),str(n)]!=control["case_paths"][r["case_id"]]:
            raise ValueError("production exact case paths")
        if index<5 and (v!=exact(control["reused5"][index]["visible"]) or
                        s!=exact(control["reused5"][index]["supervision"])):
            raise ValueError("pilot reuse path")
        with np.load(v,allow_pickle=False) as vv,np.load(s,allow_pickle=False) as sup,np.load(n,allow_pickle=False) as norm:
            stored=norm["features"]
            if stored.shape!=(16384,72) or stored.dtype!=np.float32 or not np.isfinite(stored).all():
                raise ValueError("normalized RT shape")
            if not np.array_equal(stored[:,[11,12]],vv["G30_D10"][:,[11,12]]):
                raise ValueError("binary feature identity")
            unscaled=module.h_features(vv["G30_D10"],vv["H_parent"],transform)
            projected,clipped=module.normalize(unscaled,transform["normalization_mean"],transform["normalization_scale"])
            if not np.array_equal(stored,projected) or not np.array_equal(norm["clipped"],clipped):
                raise ValueError("frozen-transform projection or clipping")
            rows.append(dict(case_id=r["case_id"],source_id=control["source_order_by_case"][r["case_id"]],
                             **module.audit_labels(vv["F"],sup)))
    return dict(status="RT210_READONLY_AUDIT_REDUCED",counts=expected_counts,
                production_request_sha256=complete["request_sha256"],support=module.rt_support(rows))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--control",required=True)
    parser.add_argument("--sha256",required=True)
    args=parser.parse_args()
    control=Path(args.control)
    raw=control.read_bytes()
    if not (sys.flags.isolated and sys.dont_write_bytecode and hashlib.sha256(raw).hexdigest()==args.sha256):
        raise ValueError("audit control identity")
    q=json.loads(raw)
    if q["schema"]!="bcsp-cpr-p1-rt210-post-production-audit-v1":
        raise ValueError("audit scope")
    print(json.dumps(audit(q),allow_nan=False))


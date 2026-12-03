"""One-use continuation of RT205 using the independently frozen S archive."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import time

COUNTS = (
    {"returned_S":205},
    {"reference_pairs":205,"visible_cases":205,"supervision_cases":205},
    {"normalized_cases":210},
)
TOTAL=dict(S_FC=205,S_native=0,reference_pairs=205,visible_cases=205,
           supervision_cases=205,normalized_cases=210,training=0)
NAMES=("return_S","local_materialization","transform")
CAPS=(90,2746,85)


def need(condition, message):
    if not condition:
        raise ValueError(message)


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_helper(path):
    spec=importlib.util.spec_from_file_location("rt205_continuation_guard",path)
    h=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(h)
    return h


def read(h, record):
    return json.loads(h.exact(record).read_bytes())


def execute(h,q,rh,auth,ah):
    start=time.monotonic()
    need(q["schema"]=="bcsp-cpr-p1-rt205-continuation-v1" and q["status"]=="AWAITING_EXPLICIT_AUTHORIZATION"
         and q["execution_authorized"] is False and auth==dict(request_sha256=rh,explicit_user_authorization=True),
         "explicit continuation authorization")
    need(q["new_S_FC"]==q["new_forward"]==q["training"]==0,"continuation zero model calls")
    need(q["caps"]==dict(seconds=sum(CAPS),rss_bytes=8*2**30,output_bytes=8*2**30,start_disk_bytes=16*2**30),
         "continuation budget")
    original=read(h,q["original"])
    failed=read(h,q["failure_audit"])
    audit=read(h,q["post_audit_binding"])
    need(failed["status"]=="FORMAL_READONLY_FAILURE_FREEZE_PASS_FC_REUSABLE"
         and failed["request"]==q["original"]
         and not failed["return_completed"] and not failed["local_materialization_completed"]
         and not failed["transform_completed"] and failed["counts"]==dict(S_FC=205,S_native=0,training=0),
         "frozen S reuse")
    need(sum(CAPS)+q["prior_used_seconds"]<=original["budget"]["seconds"]
         and q["prior_used_seconds"]>=failed["local"]["wall_s"],"cumulative RT205 budget")
    archive=failed["remote"]["S_outputs.tar.gz"]
    need(archive==q["archive"],"frozen S archive")
    need(Path(sys.executable).resolve()==Path(q["python"]).resolve(strict=True),"local Python")
    need([r["name"] for r in q["phases"]]==list(NAMES)
         and [r["timeout_s"] for r in q["phases"]]==list(CAPS),"continuation stage sequence")
    out=h.fresh(q["output"])
    need(shutil.disk_usage(out.parent).free>=q["caps"]["start_disk_bytes"],"disk floor")
    for stage in q["phases"]:
        h.exact(stage["entry"])
        h.exact(stage["control"])
        target=Path(stage["receipt"])
        need(target.parent==out and not os.path.lexists(target),"fresh phase receipt")
    out.mkdir()
    h.exclusive_json(out/"attempt.json",dict(request_sha256=rh,authorization_sha256=ah,original_request_sha256=q["original"]["sha256"]))
    reused=out/"reused_remote_FC.json"
    h.exclusive_json(reused,dict(name="remote_fc",request_sha256=rh,
          original_request_sha256=q["original"]["sha256"],counts=failed["counts"],
          origin="REUSED_FORMALLY_AUDITED_ARCHIVE",remote_archive=archive))
    receipts=[dict(path=str(reused),bytes=reused.stat().st_size,sha256=file_sha(reused))]
    used=0
    try:
        for phase,counts in zip(q["phases"],COUNTS,strict=True):
            sec=min(phase["timeout_s"],h.remaining(start+sum(CAPS)))
            env=dict(name=phase["name"],request_sha256=rh,authorization_sha256=ah,phase_control=phase["control"],
                receipt_path=phase["receipt"],remaining_output_bytes=q["caps"]["output_bytes"]-2**20-archive["bytes"]-used,
                seconds=sec,prior_receipts=receipts)
            text=h.supervise([sys.executable,"-I","-B",phase["entry"]["path"]],sec,q["caps"]["rss_bytes"],
                            dict(os.environ,**h.THREAD_ENV),json.dumps(env))
            result=json.loads(text)
            need(result["status"]=="COMPLETE" and result["name"]==phase["name"] and result["counts"]==counts
                 and result["request_sha256"]==rh and result["receipt"]["path"]==phase["receipt"],"phase report")
            payload=read(h,result["receipt"])
            need(payload["name"]==phase["name"] and payload["request_sha256"]==rh and payload["counts"]==counts,
                 "phase receipt")
            need(type(payload["new_output_bytes"]) is int and payload["new_output_bytes"]>=0,"output account")
            used+=payload["new_output_bytes"]
            need(used+archive["bytes"]<=q["caps"]["output_bytes"]-2**20 and shutil.disk_usage(out.parent).free>=8*2**30,"disk budget")
            receipts.append(result["receipt"])
        final=payload["production"]
        need(final["counts"]==TOTAL and [r["case_id"] for r in final["cases"]]==audit["case_order"]
             and final["transform"]["path"]==audit["transform_path"],"final production scope")
        for row in final["cases"]:
            need([row[k]["path"] for k in ("visible","supervision","normalized")]
                 ==audit["case_paths"][row["case_id"]],"final output paths")
        h.remaining(start+sum(CAPS))
        h.exclusive_json(out/"completion.json",dict(final,status="COMPLETE_AWAITING_FREEZE",request_sha256=rh,
           original_request_sha256=q["original"]["sha256"],new_S_FC=0,new_forward=0,training=0,
           wall_s=time.monotonic()-start,local_output_bytes=used,phase_receipts=receipts))
    except BaseException as error:
        h.exclusive_json(out/"failure.json",dict(status="FAILED_STOP_NO_RETRY",request_sha256=rh,
              wall_s=time.monotonic()-start,completed=receipts,error=str(error)[-12000:]))
        raise


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    for k in ("request","request-sha256","authorization","authorization-sha256","helper","helper-sha256"):
        ap.add_argument("--"+k,required=True)
    a=ap.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode,"isolated CLI")
    hp=Path(a.helper)
    need(hp.resolve(strict=True)==hp and file_sha(hp)==a.helper_sha256,"helper identity")
    h=load_helper(hp)
    q=h.read_bound(a.request,a.request_sha256)
    need(h.exact(q["launcher"])==Path(__file__).resolve() and h.exact(q["helper"])==hp,"entry identity")
    auth=h.read_bound(a.authorization,a.authorization_sha256)
    execute(h,q,a.request_sha256,auth,a.authorization_sha256)


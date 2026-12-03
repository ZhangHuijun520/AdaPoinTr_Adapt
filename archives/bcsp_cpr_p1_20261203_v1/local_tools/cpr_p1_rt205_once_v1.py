"""One-use RT205 supervisor. Every phase entry and control is content-bound."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import sys
import time

PHASES = ("device_and_installation", "remote_fc", "return_S", "local_materialization", "transform")
COUNTS = dict(S_FC=205, S_native=0, reference_pairs=205, visible_cases=205,
              supervision_cases=205, normalized_cases=210, training=0)
EXPECTED = (
    {"installed_cache":205},
    {"S_FC":205,"S_native":0,"training":0},
    {"returned_S":205},
    {"reference_pairs":205,"visible_cases":205,"supervision_cases":205},
    {"normalized_cases":210},
)
MAX_SECONDS = 3611
MAX_RSS = 8*2**30
MAX_OUTPUT = 8*2**30
DISK = 16*2**30


def need(condition, message):
    if not condition:
        raise ValueError(message)


def load_helper(path):
    spec=importlib.util.spec_from_file_location("rt205_budget_guard",path)
    helper=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    return helper


def install_ready(h, q):
    installed=json.loads(h.exact(q["installation_audit"]).read_bytes())
    remote=json.loads(h.exact(q["remote_binding"]).read_bytes())
    need(installed["status"]=="RT205_FORMAL_READONLY_CACHE_INSTALLATION_PASS",
         "formal installation audit required")
    need(installed["device"]==remote["device"]==q["device"], "installation identity")
    need(installed["remote_binding_sha256"]==q["remote_binding"]["sha256"],
         "installed remote binding")
    need(installed["files"]==[r["cache"] for r in remote["rows"]] and len(installed["files"])==205,
         "205 installed file hashes")
    need(installed["remote_paths_absent"]==q["remote_fresh_paths"],"remote fresh targets")
    return installed


def phase_report(h, stdout, job, final_hash, expected):
    response=json.loads(stdout)
    need(response["name"]==job["name"] and response["request_sha256"]==final_hash
         and response["status"]=="COMPLETE" and response["counts"]==expected,
         "phase identity/count or status")
    receipt=h.exact(response["receipt"])
    need(str(receipt)==job["receipt"],"exact phase receipt path")
    payload=json.loads(receipt.read_bytes())
    need(payload["request_sha256"]==final_hash and payload["counts"]==expected and
         payload["name"]==job["name"],"phase receipt content")
    need(isinstance(payload["new_output_bytes"],int) and payload["new_output_bytes"]>=0,
         "phase output accounting")
    return response["receipt"],payload


def execute(q, final_hash, auth, auth_hash, h):
    import shutil
    start=time.monotonic()
    need(q["schema"]=="bcsp-cpr-p1-rt205-execution-v1" and
         q["status"]=="AWAITING_EXPLICIT_AUTHORIZATION" and q["execution_authorized"] is False,
         "sealed production request required")
    need(auth==dict(request_sha256=final_hash,explicit_user_authorization=True), "explicit authorization")
    need(q["counts"]==COUNTS and [r["name"] for r in q["phases"]]==list(PHASES),"fixed RT205 order")
    need(q["budget"]==dict(seconds=MAX_SECONDS,rss_bytes=MAX_RSS,output_bytes=MAX_OUTPUT,start_disk_bytes=DISK),
         "frozen total budget")
    need(Path(sys.executable).resolve()==Path(q["python"]).resolve(strict=True),"local Python")
    install_ready(h,q)
    h.exact(q["audit_binding"])
    out=h.fresh(q["output"])
    need(shutil.disk_usage(out.parent).free>=DISK,"disk start floor")
    for phase in q["phases"]:
        h.exact(phase["entry"])
        h.exact(phase["control"])
        rp=Path(phase["receipt"])
        need(rp.parent==out and not os.path.lexists(rp),"phase receipt target")
        need(isinstance(phase["timeout_s"],int) and 0<phase["timeout_s"]<=MAX_SECONDS,"phase wall cap")
    need(q["phases"][2]["timeout_s"]<=90 and q["phases"][4]["timeout_s"]<=85,"return and transform caps")
    out.mkdir()
    h.exclusive_json(out/"attempt.json",dict(request_sha256=final_hash,authorization_sha256=auth_hash))
    completed=[]
    used=0
    try:
        for job,expected in zip(q["phases"],EXPECTED,strict=True):
            left=h.remaining(start+MAX_SECONDS)
            reservation=MAX_OUTPUT-used-2**20
            need(reservation>0,"shared output budget")
            envelope=dict(name=job["name"],request_sha256=final_hash,authorization_sha256=auth_hash,
                phase_control=job["control"],receipt_path=job["receipt"],remaining_output_bytes=reservation,
                seconds=min(left,job["timeout_s"]),prior_receipts=completed)
            command=[sys.executable,"-I","-B",job["entry"]["path"]]
            stdout=h.supervise(command,envelope["seconds"],MAX_RSS,dict(os.environ,**h.THREAD_ENV),
                               json.dumps(envelope))
            receipt,payload=phase_report(h,stdout,job,final_hash,expected)
            used+=payload["new_output_bytes"]
            need(used<=MAX_OUTPUT-2**20 and shutil.disk_usage(out.parent).free>=8*2**30,"shared storage budget")
            completed.append(receipt)
        h.remaining(start+MAX_SECONDS)
        final=payload["production"]
        need(final["counts"]==COUNTS and len(final["cases"])==210,"complete RT210 result")
        audit=json.loads(h.exact(q["audit_binding"]).read_bytes())
        need([r["case_id"] for r in final["cases"]]==audit["case_order"],"RT210 result order")
        need(final["transform"]["path"]==audit["transform_path"],"transform path")
        for row in final["cases"]:
            need([row[k]["path"] for k in ("visible","supervision","normalized")]
                 ==audit["case_paths"][row["case_id"]],"exact RT210 artifact paths")
        h.exclusive_json(out/"completion.json",dict(final,status="COMPLETE_AWAITING_FREEZE",
            request_sha256=final_hash,phase_receipts=completed,wall_s=time.monotonic()-start,bytes=used))
    except BaseException as error:
        h.exclusive_json(out/"failure.json",dict(status="FAILED_STOP_NO_RETRY",
            request_sha256=final_hash,completed=completed,wall_s=time.monotonic()-start,error=str(error)[-12000:]))
        raise


def main():
    p=argparse.ArgumentParser()
    for key in ("request","request-sha256","authorization","authorization-sha256","helper","helper-sha256"):
        p.add_argument("--"+key,required=True)
    a=p.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode,"isolated CLI")
    import hashlib
    hp=Path(a.helper)
    need(hp.resolve(strict=True)==hp and hashlib.sha256(hp.read_bytes()).hexdigest()==a.helper_sha256,"guard hash")
    h=load_helper(hp)
    q=h.read_bound(a.request,a.request_sha256)
    need(h.exact(q["helper"])==hp and h.exact(q["launcher"])==Path(__file__).resolve(),"launcher code identity")
    auth=h.read_bound(a.authorization,a.authorization_sha256)
    execute(q,a.request_sha256,auth,a.authorization_sha256,h)


if __name__=="__main__":
    main()

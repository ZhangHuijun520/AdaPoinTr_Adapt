"""Read-only terminal observation for the single v2 admission attempt."""
import json
from pathlib import Path
import statistics
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"p0_cuda_preparation_v1"))
from readonly_probe import HOST,MARK,run_remote

REQUEST="PV1_CB_P0_CUDA_mrb8dn_request_v2.json"
DIGEST="35a88138ca1c0a88fc6671510b08332a22cf77ca55c2f44da3cbfcce489fc61c"


def main():
    q=json.loads((HERE/REQUEST).read_bytes())
    obj=run_remote(f"""
import hashlib,json,socket
from pathlib import Path
assert socket.gethostname()=={HOST!r}
p=Path({q['output']!r})
a=p/"attempt.json"; c=p/"completion.json"
out=dict(host=socket.gethostname(),attempt=a.is_file(),complete=c.is_file())
if a.is_file():
 b=a.read_bytes()
 out.update(attempt_data=json.loads(b),attempt_sha256=hashlib.sha256(b).hexdigest())
if c.is_file():
 b=c.read_bytes()
 out.update(terminal=json.loads(b),sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))
print({MARK!r}+json.dumps(out))
""",timeout=14)
    if obj["attempt"]:
        assert obj["attempt_data"]==dict(request_sha256=DIGEST,automatic_retry=False)
    if not obj["complete"]:
        print(json.dumps(obj))
        return
    status=obj["terminal"]
    assert status["request_sha256"]==DIGEST
    if status["status"]=="COMPLETE_PENDING_READONLY_AUDIT":
        assert status["error"] is None and status["counts"]==q["counts"]
        assert [(a["fold"],a["arm"]) for a in status["arms"]]==[(f,a) for f in ("C","D") for a in ("PCN8","Ada8-DN")]
    out=HERE/"transport_mrb8dn_v2/PV1_CB_P0_CUDA_mrb8dn_terminal_observation_v2.json"
    if not out.exists():
        with out.open("x",encoding="utf-8",newline="\n") as f:
            f.write(json.dumps(obj,indent=2)+"\n")
    print(json.dumps({k:status[k] for k in ("status","error","counts","wall_s")}|dict(
        terminal_sha256=obj["sha256"],arms=[dict(fold=a["fold"],arm=a["arm"],updates=len(a["steps"]),
          median_s=statistics.median(s["elapsed_s"] for s in a["steps"]) if a["steps"] else None,
          allocated=max(s["memory"]["allocated"] for s in a["steps"]) if a["steps"] else None,
          min_free=min(s["memory"]["free"] for s in a["steps"]) if a["steps"] else None)
          for a in status["arms"]])))


if __name__=="__main__":
    main()

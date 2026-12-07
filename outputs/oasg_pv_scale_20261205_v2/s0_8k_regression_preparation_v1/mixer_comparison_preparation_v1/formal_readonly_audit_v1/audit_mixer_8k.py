"""Check frozen counts and recalculate hot resource statistics from raw rows."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parent
transport = root.parent / "transport_v1"
load = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
remote = load(root / "remote_sha256.json")
cfile = root / "completion.json"
qfile = transport / "s0_mixer_8k_request_v1.json"
c,q = load(cfile),load(qfile)
assert sha(cfile)==remote[cfile.name]
assert sha(qfile)==remote[qfile.name]==c["request_sha256"]
for p,d in q["payload"].items():
    assert sha(transport/p)==remote[p]==d
assert c["error"] is None and c["status"]=="COMPLETE_PENDING_READONLY_AUDIT" and c["optimizer_steps"]==0
assert c["arms"]["M"]["shared_state"]==c["arms"]["T"]["shared_state"]
for arm in ("M","T"):
    a=c["arms"][arm]
    lengths=a["mixer_call_lengths"]
    assert lengths.count(256)==(28 if arm=="M" else 14) and lengths.count(512)==8
    assert len(lengths)==(36 if arm=="M" else 22)
    assert 0<a["mixer_parameters"]<=a["total_parameters"]
    assert 0<a["active_parameters"]<=a["total_parameters"]
expected=[]
for phase,n,w,k in q["schedule"]:
    for i in range(n):
        for arm in ("MT" if i%2==0 else "TM"):
            expected.extend((phase,i,arm,j,j>=w) for j in range(w+k))
rows=c["rows"]
assert [(r["phase"],r["session"],r["arm"],r["iter"],r["measured"]) for r in rows]==expected
assert len(rows)==700 and sum(r["measured"] for r in rows)==440
for r in rows:
    assert math.isfinite(r["host_sync_ms"]) and r["host_sync_ms"]>0
    assert 0<r["allocated_mib"]<=r["reserved_mib"]<=q["limits"]["reserved_mib"]


def summary(records):
    t=np.asarray([r["host_sync_ms"] for r in records])
    return dict(n=len(t),p50_ms=float(np.quantile(t,.5)),p95_ms=float(np.quantile(t,.95)),
                peak_allocated_mib=max(r["allocated_mib"] for r in records),
                peak_reserved_mib=max(r["reserved_mib"] for r in records))


def ratios(m,t):
    return {name:m[name]/t[name] for name in m if name!="n"}


stats={}
for phase,n,_,_ in q["schedule"]:
    phase_rows=[r for r in rows if r["phase"]==phase and r["measured"]]
    pooled={a:summary([r for r in phase_rows if r["arm"]==a]) for a in ("M","T")}
    session=[{a:summary([r for r in phase_rows if r["arm"]==a and r["session"]==i])
              for a in ("M","T")} for i in range(n)]
    stats[phase]={"pooled":pooled,"ratio_m_over_t":ratios(pooled["M"],pooled["T"]),
                  "sessions":[dict(**s,ratio_m_over_t=ratios(s["M"],s["T"])) for s in session]}
net=stats["NET"]
r=net["ratio_m_over_t"]
direction={k:all(x["ratio_m_over_t"][k]<1 for x in net["sessions"])
           for k in ("p50_ms","peak_allocated_mib")}
latency=r["p50_ms"]<=.85 and r["peak_allocated_mib"]<=1.10 and direction["p50_ms"]
memory=r["peak_allocated_mib"]<=.80 and r["p50_ms"]<=1.10 and direction["peak_allocated_mib"]
protection=r["p95_ms"]<=1.10 and r["peak_reserved_mib"]<=1.10
active_m,active_t=(c["arms"][a]["active_parameters"] for a in ("M","T"))
out=dict(status="PASS_READONLY_RECOMPUTE",hashes=remote,rows=len(rows),measured=440,optimizer_steps=0,
         statistics=stats,arms=c["arms"],active_difference_over_t=(active_m-active_t)/active_t,
         net_gate=dict(latency_primary=latency,memory_primary=memory,p95_and_reserved_protection=protection,
                       all_sessions_m_better=direction,R_GAIN=(latency or memory) and protection),
         evidence_limits=["MiB values recorded as floor integers", "process-external peak not recorded per iteration",
                          "topology and dispatch evidence is recorded by the worker", "one resolution, hot measurements"])
with (root/"formal_audit_receipt_v1.json").open("x",encoding="utf-8") as f:
    json.dump(out,f,indent=2,allow_nan=False)
    f.write("\n")
print(json.dumps(out,allow_nan=False))

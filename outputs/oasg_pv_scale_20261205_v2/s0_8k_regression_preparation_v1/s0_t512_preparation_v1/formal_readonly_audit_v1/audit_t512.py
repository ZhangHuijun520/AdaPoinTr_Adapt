"""Independent statistics and original R-GAIN checks for the frozen T512 rows."""
import hashlib
import json
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parent
transport = root.parent / "transport_v1"
load = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
remote = load(root / "remote_sha256.json")
qfile=transport/"s0_t512_request.json"
cfile=root/"completion.json"
q,c=load(qfile),load(cfile)
assert sha(qfile)==remote[qfile.name]==c["request_sha256"]
assert sha(cfile)==remote[cfile.name]
for name,digest in q["payload"].items():
    assert sha(transport/name)==remote[name]==digest
assert c["status"]=="COMPLETE_PENDING_READONLY_AUDIT" and c["error"] is None and c["optimizer_steps"]==0
assert len(q["cases"])==3
expected=[]
for phase,n,t in q["schedule"]:
    for i,cid in enumerate(q["cases"]):
        for arm in ("MT" if i%2==0 else "TM"):
            expected.extend((phase,n,t,i,cid,arm,j,j>=20) for j in range(50))
fields=("phase","input_rows","tokens","session","case","arm","iteration","measured")
rows=c["rows"]
assert [tuple(r[k] for k in fields) for r in rows]==expected
assert len(rows)==q["counts"]["session_iterations"]==1500
assert sum(r["measured"] for r in rows)==q["counts"]["measured_iterations"]==900
for r in rows:
    assert np.isfinite(r["host_sync_ms"]) and r["host_sync_ms"]>0
    assert 0<r["peak_allocated_bytes"]<=r["peak_reserved_bytes"]<=q["limits"]["reserved_mib"]*2**20
assert len(c["topology"])==q["counts"]["topology_forwards"]==18
prof=[]; pairs={}
for r in c["topology"]:
    assert r["phase"]=="NET" and r["case"]==q["cases"][r["session"]]
    n,t=r["input_rows"],r["tokens"]
    assert ["NET",n,t] in q["schedule"]
    assert r["fps"]==[[n,2*t],[2*t,t],[n,t//2]] and r["dense_rows"]==32*t
    arm=r["arm"]
    repeat=2 if arm=="M" else 1
    assert r["mixer_call_lengths"]==[t]*6*repeat+([t]*repeat+[2*t])*8
    pair=pairs.setdefault((n,t,r["session"]),{})
    assert arm not in pair
    pair[arm]=r["shared_state"]
    if "sdpa_dispatch_ops" in r:
        assert arm=="T" and r["session"]==0
        assert "aten::scaled_dot_product_attention" in r["sdpa_dispatch_ops"]
        prof.append(dict(input_rows=n,tokens=t,ops=r["sdpa_dispatch_ops"]))
assert len(pairs)==9 and all(p["M"]==p["T"] for p in pairs.values())
assert len({p["M"] for p in pairs.values()})==1
assert len(prof)==q["counts"]["dispatch_probe_forwards"]==3


def summarize(rs):
    t=np.asarray([r["host_sync_ms"] for r in rs])
    return dict(n=len(rs),p50_ms=float(np.quantile(t,.50)),p95_ms=float(np.quantile(t,.95)),
                peak_allocated_mib=max(r["peak_allocated_bytes"] for r in rs)/2**20,
                peak_reserved_mib=max(r["peak_reserved_bytes"] for r in rs)/2**20)


def ratio(a,b):
    return {k:a[k]/b[k] for k in a if k!="n"}


def gate(x):
    r=x["m_over_t"]
    by=x["sessions"]
    stable={k:all(s["m_over_t"][k]<1 for s in by) for k in ("p50_ms","peak_allocated_mib")}
    secondary=r["p95_ms"]<=1.10 and r["peak_reserved_mib"]<=1.10
    latency=r["p50_ms"]<=.85 and r["peak_allocated_mib"]<=1.10 and stable["p50_ms"]
    memory=r["peak_allocated_mib"]<=.80 and r["p50_ms"]<=1.10 and stable["peak_allocated_mib"]
    return dict(all_sessions_m_better=stable,latency_path=latency,memory_path=memory,
                p95_reserved_protection=secondary,R_GAIN=secondary and (latency or memory))


stats={}
for phase,n,t in q["schedule"]:
    group=[r for r in rows if (r["phase"],r["input_rows"],r["tokens"])==(phase,n,t) and r["measured"]]
    pooled={a:summarize([r for r in group if r["arm"]==a]) for a in ("M","T")}
    sessions=[]
    for i in range(3):
        s={a:summarize([r for r in group if r["arm"]==a and r["session"]==i]) for a in ("M","T")}
        sessions.append(dict(**s,m_over_t=ratio(s["M"],s["T"])))
    x=dict(pooled=pooled,m_over_t=ratio(pooled["M"],pooled["T"]),sessions=sessions)
    if phase=="NET":
        x["gate"]=gate(x)
    stats[f"{phase}_{n}_{t}"]=x


def change(a,b):
    """Growth b/a for each arm, then M growth / T growth."""
    aa,bb=(stats[k]["pooled"] for k in (a,b))
    by={k:ratio(bb[k],aa[k]) for k in ("M","T")}
    return dict(baseline=a,larger=b,**by,relative_growth_m_over_t=ratio(by["M"],by["T"]))


changes=dict(joint_scale=change("NET_8192_256","NET_16384_512"),
             fixed_input=change("NET_16384_256","NET_16384_512"),
             fixed_tokens=change("NET_8192_256","NET_16384_256"),
             mixer=change("MIX_0_256","MIX_0_512"))
for k in ("joint_scale","fixed_input"):
    item=changes[k]
    thresholds={metric:v<=.85 for metric,v in item["relative_growth_m_over_t"].items()}
    item["individual_growth_le_085"]=thresholds
    item["eligible_resource_growth_claim"]=bool(
        stats[item["larger"]]["gate"]["R_GAIN"]
        and (thresholds["p50_ms"] or thresholds["peak_allocated_mib"]))
receipt=dict(status="PASS_READONLY_RECOMPUTE",hashes=remote,rows=1500,measured=900,topology=18,optimizer_steps=0,
             statistics=stats,growth=changes,sdpa=prof,
             limitations=["FP32 batch 1 hot inference only","PyTorch allocator peaks; external device peak not saved",
                          "8K and 16K inputs are frozen historical inputs; 16K/T256 controls the input",
                          "unchanged 32 children per parent: fixed-input change includes dense-output doubling"])
with (root/"formal_audit_receipt_v1.json").open("x",encoding="utf-8") as f:
    json.dump(receipt,f,indent=2,allow_nan=False)
    f.write("\n")
print(json.dumps(dict(stats={k:{a:v[a] for a in v if a!="sessions"} for k,v in stats.items()},
                      changes=changes,sdpa=prof)))

"""Read-only CA50 probe audit with independent policy, graph and capacity checks."""
from collections import Counter
import io
import json
import os
from pathlib import Path
import sys
import time

import numpy as np
import numpy.testing

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_cpr_ds_b_train052_v1 import arrays, record, recount, verify
from cpr_ds_b_case_v1 import guard


def gd51(a, r, b, f):
    mask = np.zeros(len(a), bool)
    mask[f] = True
    eligible = f[(r[f] >= r.dtype.type(.70)) & (b[f] <= b.dtype.type(.20))]
    available = np.flatnonzero(~mask & (r <= r.dtype.type(.05)))
    delete = sorted(eligible, key=lambda j: (-a[j], -r[j], b[j], j))
    insert = sorted(available, key=lambda j: (a[j], r[j], j))
    pairs = []
    for j,k in zip(delete[:409], insert[:409]):
        if not a[j] > a[k]:
            break
        pairs.append((j,k))
    t,l = np.asarray(pairs, dtype=np.int64).reshape(-1,2).T
    return eligible,t,l


def check_capacity(a, eligible, t, l, p):
    if not len(t):
        assert not (p["alternatives"].size or p["replaceable"].size or p["m_capacity"].item())
        return
    thresholds = np.unique(a[l])
    demand = (a[l,None] >= thresholds).sum(axis=0)
    supply = (a[t,None] > thresholds).sum(axis=0)
    assert np.all(supply >= demand)
    # Only saturated thresholds can be violated by removing one deletion ID.
    tight = thresholds[supply == demand]
    obligations = np.asarray([max(tight[tight < a[j]], default=-np.inf) for j in t])
    other = np.setdiff1d(eligible, t)
    allow = other[a[other] > obligations.min()]
    replace = t[np.max(a[other], initial=-np.inf) > obligations]
    np.testing.assert_array_equal(allow,p["alternatives"])
    np.testing.assert_array_equal(replace,p["replaceable"])
    assert p["m_capacity"].item() == np.count_nonzero(a[eligible] > thresholds[0])


def check_case(row, atom, note):
    cid = row["case_id"]
    visible, scores = (arrays(verify(row[key])) for key in ("visible","scores"))
    p = arrays(verify(atom))
    u,f = visible["world"],visible["F"]
    assert p["case_id"].item()==cid and u.shape==(16384,3) and u.dtype==np.float64
    assert f.shape==(8192,) and np.all(np.diff(f)>0)
    for key in ("u","f"):
        np.testing.assert_array_equal(p[key],u if key=="u" else f)
    np.testing.assert_array_equal(scores["candidate_id"],np.arange(16384))
    np.testing.assert_array_equal(scores["F"],f)
    a,r,b = (scores[key][1] for key in ("a_hat","p_r","p_b"))
    eligible,t,l = gd51(a,r,b,f)
    k = len(t)
    assert k==p["k"].item()==scores["k"][51]==note["k"]
    for key,expected in (("eligible",eligible),("t",t),("l",l)):
        np.testing.assert_array_equal(p[key],expected)
    np.testing.assert_array_equal(scores["T"][51],np.pad(t,(0,409-k),constant_values=-1))
    np.testing.assert_array_equal(scores["L"][51],np.pad(l,(0,409-k),constant_values=-1))
    check_capacity(a,eligible,t,l,p)
    assert len(p["alternatives"])==note["alternative_ids"]
    states = sorted({0,k//2,max(0,k-1)})
    assert len(states)==note["probe_states"]
    np.testing.assert_array_equal(p["states"],states)
    expected_ids = [eligible[~np.isin(eligible,t[:step])] for step in states]
    offsets = np.r_[0,np.cumsum([len(ids) for ids in expected_ids])]
    np.testing.assert_array_equal(p["offsets"],offsets)
    np.testing.assert_array_equal(p["ids"],np.concatenate(expected_ids))
    np.testing.assert_array_equal(p["b"],b[p["ids"]])
    for i,step in enumerate(states):
        ids = expected_ids[i]
        expected = a[ids] > a[l[step:]].min() if step<k else np.zeros(len(ids),bool)
        np.testing.assert_array_equal(p["pairable"][offsets[i]:offsets[i+1]],expected)

    voxels = [tuple(x) for x in np.floor(u)]
    occupancy = Counter(voxels)
    weight = np.asarray([int((2**24)*float(score)/occupancy[v]+.5)
                         for score,v in zip(b,voxels,strict=True)],dtype=np.int64)
    for col,radius in enumerate((2.,3.)):
        initial = None
        for idx,step in enumerate([*states,k]):
            mask = ~np.isin(f,t[:step])
            count,sole = recount(u,u[f],radius,mask)
            covered = int(weight[count>0].sum())
            if idx==len(states):
                assert p["final_lost"][col]==p["z"][col]-covered
                continue
            cost = np.zeros(len(f),dtype=np.int64)
            single = count==1
            np.add.at(cost,sole[single],weight[single])
            if idx==0:
                initial = cost.copy()
                assert covered == p["z"][col] > 0
            selection = np.searchsorted(f,expected_ids[idx])
            sl = slice(offsets[idx],offsets[idx+1])
            assert p["lost"][idx,col]==p["z"][col]-covered
            np.testing.assert_array_equal(p["initial"][sl,col],initial[selection])
            np.testing.assert_array_equal(p["dynamic"][sl,col],cost[selection])
    return dict(case_id=cid,source_id=row["source_id"],k=k,states=len(states),
                alternative_ids=len(p["alternatives"]),replaceable_ids=len(p["replaceable"]),
                individually_pairable_count=int(p["m_capacity"]))


def main(rpath,receipt):
    began = time.monotonic()
    q = json.loads(rpath.read_bytes())
    r = record(rpath)
    assert r["sha256"]=="a9658db1a9dece59303c6669da51e240a5f0e4057c8104fd3c34b31795d7c050"
    out = Path(q["output"])
    completion = out/"completion.json"
    attempt = out/"attempt.json"
    auth = rpath.with_name("DS_B_CA50_visible_probe_user_authorization_v1.json")
    assert receipt.parent==rpath.parent and not os.path.lexists(receipt)
    done = json.loads(completion.read_bytes())
    historical = next(asset for asset in q["assets"]
                      if Path(asset["path"]).name=="CPR_P1_CA50_visible_formal_post_execution_freeze_audit_v1.json")
    h = json.loads(verify(historical).read_bytes())
    assert h["case_count"]==50 and h["source_count"]==10 and h["all_policy_records_match"]
    assert json.loads(auth.read_bytes())==dict(request_sha256=r["sha256"],authorize_once=True)
    assert done["status"]=="COMPLETE_AWAITING_VISIBLE_FREEZE_AUDIT" and done["request_sha256"]==r["sha256"]
    assert 0<done["wall_s"]<=q["limits"]["seconds"] and done["scope"]==q["scope"]
    assert all(done["scope"][key]==0 for key in
               ("gd_calls","donor_forward","fc","training_steps","label_reads","final_selections"))
    assert json.loads(attempt.read_bytes())==dict(request_sha256=r["sha256"],order=q["order"])
    assert len(q["cases"])==len(h["case_audit"])==len(done["reports"])==50
    assert [x["case_id"] for x in q["cases"]]==q["order"]==[x["case_id"] for x in done["reports"]]
    assert len(set(q["order"]))==50
    expected_names = {"attempt.json","completion.json"}
    exact = [rpath,completion,attempt,auth,Path(historical["path"])]
    for row,prior,run in zip(q["cases"],h["case_audit"],done["reports"],strict=True):
        cid = row["case_id"]
        assert (cid,row["source_id"])==(prior["case_id"],prior["source_id"])
        assert all(row[key]==prior["artifacts"][key] for key in ("visible","scores"))
        assert Path(run["artifact"]["path"]) == out/(cid+"_probe.npz")
        paths = [out/(cid+s) for s in ("_probe.npz",".stdout",".stderr")]
        expected_names.update(p.name for p in paths)
        exact.extend([*paths,*(Path(row[k]["path"]) for k in ("visible","scores"))])
    actual = list(out.iterdir())
    assert {p.name for p in actual}==expected_names and all(p.is_file() for p in actual)
    num_bytes = sum(p.stat().st_size for p in actual)
    assert num_bytes<=q["limits"]["output_bytes"]
    # Initialize NumPy's archive reader before enforcing exact file access.
    warm = io.BytesIO()
    np.savez(warm, test=np.arange(1))
    warm.seek(0)
    with np.load(warm, allow_pickle=False) as pack:
        assert pack["test"].item() == 0
    point = np.zeros((1,3))
    count,sole = recount(point,point,2.,np.array([True]))
    np.testing.assert_array_equal(count,[1])
    np.testing.assert_array_equal(sole,[0])
    guard(exact,receipt)
    checks,items = [],[]
    for row,run in zip(q["cases"],done["reports"],strict=True):
        cid = row["case_id"]
        log = json.loads((out/(cid+".stdout")).read_bytes())
        assert log=={k:v for k,v in run.items() if k!="sampled_peak_rss_bytes"}
        assert (out/(cid+".stderr")).stat().st_size==0
        assert 0<run["sampled_peak_rss_bytes"]<=q["limits"]["rss_bytes"]
        checks.append(check_case(row,run["artifact"],log))
        items.append(run["artifact"])
    groups = Counter(x["source_id"] for x in checks)
    assert len(groups)==10 and set(groups.values())=={5}
    states = sum(x["states"] for x in checks)
    assert states==done["probe_states"]<=150
    summary = dict(status="FORMAL_READONLY_CA50_VISIBLE_FREEZE_PASS",request=r,
                   authorization=record(auth),attempt=record(attempt),completion=record(completion),
                   artifacts=items,case_order=q["order"],checks=checks,independent_inputs_rehashed=100,
                   counts=dict(cases=50,sources=10,states=states,visible_artifacts=50,label_reads=0,
                               gd_calls=0,training_steps=0),
                   capacity=dict(nonzero_k=sum(x["k"]>0 for x in checks),
                                 cases_with_alternatives=sum(x["alternative_ids"]>0 for x in checks),
                                 sources_with_alternatives=len({x["source_id"] for x in checks
                                                               if x["alternative_ids"]>0})),
                   resource=dict(run_wall_s=done["wall_s"],audit_wall_s=time.monotonic()-began,
                                 output_bytes=num_bytes,peak_sampled_rss=max(
                                     x["sampled_peak_rss_bytes"] for x in done["reports"])),
                   next_gate="separate CA label authorization for evaluation only")
    raw = (json.dumps(summary,indent=2,allow_nan=False)+"\n").encode()
    with receipt.open("xb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    assert receipt.read_bytes()==raw
    print(summary["status"],summary["counts"],summary["capacity"],summary["resource"])


if __name__=="__main__":
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    main(*(Path(x).resolve() for x in sys.argv[1:]))

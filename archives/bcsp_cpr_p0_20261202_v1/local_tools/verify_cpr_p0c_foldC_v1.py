"""Artificial regression for the C-fold O1/F production scoring and ledger paths."""
from pathlib import Path
import copy
import json
import os
import shutil
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import audit_cpr_p0b_readonly_v1 as independent
import audit_cpr_p0c_case_v1 as audit_case
import audit_cpr_p0c_foldC_v1 as audit_full
import cpr_p0_core_v1 as core
import cpr_p0_foldC_case_v1 as adapter
import cpr_p0c_foldC_once_v1 as launcher
import cpr_p0_pilot_v2 as pilot
from verify_cpr_p0_cpu_v2 import fixture


def verify(out):
    out.mkdir()
    test_assets=out/"fixtures"
    test_assets.mkdir()
    q=fixture(test_assets)
    b=json.loads(Path(q["p0a"]["path"]).read_bytes())["folds"]["C"]
    item=b["cases"][0]
    item["case"].update(fold="C",source_id="fixture-source-00")
    binding=dict(item,assets=b["assets"],archive=b["assets"]["archive"],score_outputs=b["score_outputs"])
    exact_case=out/"adapter_case"
    exact_case.mkdir()
    adapter.score_case(pilot,core,binding,launcher.PILOT_ID,exact_case)
    result_path=exact_case/"case_result.json"
    r=launcher.load(result_path)
    assert r["full_cpu_scores"]==5 and set(r["results"])==set(launcher.ARMS)
    assert set(r["traces"])=={"O1"} and r["transfers"]["O1"]["2.0"]["J"]["Gain"]>0
    checked=audit_case.audit_case(independent,"C",b,launcher.PILOT_ID,exact_case,
        dict(result_sha256=launcher.record(result_path)["sha256"],seconds=r["seconds"]))
    assert checked["scores"]==5 and checked["accepted_swaps"]["O1"]>0

    sources=[f"fixture-source-{i:02d}" for i in range(21)]
    ids=[launcher.PILOT_ID]+[f"fixture-{i:03d}" for i in range(1,105)]
    cases=[dict(case=dict(case_id=cid,source_id=sources[i//5])) for i,cid in enumerate(ids)]
    draws=np.random.Generator(np.random.PCG64(2026112811)).integers(0,21,size=(2000,21),dtype=np.int64)
    reuse=out/"reused_result.json"
    launcher.save(reuse,dict(r,full_cpu_scores=11))
    calls=[]
    fake_root=out/"artificial_fold"
    fake_root.mkdir()
    def stub(_pilot,_core,_bind,cid,folder):
        calls.append(cid)
        shutil.copyfile(exact_case/"arrays.npz",folder/"arrays.npz")
        row=copy.deepcopy(r)
        row["case_id"]=cid
        # Deliberately vary one endpoint across sources, with a source tie.
        row["results"]["O1"]["dense"]["J_Cover_at_2"]=.3+(len(calls)//5)/100
        row["results"]["N"]["dense"]["J_Cover_at_2"]=.4
        launcher.save(folder/"case_result.json",row)

    q.update(case_ids=ids,source_ids=sources,pilot_case=dict(result=launcher.record(reuse),
                   arrays=launcher.record(exact_case/"arrays.npz")))
    chosen=dict(pilot_entry={},core={},case_entry={})
    q.update(chosen)
    with patch.object(launcher,"checked_inputs",return_value=(b,cases,draws)), patch.object(
            launcher,"module",side_effect=[pilot,core,SimpleNamespace(score_case=stub)]):
        launcher.worker(q,fake_root)
    assert calls==ids[1:]
    rows=[json.loads(l) for l in (fake_root/"case_ledger.jsonl").read_bytes().splitlines()]
    assert sum(r["reused_pilot"] for r in rows)==1 and rows[0]["result"]==q["pilot_case"]["result"]
    assert len(rows)==105 and launcher.load(fake_root/"completion.json")["new_CPU_scores"]==520
    summary=launcher.load(fake_root/"fold_summary.json")
    audit_full.verify_aggregate(rows,sources,draws,summary,independent.same)
    dup=copy.deepcopy(rows);dup[-1]["case_id"]=dup[-2]["case_id"]
    try:
        launcher.aggregate(dup,ids,sources,draws)
    except ValueError as e:
        assert "105 unique" in str(e)
    else:
        raise AssertionError("duplicate accepted")
    corrupted=copy.deepcopy(summary);corrupted["paired"]["O1_minus_N"]["J_Cover_at_2"]["mean"]+=1
    try:
        audit_full.verify_aggregate(rows,sources,draws,corrupted,independent.same)
    except ValueError:
        pass
    else:
        raise AssertionError("summary tamper accepted")
    uri=str(HERE/"cpr_p0c_foldC_once_v1.py")
    req=out/"wrong_request.json"
    launcher.save(req,{"bad":"fixture"})
    proc=subprocess.run([sys.executable,"-I","-B",uri,"--request",str(req),"--request-sha256","0"*64,
         "--authorization",str(req),"--authorization-sha256","0"*64],capture_output=True,timeout=20)
    assert proc.returncode!=0 and b"request SHA256" in proc.stderr
    (out/"wrong_hash_error.log").write_bytes(proc.stderr)

    # Actual foreman polling logic with a synthetic process and an expired compute allowance.
    resource_probe=out/"resource_probe"
    resource_probe.mkdir()
    probe=SimpleNamespace(poll=lambda:None,pid=os.getpid())
    try:
        launcher.resource_guard(probe,resource_probe,{"limits":dict(rss_bytes=2**30,output_bytes=2**30,audit_reserve_seconds=0)},
                                -1,pilot.datetime.now().astimezone())
    except ValueError as e:
        assert "audit reserve limit" in str(e)
    else:
        raise AssertionError("resource timeout accepted")
    receipt=dict(status="PASS_CPR_P0C_FOLD_C_CPU_CONTRACTS",real_case_geometry_calls=0,model_calls=0,
        checks=["five-arm real adapter on artificial coordinates", "independent endpoint and chosen-ID audit",
                "105 artificial ledger identities and 21 source buckets", "exact one pilot reuse and 104 worker dispatches",
                "six paired score summaries, transfer stats and capacity bound",
                "duplicate and aggregate tampering rejected", "isolated CLI rejects invalid hash", "resource past cap rejected"],
        sources={n:launcher.record(HERE/n) for n in (
          "cpr_p0c_foldC_once_v1.py","cpr_p0_foldC_case_v1.py","audit_cpr_p0c_foldC_v1.py",
          "audit_cpr_p0c_case_v1.py","audit_cpr_p0b_readonly_v1.py","cpr_p0_core_v1.py",
          "cpr_p0_pilot_v2.py","verify_cpr_p0c_foldC_v1.py","verify_cpr_p0_cpu_v2.py")})
    launcher.save(out/"CPU_contract_receipt_v1.json",receipt)
    print(receipt["status"],flush=True)


if __name__=="__main__":
    verify(Path(sys.argv[1]).resolve())


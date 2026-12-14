"""Recompute the formal E2E-WARM metrics from independently acquired raw records."""
from collections import Counter, defaultdict
import math

import audit_a3r_cost_calibration_v2 as calibration_audit
import freeze_a3r_construct_v2 as frozen
import run_a3r_construct_once_v2 as common
import run_a3r_e2e_warm_once as e2e


HERE=frozen.HERE
TRANSPORT=HERE/"e2e_warm_transport_1l68oj_v1"
AUDIT=TRANSPORT/"e2e_warm_formal_readonly_audit_v1"
MIB=1<<20


def json_lines(path):
    import json

    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def statistics(rows, samples):
    out=dict(measured=len(rows),temperature_c_max=max(int(x["temperature_c"]) for x in samples))
    for key in ("wall_ms",):
        values=[r[key] for r in rows]
        quantile=calibration_audit.quantile
        out[key]=dict(p50=quantile(values,.5),p95=quantile(values,.95),
                      iqr=quantile(values,.75)-quantile(values,.25),maximum=max(values))
    out["memory"]={k:max(r[k] for r in rows) for k in (
        "peak_allocated","peak_reserved","added_allocated","added_reserved")}
    out["memory"]["sampled_device_used_peak_mib"]=max(x["used_mib"] for x in samples)
    out["memory"]["minimum_device_free_endpoint_mib"]=min(
        min(r[k] for k in ("device_free_before","device_free_after")) for r in rows)/MIB
    out["device_samples"]=len(samples)
    return out


def inspect_unit(q, idx, inventory, root, digest, samples, completed, total):
    tag=f"{idx:02d}"
    fold,session,arm=e2e.JOBS[idx]
    assert inventory["control"][tag+"_attempt.json"]==dict(job=[fold,session,arm])
    assert inventory["control"][tag+".stdout"]==[dict(index=idx,CUBLAS_WORKSPACE_CONFIG=":4096:8")]
    assert inventory["control"][tag+".stderr"]==dict(traceback=False)
    record=frozen.read(root/(tag+"_result.json"))
    assert record==completed and record["request_sha256"]==digest
    assert (record["fold"],record["session"],record["arm"])==(fold,session,arm)
    assert record["cublas_workspace_config"]==":4096:8" and record["rng_preserved"] is True
    assert record["state_before"]==record["state_after"]==calibration_audit.expected_state(q,fold,arm)
    assert 0<record["host_rss_bytes"]<=q["limits"]["ram_bytes"]
    assert 0<record["setup_seconds"]<record["total_seconds"]<=q["limits"]["unit_seconds"]
    path=root/(tag+"_calls.jsonl")
    assert common.sha(path)==record["ledger_sha256"]
    journal=json_lines(path)
    assert len(journal)==240
    windows=record["case_windows"]
    assert [x["case"] for x in windows]==list(e2e.CASES)
    by_case=defaultdict(list); warmups=0; fps=0; previous_end=0
    for index,(submit,row) in enumerate(zip(journal[::2],journal[1::2],strict=True)):
        case=e2e.CASES[index//40]; repeat=index%40
        call=dict(case=case,repeat=repeat,warmup=repeat<10)
        assert submit==dict(kind="submitted",**call)
        assert row["kind"]=="complete" and all(row[k]==v for k,v in call.items())
        window=windows[index//40]
        first,last=row["start_ns"],row["end_ns"]
        assert previous_end<=first and window["start_ns"]<=first<last<=window["end_ns"]
        previous_end=last
        assert math.isclose(row["wall_ms"],(last-first)/1e6,rel_tol=1e-12)
        assert row["event_ms"] is None
        assert row["output_shapes"]==[[1,128 if arm=="S8" else 256,3],[1,8192,3]]
        assert row["post_fps"]==int(arm=="S8")
        assert 0<=row["allocated"]<=row["reserved"] and 0<=row["peak_allocated"]<=row["peak_reserved"]<=total*.9
        for k in ("allocated","reserved"):
            assert row["added_"+k]==row["peak_"+k]-row[k] and row["added_"+k]>=0
        assert all(max(2<<30,(total+9)//10)<=row[k]<=total for k in ("device_free_before","device_free_after"))
        warmups+=row["warmup"]; fps+=row["post_fps"]
        by_case[case].append(row)
    assert all(windows[i]["end_ns"]<=windows[i+1]["start_ns"] for i in range(2))
    counts=dict(forward=len(journal)//2,warmup=warmups,measured=len(journal)//2-warmups,post_fps=fps,backward=0,optimizer_step=0)
    assert record["counts"]==counts and (counts["forward"],warmups,counts["measured"])==(120,30,90)
    cells=[]
    for window in windows:
        rows=by_case[window["case"]]
        measured=[r for r in rows if not r["warmup"]]
        all_samples=[x for x in samples if window["start_ns"]<=x["start_ns"]<=x["end_ns"]<=window["end_ns"]]
        sampled=[x for x in all_samples if measured[0]["start_ns"]<=x["start_ns"]<=x["end_ns"]<=measured[-1]["end_ns"]]
        assert len(rows)==40 and len(measured)==30 and all_samples and sampled
        cell=dict(fold=fold,session=session,arm=arm,case=window["case"],timing=statistics(measured,sampled),
                  whole_cell_sampled_peak_mib=max(x["used_mib"] for x in all_samples),whole_cell_device_samples=len(all_samples))
        cells.append((cell,measured,sampled))
    return counts,cells,record


def audit():
    path=HERE/e2e.REQUEST; q=frozen.read(path); sha=common.sha(path)
    assert sha=="0cb52fcfcf2bb455fe5b25df5832fc59b4e1dde067dceeb3d47ed8ffee306559"
    assert e2e.read_request(path.resolve(),sha)==q and len(q["schedule"])==48
    matrix_path=HERE/"A3R_inference_matrix_v1.json"
    assert common.sha(matrix_path)==q["provenance"]["original_matrix"]["sha256"]
    assert [v for v in frozen.read(matrix_path)["scope"] if v["path"]=="E2E-WARM"]==q["schedule"]
    prior_path=TRANSPORT/"e2e_warm_completion_readback_v1.json"; prior=frozen.read(prior_path)
    launch_path=TRANSPORT/"e2e_warm_launch_receipt_v1.json"; launch=frozen.read(launch_path)
    assert prior["status"]=="COMPLETE_PENDING_FORMAL_AUDIT" and prior["client_exit"]==0
    assert launch["request_sha256"]==sha and launch["confirmed_same_gpu_window_seconds"]>=600
    assert launch["site"]["gpu"][:3]==q["gpu"]
    total=int(launch["site"]["gpu"][4])*MIB
    inventory_path=AUDIT/"server_inventory_readonly_v1.json"
    inventory=frozen.read(inventory_path)
    assert (inventory["host"],inventory["device"])==(q["host"],q["mount_dev"])
    root=AUDIT/"raw"
    tags=[f"{i:02d}" for i in range(16)]
    needed={"attempt.json","completion.json","device_samples.jsonl"}|{t+s for t in tags for s in ("_calls.jsonl","_result.json")}
    assert {p.name for p in root.iterdir()}==needed and len(inventory["files"])==87
    for name in needed:
        f=root/name; stat=inventory["files"][name]
        assert (f.stat().st_size,common.sha(f))==(stat["bytes"],stat["sha256"])
    assert common.sha(root/"completion.json")==prior["observed"]["completion.json"]["sha256"]
    assert common.sha(root/"attempt.json")==prior["observed"]["attempt.json"]["sha256"]
    assert frozen.read(root/"attempt.json")==dict(request_sha256=sha,automatic_retry=False,cublas_workspace_config=":4096:8")
    done=frozen.read(root/"completion.json")
    assert done["status"]=="COMPLETE_PENDING_READONLY_AUDIT" and done["request_sha256"]==sha
    assert done["device_samples_sha256"]==common.sha(root/"device_samples.jsonl")
    assert len(done["units"])==16 and 0<done["elapsed_seconds"]<=q["limits"]["wall_seconds"]
    samples=json_lines(root/"device_samples.jsonl")
    assert len(samples)==done["device_samples"]==857
    prev=0
    for row in samples:
        assert row["uuid"]==q["gpu"][0] and row["total_mib"]==total/MIB
        assert prev<=row["start_ns"]<=row["end_ns"] and 0<=row["used_mib"]<=row["total_mib"]
        assert 0<=row["free_mib"]<=row["total_mib"]
        prev=row["end_ns"]
    assert sum(v["bytes"] for v in inventory["files"].values())<=q["limits"]["output_bytes"]
    units=[]; cells=[]; groups=defaultdict(lambda:([],[])); totals=Counter()
    for i in range(16):
        counts,current,unit=inspect_unit(q,i,inventory,root,sha,samples,done["units"][i],total)
        totals.update(counts); units.append(unit)
        for cell,rows,sampled in current:
            for fold in (cell["fold"],"pooled_folds"):
                a,b=groups[fold,cell["arm"]]; a.extend(rows); b.extend(sampled)
            cells.append(cell)
    assert dict(totals)==done["counts"]==q["counts"]==e2e.COUNTS and len(cells)==48
    by_cell={(v["fold"],v["session"],v["arm"],v["case"]):v for v in cells}
    assert len(by_cell)==48
    stability=[]
    for fold in ("D","C"):
        for arm in e2e.ARMS:
            for case in e2e.CASES:
                left,right=(by_cell[fold,s,arm,case]["timing"] for s in (1,2))
                item=dict(fold=fold,arm=arm,case=case)
                for metric in ("wall_ms",):
                    a=left[metric]["p50"]; b=right[metric]["p50"]
                    deviation=2*abs(a-b)/(a+b)
                    item[metric]=dict(session1_p50=a,session2_p50=b,symmetric_fraction=deviation,exceeds_10_percent=deviation>.10)
                stability.append(item)
    assert len(stability)==24
    stats={"/".join(k):statistics(*v) for k,v in groups.items()}
    net_path=HERE/"net_hot_transport_1l68oj_v1/net_hot_formal_readonly_audit_v1/A3R_NET_HOT_formal_readonly_audit_v1.json"
    assert common.sha(net_path)==q["provenance"]["net_hot_formal_audit"]["sha256"]
    previous=frozen.read(net_path)
    assert previous["status"]=="PASS" and previous["completion_sha256"]==q["provenance"]["net_hot_completion_sha256"]
    assert previous["counts"]["forward"]==5760 and previous["counts"]["optimizer_step"]==0
    net_budget=previous["budget"]
    assert q["budget"]["net_hot_actual_seconds"]==net_budget["net_hot_actual_seconds"]
    assert q["budget"]["cumulative_seconds_before_e2e"]==net_budget["charged_seconds"]
    elapsed=done["elapsed_seconds"]
    charged=net_budget["charged_seconds"]+elapsed
    cap=net_budget["gpu_cap_seconds"]
    budget=dict(gpu_cap_seconds=cap,construction_and_calibration_charged_seconds=net_budget["construction_and_calibration_charged_seconds"],
        net_hot_actual_seconds=net_budget["net_hot_actual_seconds"], e2e_warm_actual_seconds=elapsed,
        total_charged_seconds=charged, remaining_gpu_phase_seconds=cap-charged, budget_pass=charged<=cap,
        net_hot_audit_sha256=common.sha(net_path), executed_within_confirmed_window_seconds=launch["confirmed_same_gpu_window_seconds"])
    assert budget["budget_pass"] and elapsed<launch["confirmed_same_gpu_window_seconds"]
    return dict(status="PASS",request_sha256=sha,completion_sha256=common.sha(root/"completion.json"),
        inventory_sha256=common.sha(inventory_path),readback_sha256=common.sha(prior_path),inventory=inventory["files"],
        counts=dict(totals),worker_environment_records=16,device_samples=len(samples),cells=cells,
        aggregate=stats,session_stability=stability,budget=budget,
        evidence_limits=dict(rng="Checked Boolean; raw RNG states were not serialized.",
            memory="Torch per-call allocator peaks plus separately sampled device used memory. Polling is not a continuous peak.",
            timing="Synchronized end-to-end Wall time including both transfers and the physical coordinate transforms."))


if __name__=="__main__":
    import json

    result=audit()
    path=AUDIT/"A3R_E2E_WARM_formal_readonly_audit_v1.json"
    common.write(path,result)
    print(json.dumps(dict(sha256=common.sha(path),files=len(result["inventory"]),counts=result["counts"],budget=result["budget"],
        unstable={k:[x for x in result["session_stability"] if x[k]["exceeds_10_percent"]] for k in ("wall_ms",)},
        pooled={k:v for k,v in result["aggregate"].items() if k.startswith("pooled_folds/")})))

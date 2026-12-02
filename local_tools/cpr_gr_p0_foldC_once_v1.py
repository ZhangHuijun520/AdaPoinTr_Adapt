"""One Fold C GR-d/e run. Reuse C001 and verify each new case independently."""

import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import sys
import tarfile
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cpr_gr_p0_foldC_bounds_once_v1 as grc
import cpr_gr_p0_foldC_case_v1 as worker
import numpy as np
import psutil

grb, pilot, single = grc.grb, grc.pilot, grc.single
read, exact, require = grb.read_object, pilot.exact, pilot.require
SCOPE = "BCSP_CPR_GR_D_E_FOLDC_DUAL_ARM_ONCE"
HISTORY = ("N", "S", "O1", "F", "O-RR", "F-RR")
ARMS = grb.ARMS
PAIRINGS = [(arm, ref) for arm in ARMS for ref in ("N", "S", "F", "F-RR", "O-RR")] + [(ARMS[1], ARMS[0])]
CUTS = grb.core.THRESHOLDS


def stats(vector, draws):
    loo = (vector.sum() - vector) / (len(vector) - 1)
    return dict(mean=float(vector.mean()), by_source=vector.tolist(),
                CI95=np.percentile(vector[draws].mean(axis=1), (2.5, 97.5)).tolist(),
                LOO=[float(loo.min()), float(loo.max())], positive=int((vector > 0).sum()),
                negative=int((vector < 0).sum()), zero=int((vector == 0).sum()))


def summarize(rows, sources, draws, per_source=5):
    require(draws.shape == (2000, len(sources)) and draws.dtype.kind in "iu"
            and np.all((draws >= 0) & (draws < len(sources))), "frozen bootstrap indices")
    groups = grc.grouped(rows, sources, per_source)
    labels = (*HISTORY, *ARMS)
    severe = {arm:{row["case_id"] for row in rows if row["results"][arm]["severe_geometry"]} for arm in labels}
    fields = tuple(rows[0]["results"][ARMS[0]]["metrics"])
    for row in rows:
        require(set(row["results"]) == set(labels)
                and all(set(result["metrics"]) == set(fields) for result in row["results"].values()), "eight-arm schema")

    def units(field):
        return 100. if "Cover_at_" in field or field == "far20" else 1.

    paired = {}
    for left, right in PAIRINGS:
        result = {}
        for field in fields:
            def delta(row):
                return (row["results"][left]["metrics"][field] - row["results"][right]["metrics"][field]) * units(field)
            result[field] = stats(np.array([np.mean([delta(row) for row in group]) for group in groups]), draws)
            defects = sorted({row["case_id"].split("__")[-1] for row in rows})
            result[field]["by_defect"] = {
                kind:float(np.mean([delta(row) for row in rows if row["case_id"].endswith("__"+kind)]))
                for kind in defects
            }
        result["severe"] = dict(new=sorted(severe[left]-severe[right]),rescued=sorted(severe[right]-severe[left]),
                                common=sorted(severe[left]&severe[right]),total_delta=len(severe[left])-len(severe[right]))
        paired[left+" minus "+right] = result
    absolute = {arm:{field:float(np.mean([np.mean([row["results"][arm]["metrics"][field] for row in group])
                                        for group in groups]))*units(field) for field in fields} for arm in labels}
    return dict(source_ids=sources,comparisons=paired,absolute=absolute,
                severe_cases={arm:sorted(ids) for arm,ids in severe.items()})


def read_bound(item, case):
    with np.load(BytesIO(exact(item)), allow_pickle=False) as z:
        require(set(z.files)=={"parent","retained","eligible","removed","ledger"},"GR-c fields")
        data=json.loads(z["ledger"].tobytes())
        data.update({k:z[k] for k in ("parent","retained","eligible","removed")})
    require(data["case_id"]==item["case_id"]==case["case"]["case_id"]
            and data["source_id"]==case["case"]["source_id"]
            and data["counts"]==case["precondition"],"GR-c row identity")
    return data


def check_c001(report, ids, audit, bound):
    require(audit["status"]=="PASS_FORMAL_READONLY_FREEZE_AUDIT"
            and report["status"]=="PILOT_COMPLETE_AWAITING_FREEZE"
            and report["request_sha256"]==audit["request"]["sha256"]
            and audit["case_id"]==report["case_id"]==bound["case_id"]==grb.CASE
            and report["counts"]==bound["counts"] and report["bounds"]==bound["bounds"],"verified C001 reuse")
    require(all(np.array_equal(value,bound[k]) for k,value in ids.items()),"C001 shared selected IDs")
    require(set(report["arms"])==set(ARMS) and report["counts_execution"]["primary_scores"]==2
            and report["counts_execution"]["independent_scores"]==2,"C001 score counts")


def historical_metrics(case, donor_pair, ref, gt, norm, mother, rr_row, rr_arrays, metric):
    z=grb.read_arrays(case["parent_atoms"],tuple(f"distance_{a}" for a in HISTORY[:4])+("ids_O1","ids_F"))
    points=metric.world_points(np.concatenate([d["prediction"] for d in donor_pair]),norm)
    g=metric.world_points(gt,norm)
    trees=grb.cKDTree
    gtree=trees(g)
    pool_to_g=gtree.query(points,workers=1)[0]
    rr_scored=grb.read_arrays(case["rr_scored"],("O1_A1","F_A1"))
    source_rows={**{arm:mother[arm] for arm in HISTORY[:4]},**rr_row}
    ids_by_arm=(np.arange(8192), np.arange(8192,16384), z["ids_O1"],z["ids_F"],
                rr_arrays["O1_selected_ids"],rr_arrays["F_selected_ids"])
    d_by_arm=(*[z[f"distance_{a}"] for a in HISTORY[:4]],rr_scored["O1_A1"],rr_scored["F_A1"])
    native=z["distance_N"]
    parent=rr_scored["F_A1"]
    tails={name:grb.fold.tail_weights(parent,ref,region)
           for name,region in (("E",~ref["a_is_j"]),("J",ref["a_is_j"]))}
    results={}
    for arm,ids,distance in zip(HISTORY,ids_by_arm,d_by_arm,strict=True):
        row=source_rows[arm]
        if arm in ("O-RR","F-RR"):
            forward,backward=row["CD_P_to_G_mm"],row["CD_G_to_P_mm"]
        else:
            forward=float(pool_to_g[ids].mean())
            backward=float(trees(points[ids]).query(g,workers=1)[0].mean())
        require(abs((forward+backward)/2-row["dense"]["CD_L1_mm"])<=1e-8,"historical CD directions "+arm)
        tail={}
        for name,(indices,weights) in tails.items():
            delta=distance[indices]-parent[indices]
            tail[name]=dict(signed_mm=float(np.average(delta,weights=weights)),
                            positive_mm=float(np.average(np.maximum(delta,0),weights=weights)))
        results[arm]=metric_row(row["dense"],row["severe_geometry"],forward,backward,tail,
                                grb.fold.transfer(native,distance,ref))
    return results


def metric_row(dense,severe,forward,backward,tails,native):
    keys=[f"{label}_Cover_at_{threshold:g}" for label in "EJ" for threshold in CUTS]
    keys+=["E_P95_mm","J_P95_mm","reverse_A2_P95_mm","far20","CD_L1_mm"]
    metrics={k:dense[k] for k in keys}
    metrics.update(CD_P_to_G_mm=forward,CD_G_to_P_mm=backward)
    for label in "EJ":
        for name,value in tails[label].items():
            metrics[f"{label}_tail_{name}"]=value
        for t in (2,3):
            metrics[f"native_loss_{label}@{t}_pp"]=native[f"{label}@{t}"]["Loss"]
    require(all(np.isfinite(x) for x in metrics.values()),"finite summary metrics")
    return dict(metrics=metrics,severe_geometry=severe)


def read_inputs(q,manifest,cert):
    cases=manifest["cases"]
    precursor=read(q["anchors"]["gr_c_summary"])
    require(cert["status"]=="PASS_FORMAL_READONLY_GR_C_FREEZE_AUDIT"
            and cert["summary"]==q["anchors"]["gr_c_summary"]
            and not precursor["bound"]["strictly_excluded"] and precursor["remaining_budget"]["fits"],"GR-c stop gate")
    atoms=cert["outputs"]
    require([row["case_id"] for row in atoms]==q["case_ids"] and len(atoms)==len(cases),"GR-c canonical atoms")
    bound_output=Path(read(q["anchors"]["gr_c_request"])["output"])
    for item, original in zip(atoms,precursor["files"],strict=True):
        require(dict(case_id=original["case_id"],sha256=original["sha256"],bytes=original["bytes"],
                     path=str(bound_output/original["name"]))==item,
                "GR-c summary atom binding")
        exact(item)
    ledger={}
    for raw in exact(q["anchors"]["rr_ledger"]).splitlines():
        row=json.loads(raw)
        require(row["case_id"] not in ledger and set(row["results"])=={"O-RR","F-RR"},"RR ledger identity")
        ledger[row["case_id"]]=row
    require(set(ledger)==set(q["case_ids"]),"RR ledger completeness")
    return atoms,ledger


def run(q, output, started, request_sha, manifest):
    cert=read(q["anchors"]["gr_c_audit"])
    filenames=("case_ledger.jsonl","fold_summary.json","completion.json","failure.json")
    allowed=list(filenames)+[f"{i:03d}_case.npz" for i in range(1,105)]
    records=[*q["sources"],*q["anchors"].values(),*q["pilot_outputs"],*cert["outputs"],
             q["archive"],q["scorer"],q["metric"],q["bootstrap"]]
    for case in manifest["cases"]:
        records.extend((*grc.case_records(case),case["case"]["point_file"]))
    paths={r["path"]:r for r in records}
    require(all(paths[r["path"]]==r for r in records),"conflicting path binding")
    limits=q["limits"]
    grb.warm_codecs()
    single.resources(output,limits)
    single.guard(paths,output,{output/(name+suf) for name in allowed for suf in ("",".tmp")})
    output.mkdir()
    done=threading.Event()
    process=psutil.Process()
    peak=0
    min_disk=shutil.disk_usage(output.parent).free
    files=[]
    used=0
    active={"case_id":None}

    def check():
        nonlocal peak,min_disk
        peak=max(peak,process.memory_info().rss)
        min_disk=min(min_disk,shutil.disk_usage(output.parent).free)
        require(time.monotonic()-started<limits["seconds"],"GR-d/e wall clock cap")
        require(peak<=limits["rss_bytes"] and min_disk>=limits["disk_bytes"],"GR-d/e RSS or disk reserve")

    def fail(error):
        if not (output/"failure.json").exists() and not (output/"failure.json.tmp").exists():
            single.publish(output,"failure.json",single.json_bytes(dict(
                status="HOLD",reason=str(error),request_sha256=request_sha,active_case=active["case_id"],
                published_files=list(files),elapsed_s=time.monotonic()-started,peak_rss=peak)))

    def monitor():
        while not done.wait(.1):
            try:
                check()
            except Exception as error:
                try:
                    fail(error)
                finally:
                    os._exit(2)

    def put(name,raw):
        nonlocal used
        check()
        require(used+len(raw)<=limits["output_bytes"],"GR-d/e output quota")
        result=single.publish(output,name,raw)
        used+=len(raw)
        files.append(dict(name=name,**result))
        return files[-1]

    watch=threading.Thread(target=monitor,daemon=True)
    watch.start()
    try:
        for record in q["anchors"].values():
            exact(record)
        atoms,rr_history=read_inputs(q,manifest,cert)
        scorer=pilot.load_bound(q["scorer"],"gr_fold_scorer")
        metric=pilot.load_bound(q["metric"],"gr_fold_metric")
        audit=read(q["anchors"]["gr_b_audit"])
        require(audit["outputs"]==q["pilot_outputs"],"C001 hash references")
        pilot_packet,pilot_report=q["pilot_outputs"]
        pilot_result=read(pilot_report)
        pilot_ids=grb.read_arrays(pilot_packet,("parent","removed","retained","eligible"))
        draws=np.load(BytesIO(exact(q["bootstrap"])),allow_pickle=False)
        results=[]
        # Expanded member arrays are small. Read the compressed archive only once.
        donor_data=load_donor_arrays(q,manifest["cases"])
        for i,(case,bound_item) in enumerate(zip(manifest["cases"],atoms,strict=True)):
            meta=case["case"]
            cid=meta["case_id"]
            active["case_id"]=cid
            check()
            bound=read_bound(bound_item,case)
            mother=read(case["mother_score"])
            require((mother["case_id"],mother["fold"],mother["array_sha256"])==
                    (cid,"C",case["parent_atoms"]["sha256"]),"mother scoring identity")
            rr_row=rr_history[cid]
            require(rr_row["source_id"]==meta["source_id"],"RR source")
            rr_ids=grb.read_arrays(case["rr_counts"],("F_selected_ids","O1_selected_ids"))
            require(np.array_equal(rr_ids["F_selected_ids"],bound["parent"]),"frozen RR IDs")
            donors=[donor_data[case["donors"][arm]["name"]] for arm in "NS"]
            with np.load(BytesIO(exact(meta["reference"])),allow_pickle=False) as z:
                ref={key:z[key] for key in z.files}
            gt=grb.read_arrays(meta["point_file"],("implant",))["implant"]
            require(pilot.sha(gt.tobytes())==meta["target_array_sha256"],"historical target rows")
            phases={}
            if i==0:
                check_c001(pilot_result,pilot_ids,audit,bound)
                case_result=pilot_result
                evidence=[pilot_packet,pilot_report]
            else:
                case_arrays,case_result=worker.compute(
                    case,donors,ref,gt,meta["normalization"],(rr_row["results"]["F-RR"],mother["results"]),
                    (rr_ids["F_selected_ids"],bound["bounds"],bound),scorer,metric,phases)
                case_result.update(case_id=cid,source_id=meta["source_id"],phases_s=dict(phases))
                payload={**case_arrays,"report":np.frombuffer(single.json_bytes(case_result),np.uint8)}
                evidence=[put(f"{i:03d}_case.npz",grb.fold.raw_npz(payload))]
            t=time.monotonic()
            measures=historical_metrics(case,donors,ref,gt,meta["normalization"],mother["results"],
                                        rr_row["results"],rr_ids,metric)
            phases["historical_auxiliary_diagnostics"]=time.monotonic()-t
            for arm,value in case_result["arms"].items():
                measures[arm]=metric_row(value["score"]["dense"],value["severe_geometry"],
                    value["CD_P_to_G_mm"],value["CD_G_to_P_mm"],value["fixed_tail"],value["native_transfer"])
            results.append(dict(case_id=cid,source_id=meta["source_id"],reused=i==0,results=measures,
                                evidence=evidence,phases_s=phases))
        active["case_id"]=None
        require(len(results)==105 and sum(row["reused"] for row in results)==1,"105 complete paired cases")
        ledger=put("case_ledger.jsonl",b"".join(single.json_bytes(row) for row in results))
        summary=put("fold_summary.json",single.json_bytes(summarize(results,manifest["source_ids"],draws)))
        put("completion.json",single.json_bytes(dict(status="GR_D_E_COMPLETE_AWAITING_FREEZE",
             request_sha256=request_sha,files=files,ledger=ledger,summary=summary,cases=105,
             arms=list(ARMS),new_outputs=208,new_primary_scores=208,new_independent_scores=208,
             reused_outputs=2,reused_primary_scores=2,reused_independent_scores=2,
             historical_score_rows=630,historical_auxiliary_cases=105,forward=0,optimizer_steps=0,
             elapsed_s=time.monotonic()-started,rss_peak_bytes=peak,minimum_disk_bytes=min_disk)))
    except Exception as error:
        fail(error)
        raise
    finally:
        done.set()
        watch.join()


def load_donor_arrays(q,cases):
    items={r["name"]:r for case in cases for r in case["donors"].values()}
    require(len(items)==2*len(cases),"unique frozen donor names")
    found={}
    with tarfile.open(fileobj=BytesIO(exact(q["archive"])),mode="r|gz") as archive:
        for member in archive:
            if member.name not in items:
                continue
            r=items[member.name]
            require(member.name not in found and member.isfile() and member.size==r["bytes"],"donor identity")
            with archive.extractfile(member) as stream:
                raw=stream.read()
            require(pilot.sha(raw)==r["sha256"],"member SHA256")
            with np.load(BytesIO(raw),allow_pickle=False) as z:
                values={k:z[k] for k in z.files}
            require({k:pilot.sha(v.tobytes()) for k,v in values.items()}==r["arrays_sha256"],"donor array SHA256")
            found[member.name]=values
    require(set(found)==set(items),"all frozen donors found")
    return found


def main():
    started=time.monotonic()
    parser=argparse.ArgumentParser()
    for name in ("request","request-sha256","authorization","authorization-sha256"):
        parser.add_argument("--"+name,required=True)
    args=parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode,"use -I -B")
    request=Path(args.request).resolve()
    raw=request.read_bytes()
    require(pilot.sha(raw)==args.request_sha256,"request SHA256 mismatch")
    auth=Path(args.authorization).resolve().read_bytes()
    require(pilot.sha(auth)==args.authorization_sha256 and json.loads(auth)==dict(
        scope=SCOPE,request_sha256=args.request_sha256,explicit_user_authorization=True),"separate authorization")
    q=json.loads(raw)
    modules=(sys.modules[__name__],worker,grc,grb,grb.core,single,pilot,grb.audit,grb.fold,grb.rr,grb.prior,single.audit)
    require({r["path"] for r in q["sources"]}=={str(Path(m.__file__).resolve()) for m in modules},"bound module set")
    for item in q["sources"]:
        exact(item)
    manifest=read(q["anchors"]["gr_manifest"])
    require(q["scope"]==SCOPE and q["single_attempt"] and not q["automatic_retry"]
            and q["arms"]==list(ARMS) and q["runtime"]==grb.runtime()
            and len(q["case_ids"])==len(set(q["case_ids"]))==105
            and q["case_ids"]==manifest["case_ids"]==[case["case"]["case_id"] for case in manifest["cases"]]
            and q["case_ids"][0]==manifest["pilot"]==grb.CASE
            and all(case["case"]["fold"]=="C" for case in manifest["cases"])
            and q["bootstrap"]==manifest["bootstrap"],"exact Fold C execution scope")
    grc.grouped([case["case"] for case in manifest["cases"]],manifest["source_ids"],5)
    out=Path(q["output"])
    require(out==out.resolve() and out.parent==request.parent and not out.exists(),"fresh sibling output")
    lim=q["limits"]
    require(lim["ram_bytes"]>=8*grc.GIB and lim["disk_bytes"]>=4*grc.GIB
            and 0<lim["rss_bytes"]<=4*grc.GIB and 0<lim["output_bytes"]<=2*grc.GIB,"CPU and disk limits")
    budget=q["budget"]
    require(0<lim["seconds"] and budget["prior_reserved_or_spent_s"]+lim["seconds"]
            +budget["external_audit_reserve_s"]+budget["contingency_s"]<=2700
            and budget["external_audit_reserve_s"]>=180 and budget["contingency_s"]>=120,"2700 s cumulative limit")
    require(shutil.disk_usage(out.parent).free>=lim["disk_bytes"]+lim["output_bytes"],
            "free disk must accommodate output quota and reserve")
    require(not {"torch","mamba_ssm"}.intersection(sys.modules),"CPU-only scope")
    run(q,out,started,args.request_sha256,manifest)


if __name__=="__main__":
    main()

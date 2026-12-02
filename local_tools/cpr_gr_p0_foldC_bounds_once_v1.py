"""Compute only the GR-c family bounds and the projected remaining budget."""

import argparse
from collections import defaultdict
from fractions import Fraction
from io import BytesIO
import json
import math
from pathlib import Path
import os
import shutil
import sys
import tarfile
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cpr_gr_p0_c001_once_v2 as grb
import numpy as np
import psutil

core, single, pilot = grb.core, grb.single, grb.pilot
exact, require = pilot.exact, pilot.require
SCOPE = "BCSP_CPR_GR_C_FOLDC_BOUNDS_ONCE"
GIB = 2**30


def case_records(case):
    return (case["case"]["reference"], case["parent_atoms"], case["mother_score"],
            case["rr_counts"], case["rr_scored"])


def frozen_reads(q, manifest):
    records = [*q["sources"], *q["anchors"].values(), *q["pilot_outputs"],
               q["archive"], q["historical_scores"]]
    for case in manifest["cases"]:
        records.extend(case_records(case))
    unique = {}
    for item in records:
        previous = unique.setdefault(item["path"], item)
        require(previous == item, "conflicting exact file binding")
    return unique


def grouped(cases, source_ids, per_source):
    groups = defaultdict(list)
    for case in cases:
        groups[case["source_id"]].append(case)
    require(len(source_ids) == len(set(source_ids)) and set(groups) == set(source_ids)
            and all(len(group) == per_source for group in groups.values()), "canonical source composition")
    return [groups[source] for source in source_ids]


def encode(value):
    return dict(num=value.numerator, den=value.denominator)


def fraction(value):
    return Fraction(value["num"], value["den"])


def fold_bound(rows, source_ids, per_source):
    groups = grouped(rows, source_ids, per_source)
    source_rows = []
    for source, group in zip(source_ids, groups, strict=True):
        upper = sum(fraction(row["E05_upper"]) for row in group) / per_source
        s = sum(fraction(row["E05_S"]) for row in group) / per_source
        source_rows.append(dict(source_id=source, E05_upper=encode(upper), E05_S=encode(s)))
    n = len(source_rows)
    upper = sum(fraction(row["E05_upper"]) for row in source_rows) / n
    s = sum(fraction(row["E05_S"]) for row in source_rows) / n
    gate = s - Fraction(1, 200)
    return dict(sources=source_rows, upper=encode(upper), S=encode(s), protection_line=encode(gate),
                upper_percent=float(100*upper), S_percent=float(100*s), line_percent=float(100*gate),
                strictly_excluded=upper < gate)


def project(cases, pilot_case, phases, spent, budget):
    """Project each production phase with its own observed workload proxies."""
    require(len(cases) > 0, "empty projection set")
    base = pilot_case["precondition"]
    require(base["A"] > 0 and base["k"] > 0 and pilot_case["csr_edges"] > 0, "invalid pilot scales")
    costs = defaultdict(float)
    for case in cases:
        c = case["precondition"]
        face = case["a1_rows"]/pilot_case["a1_rows"]
        edges = case["csr_edges"]/pilot_case["csr_edges"]
        eligible = c["A"]/base["A"]
        exchange = c["k"]/base["k"]
        rank_work = exchange*eligible
        costs["input_and_output"] += sum(phases[x] for x in (
            "asset_hashes_and_identity", "asset_and_world_load", "array_pack_and_publish")) * max(1., face, edges)
        costs["graph_and_exchange"] += phases["graph_exchange_and_bounds"] * max(1., face, edges, eligible)
        costs["select_both"] += sum(phases[x] for x in ("GR-R_select", "GR-C_select")) * max(1., edges, rank_work)
        costs["historical_replay_and_primary"] += sum(phases[x] for x in (
            "historical_replay", "GR-R_primary_score", "GR-C_primary_score")) * max(1., face)
        costs["independent_replay"] += phases["independent_exchange_edges_and_ranking"] * max(
            1., face, edges, rank_work)
        costs["independent_score"] += sum(phases[x] for x in (
            "GR-R_independent_score_and_geometry", "GR-C_independent_score_and_geometry")) * max(1., face)
    future = sum(costs.values())*budget["safety_factor"]
    total = spent + future + budget["external_audit_reserve_s"] + budget["contingency_s"]
    return dict(by_phase_raw_s=dict(costs), future_with_margin_s=future, remaining_cases=len(cases),
                spent_or_reserved_s=spent, projected_total_s=total, headroom_s=budget["cumulative_s"]-total,
                fits=total<=budget["cumulative_s"])


def load_donors(q, cases):
    requested = {r["name"]:r for c in cases for r in c["donors"].values()}
    require(len(requested)==len(cases)*2, "donor membership uniqueness")
    found = {}
    with tarfile.open(fileobj=BytesIO(exact(q["archive"])),mode="r|gz") as tar:
        for member in tar:
            item = requested.get(member.name)
            if item is None:
                continue
            require(member.name not in found and member.isfile() and member.size==item["bytes"], "donor entry")
            with tar.extractfile(member) as stream:
                raw = stream.read()
            require(pilot.sha(raw)==item["sha256"], "donor member hash")
            with np.load(BytesIO(raw),allow_pickle=False) as z:
                require(set(z.files)==set(item["arrays_sha256"]), "donor fields")
                for key,value in item["arrays_sha256"].items():
                    require(pilot.sha(z[key].tobytes())==value, "donor array hash")
                pred = z["prediction"]
                require(pred.shape==(8192,3) and pred.dtype==np.float32 and np.isfinite(pred).all(), "donor coordinates")
                found[member.name] = pred
    require(set(found)==set(requested),"missing donors")
    return found


def read_atom(case, donors, reference_s, reuse=None):
    ids = case["case"]
    cid = ids["case_id"]
    mother = grb.read_object(case["mother_score"])
    require((mother["fold"],mother["case_id"],mother["array_sha256"])==(
        "C",cid,case["parent_atoms"]["sha256"]), "mother evidence identity")
    reference = grb.read_arrays(ids["reference"],("a_centers","a_is_j","a_weights"))
    area, j, centers = (reference[key] for key in ("a_weights","a_is_j","a_centers"))
    fields = ("distance_N","distance_S","distance_F","native")
    if reuse is None:
        fields += ("reverse","ids_F","csr_offsets","csr_faces","csr_inside2")
    z=grb.read_arrays(case["parent_atoms"],fields)
    require(len(area)==case["a1_rows"] and j.shape==area.shape and j.dtype==np.bool_, "reference shape")
    for key in ("distance_N","distance_S","distance_F"):
        d=z[key]
        require(d.shape==area.shape and np.isfinite(d).all() and (d>=0.).all(),"frozen A1 distances")
    w, denominator=core.exact_areas(area)
    native=grb.bitmaps(z["distance_N"])
    require(z["native"].dtype==np.bool_ and np.array_equal(z["native"],native[2:]),"legacy N bitmap")
    if reuse is None:
        p=grb.read_arrays(case["rr_counts"],("F_parent_ids","F_selected_ids"))
        rr=grb.read_arrays(case["rr_scored"],("F_A1",))
        require(np.array_equal(p["F_parent_ids"],z["ids_F"]),"RR father slots")
        exchange=core.freeze_exchange(p["F_selected_ids"],z["ids_F"],z["reverse"],z["csr_offsets"])
        arrays=dict(parent=p["F_selected_ids"],removed=exchange.removed,retained=exchange.retained,
                    eligible=exchange.eligible)
        k=len(exchange.removed)
        counts=dict(line=exchange.limit,h=exchange.high_count,A=len(exchange.eligible),
                    A_S=int((exchange.eligible>=8192).sum()),q=exchange.minimum,k=k)
        transform=ids["normalization"]
        points=np.concatenate([donors[case["donors"][arm]["name"]] for arm in "NS"]).astype(np.float64)
        points=points*transform["scale"]+np.asarray(transform["center"],np.float64)
        graph=core.rethreshold(points,centers,z["csr_offsets"],z["csr_faces"],z["csr_inside2"])
        base=graph.coverage(exchange.retained)
        require(len(graph.faces)==case["csr_edges"] and np.array_equal(base,grb.bitmaps(rr["F_A1"])),
                "preserved F-RR masks")
        targets={"E@0.5":(~j,0),"J@2":(j,2)}
        targets.update({f"N_{label}@{core.THRESHOLDS[t]:g}":(region&native[t],t)
                        for label,region in (("E",~j),("J",j)) for t in (2,3)})
        bounds={name:core.area_bound(graph,w,mask,base[t],arrays["eligible"],k,t)
                for name,(mask,t) in targets.items()}
    else:
        prior, saved = reuse
        require(prior["case_id"]==cid and np.array_equal(native,saved["native"])
                and prior["weight_denominator"]==denominator,"C001 audited inputs")
        arrays={key:saved[key] for key in ("parent","removed","retained","eligible")}
        counts, bounds, base=prior["counts"],prior["bounds"],saved["base"]
    require(counts==case["precondition"] and counts["k"]==counts["h"]
            and not (grb.bitmaps(z["distance_F"])&~base).any(),"GR-a counts and F inclusion")
    full=grb.bitmaps(np.minimum(z["distance_N"],z["distance_S"]))
    require(not (base&~full).any(),"base outside full donor union")
    u={}
    for label,region in (("E",~j),("J",j)):
        total=int(w[region].sum())
        require(total>0,"positive partition area")
        for t,tau in enumerate(core.THRESHOLDS):
            u[f"{label}@{tau:g}"]=encode(Fraction(int(w[region&full[t]].sum()),total))
    s_area=Fraction(int(w[~j&(z["distance_S"]<=.5)].sum()),int(w[~j].sum()))
    for old in (reference_s,mother["results"]["S"]["dense"]["E_Cover_at_0.5"]):
        require(abs(float(s_area)-old)<=1e-6,"historical S E@0.5 replay")
    b=bounds["E@0.5"]
    require(b["target_area"]==int(w[~j].sum()),"E bound area denominator")
    # Clamp the budget bound by the independent full donor union.
    upper=min(Fraction(b["covered_upper"],b["target_area"]),fraction(u["E@0.5"]))
    row=dict(case_id=cid,source_id=ids["source_id"],reused_pilot=reuse is not None,counts=counts,
             exact_area_denominator=denominator,bounds=bounds,full_pool_U=u,E05_upper=encode(upper),
             E05_S=encode(s_area),a1_rows=case["a1_rows"],csr_edges=case["csr_edges"])
    return row,arrays


def run(q, output, started, request_sha, manifest):
    cases=manifest["cases"]
    paths=frozen_reads(q,manifest)
    filenames=["summary.json","failure.json"]+[f"{i:03d}_bound.npz" for i in range(105)]
    writable={output/(name+suffix) for name in filenames for suffix in ("",".tmp")}
    grb.warm_codecs()
    single.resources(output,q["limits"])
    single.guard(paths,output,writable)
    output.mkdir()
    done=threading.Event()
    limits=q["limits"]
    process=psutil.Process()
    peak=0
    min_disk=shutil.disk_usage(output.parent).free
    completed=[]
    bytes_written=0

    def check():
        nonlocal peak,min_disk
        peak=max(peak,process.memory_info().rss)
        min_disk=min(min_disk,shutil.disk_usage(output.parent).free)
        require(time.monotonic()-started<limits["seconds"],"GR-c wall clock cap")
        require(peak<=limits["rss_bytes"] and min_disk>=limits["disk_bytes"],"GR-c RSS/disk reserve")

    def failure(error):
        if not (output/"failure.json").exists() and not (output/"failure.json.tmp").exists():
            single.publish(output,"failure.json",single.json_bytes(dict(
                status="HOLD",request_sha256=request_sha,reason=str(error),completed=list(completed),
                spent_s=time.monotonic()-started,rss_peak_bytes=peak)))

    def monitor():
        while not done.wait(.1):
            try:
                check()
            except Exception as error:
                try:
                    failure(error)
                finally:
                    os._exit(2)

    def write(name,raw):
        nonlocal bytes_written
        check()
        require(bytes_written+len(raw)<=limits["output_bytes"],"GR-c total output quota")
        stored=single.publish(output,name,raw)
        bytes_written+=len(raw)
        return stored

    worker=threading.Thread(target=monitor,daemon=True)
    worker.start()
    try:
        for row in (*q["anchors"].values(),*q["pilot_outputs"]):
            exact(row)
        audit=grb.read_object(q["anchors"]["gr_b_freeze"])
        require(audit["status"]=="PASS_FORMAL_READONLY_FREEZE_AUDIT"
                and audit["outputs"]==q["pilot_outputs"],"audited C001 reuse")
        atoms=result=None
        for item in q["pilot_outputs"]:
            if Path(item["path"]).name=="pilot.json":
                result=grb.read_object(item)
            else:
                atoms=grb.read_arrays(item,("parent","removed","retained","eligible","native","base"))
        require(result is not None and atoms is not None and audit["phases_s"]==result["phases_s"],"C001 audit identity")
        score={}
        for line in exact(q["historical_scores"]).splitlines():
            row=json.loads(line)
            if row["arm"]=="S":
                require(row["case_id"] not in score,"duplicate S history")
                score[row["case_id"]]=row["dense"]["E_Cover_at_0.5"]
        require(set(score)==set(manifest["case_ids"]),"105 historical S rows")
        donors=load_donors(q,cases[1:])
        stats=[]
        for i,case in enumerate(cases):
            cid=case["case"]["case_id"]
            row,arrays=read_atom(case,donors,score[cid],reuse=(result,atoms) if i==0 else None)
            name=filenames[2+i]
            blob=grb.fold.raw_npz(dict(arrays,ledger=np.frombuffer(single.json_bytes(row),dtype=np.uint8)))
            stored=write(name,blob)
            completed.append(dict(case_id=cid,name=name,**stored))
            stats.append(row)
        bound=fold_bound(stats,manifest["source_ids"],5)
        spent=q["budget"]["prior_reserved_s"]+time.monotonic()-started
        budget=project(cases[1:],cases[0],result["phases_s"],spent,q["budget"])
        status=("BOUND_EXCLUDES_JOINT" if bound["strictly_excluded"] else
                "GR_C_READY_FOR_FREEZE_AUDIT" if budget["fits"] else "RESOURCE_HOLD")
        write("summary.json",single.json_bytes(dict(status=status,request_sha256=request_sha,scope=SCOPE,
              cases=105,pilot_reuse=1,new_bounds=104,arm_outputs=0,new_scores=0,new_nn_queries=0,
              bound=bound,remaining_budget=budget,files=completed,spent_s=time.monotonic()-started,
              resource_evidence=dict(rss_peak_bytes=peak,minimum_disk_bytes=min_disk))))
    except Exception as error:
        failure(error)
        raise
    finally:
        done.set()
        worker.join()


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
    require(q["scope"]==SCOPE and q["single_attempt"] is True and q["automatic_retry"] is False
            and q["runtime"]==grb.runtime(),"fixed GR-c execution contract")
    modules=(sys.modules[__name__],grb,core,single,pilot,grb.audit,grb.fold,grb.rr,grb.prior,single.audit)
    require({r["path"] for r in q["sources"]}=={str(Path(m.__file__).resolve()) for m in modules},"exact source set")
    for row in q["sources"]:
        exact(row)
    manifest=grb.read_object(q["anchors"]["gr_manifest"])
    ids=[row["case"] for row in manifest["cases"]]
    require(len(ids)==105 and len(manifest["source_ids"])==21
            and [row["case_id"] for row in ids]==manifest["case_ids"]==q["case_ids"]
            and len(set(q["case_ids"]))==105 and q["case_ids"][0]==grb.CASE==manifest["pilot"]
            and all(row["fold"]=="C" for row in ids),"105 canonical Fold C cases")
    grouped(ids,manifest["source_ids"],5)
    require(q["archive"]==manifest["reference_source"]["archive"] and q["anchors"]["plan"]==manifest["plan"],
            "frozen parent bindings")
    out=Path(q["output"])
    require(out==out.resolve() and out.parent==request.parent and not out.exists(),"fresh sibling output")
    lim=q["limits"]
    require(0<lim["seconds"]<=360 and lim["ram_bytes"]>=8*GIB and lim["disk_bytes"]>=4*GIB
            and 0<lim["rss_bytes"]<=4*GIB and 0<lim["output_bytes"]<=64*2**20,"frozen resource limits")
    budget=q["budget"]
    require(budget["cumulative_s"]==2700 and budget["external_audit_reserve_s"]>=180
            and budget["contingency_s"]>=120 and budget["safety_factor"]>=1.3
            and budget["prior_reserved_s"]>=0
            and budget["prior_reserved_s"]+lim["seconds"]+budget["external_audit_reserve_s"]
                +budget["contingency_s"]<=budget["cumulative_s"],"cumulative budget")
    run(q,out,started,args.request_sha256,manifest)


if __name__=="__main__":
    main()

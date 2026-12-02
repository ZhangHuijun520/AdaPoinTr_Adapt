"""Synthetic replay of the Fold C worker, C001 reuse and source summaries."""

from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import cpr_gr_p0_foldC_once_v1 as entry
import numpy as np
from verify_cpr_gr_p0_c001_once_v2 import fixture


def expect_error(operation, message):
    try:
        operation()
    except ValueError as error:
        assert message in str(error)
    else:
        raise AssertionError("invalid synthetic evidence accepted")


def verify(root):
    q=fixture(root)
    b=q["binding"]
    gr=entry.grb
    case=q["case"]
    n,s,ref,gt,norm,_=gr.pilot.load_case(b,gr.CASE)
    donors=entry.load_donor_arrays({"archive":b["archive"]},[case])
    assert all(np.array_equal(d["prediction"],donors[case["donors"][arm]["name"]]["prediction"])
               for arm,d in zip("NS",(n,s),strict=True))
    scorer=gr.pilot.load_bound(b["assets"]["scorer"],"synthetic_gr_scorer")
    metric=gr.pilot.load_bound(b["assets"]["metrics"],"synthetic_gr_metric")
    histories=gr.check_assets(q)
    source_arrays,report=gr.compute(q,histories,scorer,metric,{})
    case=dict(case,case=dict(case["case"],source_id="synthetic"))
    original=gr.read_arrays(case["parent_atoms"],("csr_offsets","csr_faces","csr_inside2",
        "ids_F","reverse","native","distance_N","distance_F"))
    original.update(ids_O1=original["ids_F"],distance_O1=original["distance_F"],
                    distance_S=gr.prior.nearest(ref["a_centers"],gr.cKDTree(metric.world_points(s["prediction"],norm))))
    mother=root/"fold_mother.npz"
    mother.write_bytes(gr.fold.raw_npz(original))
    case["parent_atoms"]=gr.prior.record(mother)
    prior_rr=gr.read_arrays(case["rr_scored"],("F_selected_ids","F_A1"))
    rr_packet=root/"fold_rr.npz"
    rr_packet.write_bytes(gr.fold.raw_npz(dict(prior_rr,O1_A1=prior_rr["F_A1"])))
    case["rr_scored"]=gr.prior.record(rr_packet)
    shared={key:source_arrays[key] for key in ("parent","removed","retained","eligible")}
    frozen_row=dict(counts=report["counts"],exact_area_denominator=report["weight_denominator"],
                    bounds=report["bounds"],case_id=gr.CASE,source_id="synthetic")
    packed=root/"bound.npz"
    packed.write_bytes(gr.fold.raw_npz(dict(shared,ledger=np.frombuffer(gr.single.json_bytes(frozen_row),np.uint8))))
    bound=entry.read_bound(dict(gr.prior.record(packed),case_id=gr.CASE),case)
    arrays,new=entry.worker.compute(case,(n,s),ref,gt,norm,histories,
        (prior_rr["F_selected_ids"],bound["bounds"],bound),scorer,metric,{})
    assert set(source_arrays)==set(arrays)
    assert all(np.array_equal(source_arrays[key],arrays[key]) for key in source_arrays)
    assert report==new and len(new["certificates"])==8
    bad=dict(bound,removed=np.roll(bound["removed"],1))
    expect_error(lambda: entry.worker.compute(case,(n,s),ref,gt,norm,histories,
        (prior_rr["F_selected_ids"],bad["bounds"],bad),scorer,metric,{}),"GR-c shared ID mismatch")
    trial=dict(report,case_id=gr.CASE,request_sha256="frozen",
               status="PILOT_COMPLETE_AWAITING_FREEZE",counts_execution=dict(primary_scores=2,independent_scores=2))
    audit=dict(case_id=gr.CASE,request=dict(sha256="frozen"),status="PASS_FORMAL_READONLY_FREEZE_AUDIT")
    entry.check_c001(trial,shared,audit,bound)
    expect_error(lambda: entry.check_c001(dict(trial,request_sha256="other"),shared,audit,bound),"verified C001 reuse")
    g=metric.world_points(gt,norm)
    p=metric.world_points(n["prediction"],norm)
    synthetic_rr=dict(histories[0],CD_P_to_G_mm=float(gr.prior.nearest(p,gr.cKDTree(g)).mean()),
                      CD_G_to_P_mm=float(gr.prior.nearest(g,gr.cKDTree(p)).mean()))
    historical=entry.historical_metrics(case,(n,s),ref,gt,norm,dict(histories[1],O1=histories[0],F=histories[0]),
                 {"F-RR":synthetic_rr,"O-RR":synthetic_rr},
                 dict(F_selected_ids=prior_rr["F_selected_ids"],O1_selected_ids=prior_rr["F_selected_ids"]),metric)
    assert set(historical)==set(entry.HISTORY)
    for arm,row in report["arms"].items():
        historical[arm]=entry.metric_row(row["score"]["dense"],row["severe_geometry"],
            row["CD_P_to_G_mm"],row["CD_G_to_P_mm"],row["fixed_tail"],row["native_transfer"])
    sources=[str(i) for i in range(21)]
    rows=[dict(case_id=f"fake__{source}__{name}",source_id=source,results=historical)
          for source in sources for name in ("bilateral","frontoorbital","parietotemporal","random_1","random_2")]
    summary=entry.summarize(rows,sources,np.tile(np.arange(21),(2000,1)))
    assert len(summary["comparisons"])==11 and len(summary["absolute"])==8
    assert all(len(item["E_Cover_at_0.5"]["by_source"])==21 for item in summary["comparisons"].values())
    assert len(summary["comparisons"]["GR-C minus GR-R"]["E_Cover_at_0.5"]["by_defect"])==5
    assert "native_loss_E@2_pp" in summary["comparisons"]["GR-C minus GR-R"]
    assert all(field in historical["N"]["metrics"] for field in ("CD_G_to_P_mm","E_tail_positive_mm"))
    request=root/"fake_request.json"
    request.write_text("{}",encoding="utf-8")
    test=subprocess.run([sys.executable,"-I","-B",entry.__file__,"--request",str(request),
        "--request-sha256","0"*64,"--authorization",str(request),"--authorization-sha256","0"*64],
        capture_output=True,timeout=30)
    assert test.returncode and b"request SHA256 mismatch" in test.stderr


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        verify(Path(tmp).resolve())
    print(json.dumps(dict(status="PASS",synthetic_worker_equivalence=True,source_groups=21,
        synthetic_rows=105,paired_groups=11,absolute_arms=8,negative_checks=3,real_runs=0)))

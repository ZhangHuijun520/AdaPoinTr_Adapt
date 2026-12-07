"""Freeze only SENS12 inputs and run contract checks on artificial geometry."""
from pathlib import Path
import sys
import time
from unittest.mock import patch

import g0_sens12_once_v1 as stage

core=stage.core
np=stage.np


def reject(error,call):
    try:
        call()
    except error:
        return
    raise AssertionError("negative control did not reject")


def fixture(width,depth):
    G=np.zeros((width+4,depth+4,7),bool)
    D=G.copy()
    G[2:width+2,2:depth+2,2:4]=True
    D[2:width+2,2:depth+2,4:5]=True
    axes=np.diag([.4,.4,.4])
    origin=np.zeros(3)
    surface=stage.reference(D,G,dict(axes=axes,origin=origin))
    faces=core.sampling.exposure(G,axes,origin)
    points,_,_=core.sampling.draw(faces,axes,42,32768)
    return surface,points


def validation(max_faces):
    surface,points=fixture(7,5)
    fixed=np.array([[1.6,1.6,1.4],[1.6,1.6,1.7]])
    np.testing.assert_allclose(surface.continuous(fixed)[0],[0.,.3],atol=1e-10)
    result=stage.evaluate(surface,points)
    baseline={}
    for density,n in stage.SIZES.items():
        x=result["views"][density]
        assert x["reverse_vectors"]["continuous"]["rows"]==n
        assert abs(x["reverse"]["continuous"]["p95_mm"])<1e-10
        f={}
        for part in ("E","J"):
            a=x["forward"]["1"][part]
            f[part]=dict(p95_mm=a["p95_mm"],area_mm2=a["area_mm2"],
                         coverage={k:v["value"] for k,v in a["coverage"].items()})
            # A1, A4 and A16 preserve face area and enclose the same continuous metric.
            for k in ("2","4"):
                assert abs(x["forward"][k][part]["area_mm2"]-a["area_mm2"])<1e-10
            assert len(result["paired"]["R32_minus_R8"]["forward"][part]["p95"]["bound"])==2
        baseline[density]=dict(forward=f,reverse_A2_p95_mm=x["reverse"]["A2"]["p95_mm"],
                               reverse_far20=x["reverse"]["A2"]["far20"])
        stage.check_baseline(x,baseline[density])
    baseline["R8"]["reverse_A2_p95_mm"]+=.1
    reject(ValueError,lambda:stage.check_baseline(result["views"]["R8"],baseline["R8"]))
    with patch.dict(stage.LIMITS,min_available_ram_bytes=2**100):
        reject(RuntimeError,lambda:stage.floor(stage.HERE))
    with patch.dict(stage.LIMITS,min_disk_bytes=2**100):
        reject(RuntimeError,lambda:stage.floor(stage.HERE))
    reject(ValueError,lambda:stage.worker({},"0"*64,-1))
    # Synthetic slab of comparable face count. Its topology and timings need not
    # represent the real cases, so the cap is engineering headroom, not a guarantee.
    side=int(np.ceil(np.sqrt(max_faces/2)))
    surface,points=fixture(side,side)
    t=time.monotonic()
    large=stage.evaluate(surface,points)
    elapsed=time.monotonic()-t
    return dict(status="PASS_SENS12_ARTIFICIAL_CPU",real_case_scores=0,real_point_draws=0,
                analytic_orthogonal_slab=True,weighted_area_and_bounds=True,nested_prefix_reuse=True,
                invalid_baseline_rejected=True,resource_floors_rejected=True,index_rejected=True,
                benchmark=dict(face_rows=large["face_rows"],seconds=elapsed,timings=large["timings"],
                               max_reverse_candidates=large["max_reverse_candidates"],
                               process_RSS_after_bytes=core.psutil.Process().memory_info().rss))


def freeze():
    if any(p.exists() for p in (stage.OUTPUT,stage.REQUEST,stage.BIND["evidence"])):
        raise FileExistsError("fresh paths required")
    stage.floor(stage.HERE)
    paths=stage.BIND
    core.check(paths["freeze"],{"sha256":"11098ad749ce93cadaffb0843203d606c3ea2ad1070a28495060b56613d2145b"})
    core.check(paths["geometry"],{"sha256":"0fe04e693c63ab84d0a8319af8310822c5fa12b6e7f71beef959254e20e7b872"})
    frozen=core.load(paths["freeze"])
    if frozen["status"]!="PASS_G0_SENS30_FORMAL_READONLY_FREEZE":
        raise ValueError("SENS30 prerequisite missing")
    core.check(paths["sens30_request"],frozen["request"])
    core.check(paths["pilot_request"],{"sha256":"d3772909c78718dee912dae8b055a74566fc69ed98d636ff80c91f07b198040f"})
    pilot_request=core.load(paths["pilot_request"])
    full_request=core.load(paths["sens30_request"])
    core.check(paths["roster"],full_request["assets"]["roster"])
    pilot=core.load(stage.PILOT/"G0_pilot5_formal_readonly_freeze_v1.json")
    core.check(stage.PILOT/"G0_pilot5_formal_readonly_freeze_v1.json",frozen["reused_pilot_audit"])
    prior={row["case_id"]:row for row in pilot["cases"]+frozen["cases_recomputed"]}
    roster=core.load(paths["roster"])
    if frozen["full_case_order"]!=[x for g in roster["SENS30"] for x in g["case_ids"]]:
        raise ValueError("SENS30 freeze cohort mismatch")
    all_rows={row["case_id"]:row for row in pilot_request["rows"]+full_request["rows"]}
    rows=[]
    for cid,source in stage.ordered_cases(roster):
        reused=cid in full_request["reused_case_ids"]
        root=Path((pilot_request if reused else full_request)["output"])
        manifest=frozen["reused_output_manifest" if reused else "new_output_manifest"]
        bindings={}
        for label,name in (("master","R32_master.npz"),("base_result","result.json")):
            path=root/cid/name
            bindings[label]=dict(path=str(path),**core.check(path,manifest[f"{cid}/{name}"]))
        row=all_rows[cid]
        n=int(prior[cid]["face_rows"])
        rec=core.load(bindings["base_result"]["path"])
        if rec["outputs"]["prefixes"]!=prior[cid]["prefixes"] or rec["case_id"]!=cid:
            raise ValueError("prefix binding mismatch")
        if rec["outputs"]["master"]!=prior[cid]["master"]:
            raise ValueError("master binding mismatch")
        rows.append(dict(case_id=cid,source_id=source,face_rows=n,prefixes=prior[cid]["prefixes"],
                         **{k:row[k] for k in ("D","G","expected_grid","file_identities","normalization")},
                         **bindings))
    max_faces=max(row["face_rows"] for row in rows)
    evidence=validation(max_faces)
    budget=dict(preflight=stage.floor(stage.HERE),max_frozen_face_rows=max_faces,
                max_volume_and_baseline_worker_seconds=frozen["resource"]["case_max_seconds"],
                synthetic_full_case_seconds=evidence["benchmark"]["seconds"],
                projection_with_20pct_seconds=12*1.2*(frozen["resource"]["case_max_seconds"]+
                                                         evidence["benchmark"]["seconds"]))
    if budget["projection_with_20pct_seconds"]>=stage.LIMITS["stage_wall_seconds"]:
        raise RuntimeError("synthetic projection exceeds stage wall budget")
    core.put(paths["evidence"],evidence)
    request=dict(schema="PV_SCALE_G0_SENS12_v1",environment=stage.environment(),
                 output=str(stage.OUTPUT),limits=stage.LIMITS,counts=stage.COUNTS,automatic_retry=False,
                 assets={key:core.identity(path) for key,path in paths.items()},rows=rows,budget=budget,
                 reference=dict(A1=1,A4=4,A16=16,forward="area-weighted face cells and Lipschitz enclosures",
                                reverse="exact point-to-union of exposed voxel faces; discrete fill-radius enclosure",
                                historical_A2_alias="A4",source_macro="six equally weighted sources",
                                saved_distance_vectors="float64 SHA256 and row counts, scores and bounds inline"))
    stage.validate(request)
    core.put(stage.REQUEST,request)
    print(stage.REQUEST)
    print(core.identity(stage.REQUEST))
    print(budget)


if __name__=="__main__":
    if sys.argv[1:]!=["freeze"]:
        raise SystemExit("preparation only: supply freeze")
    freeze()

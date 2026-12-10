"""Independently audit PV1-CB score artifacts and apply the frozen quality rules."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PREFIX = "PV1_CB_CD_native420_"
ARMS = ("PCN8", "Ada8-DN", "M8", "T8")
STAGES = ("coarse", "dense")
PAIRS = [(candidate, base) for candidate in ARMS[2:] for base in ARMS[:2]]
COUNTS = dict(folds=2, cases=210, new_predictions=420, historical_predictions=420, model_rows=840,
              stage_rows=1680, pair_cases=840)
DENSE = "dense"
MAIN = "E_P95_mm"

# Raw differences for these benefit metrics are oriented by flipping the sign.
PROTECT = {
    MAIN: .50, "J_P95_mm": .50, "reverse_A2_P95_mm": .50, "pc_hd95_mm": .50,
    "E_Cover_at_2": 2., "J_Cover_at_2": 2., "pc_f_1mm": 2., "pc_f_2mm": 2.,
    "far20": .50, "CD_L1_mm": .20,
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def measured(path):
    raw = path.read_bytes()
    return {"bytes": len(raw), "sha256": sha(raw)}


def checked(record):
    path = Path(record["path"])
    assert measured(path) == {key: record[key] for key in ("bytes", "sha256")}, path
    return path


def load(path):
    return json.loads(path.read_bytes())


def exclusive(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, allow_nan=False, indent=2)
        stream.write("\n")
    assert load(path) == data


def close(left, right):
    np.testing.assert_allclose(left, right, rtol=1e-11, atol=1e-10)


def metric_info(key):
    up = "Cover" in key or "_cover_" in key or key.startswith(("pc_f_", "pc_precision_", "pc_recall_", "geo_a2_precision_"))
    if up or key == "far20" or key.startswith("geo_far"):
        return (100., "%", "pp", up)
    if key.endswith("_mm2"):
        return (1., "mm²", "mm²", False)
    if key.endswith("_mm"):
        return (1., "mm", "mm", False)
    return (1., "ratio", "ratio", False)


def summarize(values, indices, saved):
    v = np.array(values, dtype=np.float64)
    mean = math.fsum(values) / len(values)
    # Bootstrap resamples complete sources, including repeated selections.
    replicates = np.add.reduce(v[indices], axis=1) / len(v)
    ci = np.quantile(replicates, [.025, .975])
    assert (saved["cases"], saved["sources"]) == (105, 21)
    close(saved["by_source"], v)
    close(saved["mean"], mean)
    close(saved["CI95"], ci)
    return dict(mean=mean, CI95=ci.tolist(), by_source=values)


def check_geometry(row):
    dense = row["stages"][DENSE]["metrics"]
    assert row["legacy"]["severe_geometry"] == (dense[MAIN] > 20.0 or dense["J_Cover_at_2"] == 0.0)
    geometry = row["legacy"]["geometry"]
    far = geometry["far_parent_child"]
    assert far["children"] == 8192 and far["near_parent_far_child"] + far["far_parent_far_child"] == far["far_children"]
    close(far["far_children"] / 8192, dense["far20"])
    for stage in STAGES:
        m = row["stages"][stage]["metrics"]
        for a,b in (("E_P95_mm","geo_E_p95_mm"),("J_P95_mm","geo_J_p95_mm"),
                    ("E_Cover_at_2","geo_E_cover_2mm"),("J_Cover_at_2","geo_J_cover_2mm"),
                    ("reverse_A2_P95_mm","geo_a2_rev_p95_mm"),("far20","geo_far20")):
            close(m[a],m[b])
    for region in ("E","J"):
        for threshold in (2,3):
            d=row["coverage_transition"][f"{region}@{threshold}"]
            s=d["area_mm2"];total=d["total_mm2"]
            assert set(s)=={"S00","S01","S10","S11"} and all(v>=0 for v in s.values())
            close(math.fsum(s.values()),total)
            assert total>0
            close(d["gain_all"], s["S01"]/total)
            close(d["loss_all"], s["S10"]/total)
            for k,num,den in (("recovery_given_coarse_miss",s["S01"],s["S00"]+s["S01"]),
                              ("loss_given_coarse_hit",s["S10"],s["S10"]+s["S11"])):
                if den: close(d[k],num/den)
                else: assert d[k] is None
            key=f"geo_{region}_cover_{threshold}mm"
            close((s["S10"]+s["S11"])/total,row["stages"]["coarse"]["metrics"][key])
            close((s["S01"]+s["S11"])/total,dense[key])


def interpret(candidate, baseline, stats, severe, reverse=False):
    sign = -1 if reverse else 1
    cand_only, ref_only = ("rescued","new") if reverse else ("new","rescued")
    per_gate = {}
    for key, limit in PROTECT.items():
        v = stats[key]["raw"]["mean"] * sign
        if metric_info(key)[3]:v = -v
        per_gate[key] = dict(deterioration=v, maximum=limit, passed=v<=limit)
    id_lists = dict(new=severe[cand_only],rescued=severe[ref_only],common=severe["common"],neither=severe["neither"])
    nnew,nrescued,ncommon=(len(id_lists[k]) for k in ("new","rescued","common"))
    severe_pass=nnew<=nrescued and nnew<=1
    safe=all(v["passed"] for v in per_gate.values()) and severe_pass
    endpoint=stats[MAIN]["raw"]
    mean=sign*endpoint["mean"]
    ci=endpoint["CI95"] if sign==1 else [-v for v in reversed(endpoint["CI95"])]
    source=[sign*v for v in endpoint["by_source"]]
    improved=sum(v<0 for v in source)
    leave=[math.fsum(source[:i]+source[i+1:])/20 for i in range(21)]
    win_checks=dict(P_SAFE=safe,E_mean=mean<=-.50,E_CI_upper=ci[1]<0,
                    improved_sources=improved>=16,leave_one_all_negative=max(leave)<0,
                    CD_L1=sign*stats["CD_L1_mm"]["raw"]["mean"]<=0)
    return dict(candidate=candidate,baseline=baseline,P_SAFE=safe,QNI=safe and ci[1]<=.50,
                QWIN=all(win_checks.values()),QWIN_checks=win_checks,protection=per_gate,severe_pass=severe_pass,
                candidate_severe=nnew+ncommon,baseline_severe=nrescued+ncommon,severe_ids=id_lists,
                E_P95_mm=dict(mean=mean,CI95=ci,improved_sources=improved,leave_one_source_range=[min(leave),max(leave)]))


def main():
    rp=HERE/(PREFIX+"CPU_scoring_request_v1.json")
    st=HERE/(PREFIX+"CPU_scoring_status_v1.json")
    q,status=load(rp),load(st)
    digest=sha(rp.read_bytes())
    assert digest=="7a9aa8652d21cc0f8878fa5347d762e17eb9d5e1d384960a2c9d862042cd428c"
    assert status["status"]=="SCORING_COMPLETE_PENDING_INDEPENDENT_AUDIT" and status["exit_code"]==0
    assert status["request_sha256"]==digest and q["counts"]==COUNTS
    output=Path(q["output"])
    assert output.parent==HERE
    completion=load(output/"completion.json")
    assert sha((output/"completion.json").read_bytes())==status["completion_sha256"]
    assert completion==status["completion"] and completion["counts"]==COUNTS and completion["request_sha256"]==digest
    inventory={"attempt_started.json","C_paired_cases.json","D_paired_cases.json","C_source_summary.json",
               "D_source_summary.json","model_scores.jsonl"}
    assert inventory==set(completion["files"])=={p.name for p in output.iterdir()}-{"completion.json"}
    pins={p:measured(output/p) for p in sorted(inventory)}
    assert pins==completion["files"]
    pins["completion.json"]=measured(output/"completion.json")
    assert load(output/"attempt_started.json")==dict(request_sha256=digest,automatic_retry=False)
    plan=checked(q["plan"])
    scope=load(checked(q["scope"]))
    down=load(checked(q["download_receipt"]))
    fresh=load(checked(down["files"]["prediction_manifest.json"]))["rows"]
    with (output/"model_scores.jsonl").open(encoding="utf-8") as f:
        rows=list(map(json.loads,f))
    assert len(rows)==COUNTS["model_rows"]
    assert len({(r["fold"],r["case_id"],r["arm"]) for r in rows})==len(rows)
    assert sum(len(r["stages"]) for r in rows)==COUNTS["stage_rows"]
    assert Counter(r["historical_reference"] for r in rows)=={True:420,False:420}
    for r in rows:check_geometry(r)
    geometry=Counter((r["fold"],r["arm"]) for r in rows)
    assert len(geometry)==8 and set(geometry.values())=={105}
    independent={}
    audit_folds={}
    for fold,f in q["folds"].items():
        cases=load(checked(f["case_index"]))["cases"]
        assert [(r["case_id"],r["source_id"]) for r in cases]==[(r["case_id"],r["source_id"]) for r in scope[fold]]
        index=np.load(checked(f["bootstrap"]),allow_pickle=False)
        assert index.shape==(2000,21) and index.min()==0 and index.max()==20
        sources=f["source_ids"]
        assert sorted({r["source_id"] for r in cases})==sources
        group=[[c["case_id"] for c in cases if c["source_id"]==s] for s in sources]
        assert len(group)==21 and {len(g) for g in group}=={5}
        saved=load(output/f"{fold}_source_summary.json"); pairs=load(output/f"{fold}_paired_cases.json")
        assert saved["source_ids"]==sources
        subset=[r for r in rows if r["fold"]==fold]
        assert [(r["case_id"],r["arm"]) for r in subset]==[(c["case_id"],arm) for c in cases for arm in ARMS]
        by={(r["case_id"],r["arm"]):r for r in subset}
        older=load(checked(f["history_predictions"]["prediction_manifest.json"]))["rows"]
        prediction={(r["case_id"],r["arm"]):r["member"]["sha256"] for r in older+[r for r in fresh if r["fold"]==fold]}
        assert prediction=={k:r["prediction_sha256"] for k,r in by.items()}
        with checked(f["history_scores"]).open(encoding="utf-8") as h:
            past={(r["case_id"],r["arm"]):r for r in map(json.loads,h)}
        assert len(past)==210
        for c in cases:
            cid=c["case_id"]
            for arm in ARMS:
                r=by[cid,arm]
                assert r["source_id"]==c["source_id"] and r["reference_sha256"]==c["reference"]["sha256"]
                assert r["historical_reference"] is (arm in ARMS[2:])
                if arm in ARMS[2:]:
                    old=past[cid,arm]
                    assert r["legacy"]["severe_geometry"]==old["legacy"]["severe_geometry"]
                    for s in STAGES:
                        x,y=r["stages"][s]["metrics"],old["stages"][s]["metrics"]
                        assert x.keys()==y.keys()
                        assert all(abs(x[k]-y[k])<=q["historical_metric_replay_atol"] for k in x)
        key=lambda a,b:f"{a}_minus_{b}"
        assert set(pairs)==set(saved["differences"])==set(saved["severe"])=={key(a,b) for a,b in PAIRS}
        stats={key(a,b):{s:{} for s in STAGES} for a,b in PAIRS}
        absolute={s:{} for s in STAGES}
        severe={}
        comparison_count=0
        for a,b in PAIRS:
            pair=key(a,b)
            transition={k:[] for k in ("new","rescued","common","neither")}
            assert len(pairs[pair])==105
            for case,row in zip(cases,pairs[pair],strict=True):
                cid=case["case_id"]; x,y=by[cid,a],by[cid,b]
                flags=(x["legacy"]["severe_geometry"],y["legacy"]["severe_geometry"])
                transition[{(True,False):"new",(False,True):"rescued",(True,True):"common",(False,False):"neither"}[flags]].append(cid)
                assert (row["case_id"],row["source_id"],row["candidate_severe"],row["baseline_severe"])==(cid,case["source_id"],*flags)
                for s in STAGES:
                    xm,ym=(z["stages"][s]["metrics"] for z in (x,y))
                    assert xm.keys()==ym.keys()==row["raw"][s].keys()
                    for k in xm:
                        close(row["raw"][s][k],(xm[k]-ym[k])*metric_info(k)[0])
                        comparison_count+=1
            assert transition==saved["severe"][pair]
            severe[pair]=transition
        for s in STAGES:
            fields=set(saved["absolute"][s])
            assert fields==set(subset[0]["stages"][s]["metrics"])
            for k in sorted(fields):
                factor,u,du,up=metric_info(k)
                abs_saved=saved["absolute"][s][k]
                assert abs_saved["unit"]==u
                get_metric=lambda cid,arm:by[cid,arm]["stages"][s]["metrics"][k]
                result={arm:summarize([math.fsum(get_metric(cid,arm) for cid in g)*factor/5 for g in group],
                                       index,abs_saved["arms"][arm]) for arm in ARMS}
                absolute[s][k]=result
                for a,b in PAIRS:
                    pair=key(a,b); result=saved["differences"][pair][s][k]
                    assert result["unit"]==du
                    assert all(k in by[cid,arm]["stages"][s]["metrics"] for g in group for cid in g for arm in ARMS)
                    values=[math.fsum(get_metric(cid,a)-get_metric(cid,b) for cid in g)*factor/5 for g in group]
                    raw=summarize(values,index,result["raw"])
                    oriented=([-v for v in values] if up else values) if k!="radius_gyration_ratio" else None
                    if oriented is None:
                        assert result["oriented"] is None and result["strictly_improved_sources"] is None
                    else:
                        summarize(oriented,index,result["oriented"])
                        assert result["strictly_improved_sources"]==sum(v<0 for v in oriented)
                    leave_base=values if oriented is None else oriented
                    leave=[math.fsum(leave_base[:i]+leave_base[i+1:])/20 for i in range(21)]
                    close(result["leave_one_source_range"],[min(leave),max(leave)])
                    for defect,v in result["defect_raw_means"].items():
                        ids=[c["case_id"] for c in cases if c["case_id"].split("__")[-1]==defect]
                        assert len(ids)==21
                        close(v,math.fsum(get_metric(cid,a)-get_metric(cid,b) for cid in ids)*factor/21)
                    stats[pair][s][k]=dict(raw=raw)
        independent[fold]=dict(stats=stats,absolute=absolute,severe=severe)
        audit_folds[fold]=dict(score_rows=len(subset),case_pairs=4*105,source_count=21,bootstrap_draws=len(index),
                               per_case_values_recomputed=comparison_count,metric_fields={s:len(absolute[s]) for s in STAGES},
                               historical_rows_replayed=len(past),severe_groups_verified=len(severe))
    audit=dict(status="NATIVE840_FORMAL_READONLY_SCORE_AUDIT_PASS",utc=datetime.now(timezone.utc).isoformat(),
               request_sha256=digest,status_receipt_sha256=sha(st.read_bytes()),artifacts=pins,counts=COUNTS,
               fold_audits=audit_folds,scoring_output_writes=0)
    ap=HERE/(PREFIX+"CPU_scoring_readonly_audit_v1.json")
    exclusive(ap,audit)
    verdict={}
    for fold,x in independent.items():
        verdict[fold]={}
        for a,b in PAIRS:
            key=f"{a}_minus_{b}"
            d=x["stats"][key][DENSE]
            verdict[fold][key]=dict(primary=a=="M8",
                forward=interpret(a,b,d,x["severe"][key]),
                reverse=interpret(b,a,d,x["severe"][key],reverse=True),
                E_P95_absolute_mm={arm:{k:x["absolute"][DENSE][MAIN][arm][k] for k in ("mean","CI95")} for arm in (a,b)})
    principal=[r for fold in verdict.values() for r in fold.values() if r["primary"]]
    result=dict(status="PV1_CB_QUALITY_PRE_REGISTERED_ADJUDICATION",audit_sha256=sha(ap.read_bytes()),
        plan=measured(plan),counts=COUNTS,folds=verdict,
        primary_summary=dict(forward_QWIN=sum(r["forward"]["QWIN"] for r in principal),
            reverse_QWIN=sum(r["reverse"]["QWIN"] for r in principal),
            forward_QNI=sum(r["forward"]["QNI"] for r in principal),reverse_QNI=sum(r["reverse"]["QNI"] for r in principal),
            all_four_forward_QWIN=all(r["forward"]["QWIN"] for r in principal)))
    vp=HERE/(PREFIX+"quality_adjudication_v1.json")
    exclusive(vp,result)
    for fold,choices in verdict.items():
        for k,r in choices.items():
            fwd,rev=r["forward"],r["reverse"]
            print(json.dumps(dict(fold=fold,pair=k,primary=r["primary"],endpoint=fwd["E_P95_mm"],
                absolute=r["E_P95_absolute_mm"],fwd=[fwd[x] for x in ("P_SAFE","QNI","QWIN")],
                rev=[rev[x] for x in ("P_SAFE","QNI","QWIN")],
                failures={k:round(v["deterioration"],5) for k,v in fwd["protection"].items() if not v["passed"]},
                reverse_failures={k:round(v["deterioration"],5) for k,v in rev["protection"].items() if not v["passed"]},
                severe=[fwd["candidate_severe"],fwd["baseline_severe"],len(fwd["severe_ids"]["new"]),len(fwd["severe_ids"]["rescued"])])))
    print(json.dumps(dict(audit_sha256=sha(ap.read_bytes()),adjudication_sha256=sha(vp.read_bytes()),primary=result["primary_summary"])))


if __name__=="__main__":
    main()

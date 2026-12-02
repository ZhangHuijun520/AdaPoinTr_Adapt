"""One fixed Fold C CPR-RR run with a count/materialize/audit barrier."""
import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import sys
import tarfile
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cpr_rr_p0_c001_once_v1 as single

import numpy as np
from scipy.spatial import cKDTree

pilot, rr, audit = single.pilot, single.rr, single.audit
require, exact = pilot.require, pilot.exact
SCOPE = "CPR_RR_P0_FOLDC_DUAL_ARM_ONCE"
ARMS = ("O1", "F")
LABELS = {"O1": "O-RR", "F": "F-RR"}


def read(record):
    return json.loads(exact(record))


def raw_npz(fields):
    buffer = BytesIO()
    np.savez_compressed(buffer, **fields)
    return buffer.getvalue()


def stored(output, name, record):
    return exact(dict(path=str(output / name), **record))


def case_inputs(case, archive, metric):
    donors = []
    for arm in "NS":
        info = case["members"][arm]
        member = archive.getmember(info["name"])
        require(member.isfile() and member.size == info["bytes"], "donor member")
        with archive.extractfile(member) as stream:
            raw = stream.read()
        require(pilot.sha(raw) == info["sha256"], "donor member hash")
        with np.load(BytesIO(raw), allow_pickle=False) as f:
            donor = {k: f[k] for k in f.files}
        require({k: pilot.sha(x.tobytes()) for k, x in donor.items()} == info["arrays_sha256"], "donor arrays")
        donors.append(donor)
    with np.load(BytesIO(exact(case["case"]["reference"])), allow_pickle=False) as f:
        ref = {k: f[k] for k in f.files}
    with np.load(BytesIO(exact(case["case"]["point_file"])), allow_pickle=False) as f:
        gt = f["implant"]
    norm = case["case"]["normalization"]
    return donors, ref, metric.a2_reference(ref)[0], metric.world_points(gt, norm), norm


def parent_atoms(case):
    result = read(case["result"])
    require(result["case_id"] == case["case"]["case_id"] and result["fold"] == "C"
            and result["array_sha256"] == case["arrays"]["sha256"], "frozen parent identity")
    return result, np.load(BytesIO(exact(case["arrays"])), allow_pickle=False)


def select_case(case, reference, replay):
    result, parent = parent_atoms(case)
    counts, arrays = {}, {}
    with parent as z:
        offsets, rear = z["csr_offsets"], z["reverse"]
        faces, low = z["csr_faces"], z["csr_inside2"]
        require(offsets[-1] == len(faces) == len(low), "CSR edge count")
        for arm in ARMS:
            outcome = rr.select_once(z["ids_" + arm], rear, offsets, arm)
            stats = {k: v for k, v in outcome.items() if not isinstance(v, np.ndarray)}
            require(np.isclose(stats["p95_before"], result["results"][arm]["dense"]["reverse_A2_P95_mm"],
                               atol=1e-8, rtol=0), "parent A2 identity")
            observed = [outcome["high"].sum(), outcome["unsupported_high"].sum()]
            require(observed == replay[arm], "historical risk decomposition")
            added = outcome["selected_ids"][outcome["take"]]
            j2 = z["distance_" + arm] <= 2
            for idx in added:
                edge = slice(offsets[idx], offsets[idx + 1])
                j2[faces[edge][low[edge]]] = True
            mask = reference["a_is_j"]
            stats["J2_max_percent"] = float(100 * np.average(j2[mask], weights=reference["a_weights"][mask]))
            require(outcome["selected_ids"].shape == (rr.POINTS,), "output size")
            counts[arm] = stats
            arrays.update({arm + "_" + k: v for k, v in outcome.items() if isinstance(v, np.ndarray)})
    return counts, arrays


def transfer(before, after, ref):
    w, j = ref["a_weights"], ref["a_is_j"]
    rows = {}
    for threshold in rr.THRESHOLDS:
        old, new = before <= threshold, after <= threshold
        for reg, region in (("E", ~j), ("J", j)):
            gain, loss, retained, miss = [float(100 * w[region & x].sum() / w[region].sum())
                                          for x in (~old & new, old & ~new, old & new, ~old & ~new)]
            require(abs(gain + loss + retained + miss - 100) <= 1e-8, "area conservation")
            rows[f"{reg}@{threshold:g}"] = dict(Gain=gain, Loss=loss, Retained=retained, Miss=miss, Net=gain-loss)
    return rows


def tail_weights(old, ref, region):
    weights = ref["a_weights"]
    ix = np.flatnonzero(region)
    ix = ix[np.lexsort((ix, -old[ix]))]
    mass = weights[region].sum() * .05
    previous = np.r_[0., np.cumsum(weights[ix[:-1]])]
    portion = np.clip(mass - previous, 0, weights[ix])
    keep = portion > 0
    return ix[keep], portion[keep]


def audit_case(case, archive, metric, counts, output_atoms, scoring, reused=False):
    donors, ref, a2, gt, norm = case_inputs(case, archive, metric)
    normalized = np.concatenate([d["prediction"] for d in donors])
    world = metric.world_points(normalized, norm)
    _, parent = parent_atoms(case)
    rows, arrays = {}, {}
    with parent as z:
        union = np.minimum(z["distance_N"], z["distance_S"])
        for arm in ARMS:
            get = lambda k: counts[arm + "_" + k]
            record = dict(scoring[arm]["counts"], **{k: get(k) for k in ("selected_ids", "take", "before",
                          "after", "high", "unsupported_high", "low_mate", "occupied")})
            sel = record["selected_ids"]
            require(np.array_equal(output_atoms[arm + "_world"], world[sel])
                    and np.array_equal(output_atoms[arm + "_normalized"], normalized[sel]), "original candidate bytes")
            if reused:
                score, distance = scoring[arm]["audit_metrics"], output_atoms[arm + "_A1"]
                severe = scoring[arm]["score"]["severe_geometry"]
            else:
                score, distance = audit.audit_selection(world, ref, a2, gt, z["ids_" + arm], record)
                severe = score.pop("severe_geometry")
                require(severe == scoring[arm]["score"]["severe_geometry"], "independent severe identity")
                require(np.allclose(distance, output_atoms[arm + "_A1"], atol=1e-8, rtol=0), "independent A1")
                for key, value in score.items():
                    require(abs(value - scoring[arm]["score"]["dense"][key]) <= 1e-8, "independent dense metric " + key)
            n, old = z["distance_N"], z["distance_" + arm]
            by_native = transfer(n, distance, ref)
            by_parent = transfer(old, distance, ref)
            old_native = transfer(n, old, ref)
            require(all(v["Loss"] == 0 for v in by_parent.values())
                    and all(by_native[k]["Loss"] <= old_native[k]["Loss"] for k in by_native)
                    and all(not np.any((distance <= t) & (union > t)) for t in rr.THRESHOLDS), "coverage or U contract")
            if arm == "O1":
                require(all(by_native[f"{reg}@{t}"]["Loss"] == 0 for reg in "EJ" for t in (2,3)), "strict native mask")
            require(abs(score["J_Cover_at_2"] * 100 - scoring[arm]["counts"]["J2_max_percent"]) <= 1e-8,
                    "J2 search-family bound")
            p2g = cKDTree(gt).query(world[sel], workers=1, eps=0)[0]
            g2p = cKDTree(world[sel]).query(gt, workers=1, eps=0)[0]
            require(abs(float((p2g.mean()+g2p.mean())/2)-score["CD_L1_mm"]) <= 1e-8, "CD directions")
            arrays.update({arm+"_P_to_G":p2g, arm+"_G_to_P":g2p})
            tails = {}
            for reg, region in (("E", ~ref["a_is_j"]), ("J", ref["a_is_j"])):
                ix, mass = tail_weights(old, ref, region)
                new_delta = distance[ix] - old[ix]
                arrays.update({f"{arm}_{reg}_tail_ids":ix, f"{arm}_{reg}_tail_weights":mass})
                tails[reg] = dict(signed_mm=float(np.average(new_delta, weights=mass)),
                                  positive_mm=float(np.average(np.maximum(new_delta, 0), weights=mass)))
            rear = record["after"]
            tail = {f"P{pct}":float(np.partition(rear, (pct*8192+99)//100-1)[(pct*8192+99)//100-1])
                    for pct in (50,90,95,99)}
            tail.update(mean=float(rear.mean()), maximum=float(rear.max()))
            rows[LABELS[arm]] = dict(dense=score,severe_geometry=severe,native_transfer=by_native,
                                     parent_transfer=by_parent,fixed_tail=tails,reverse=tail,
                                     CD_P_to_G_mm=float(p2g.mean()),CD_G_to_P_mm=float(g2p.mean()),
                                     duplicate_coordinates=8192-len(np.unique(world[sel], axis=0)))
    return rows, arrays


def process(q, out, monitor):
    """All count atoms are frozen before the first new geometry score."""
    files, rows, counts_index = {}, [], []
    new_cases = q["cases"]
    metric = pilot.load_bound(q["metric"], "rr_fold_metric")
    scorer = pilot.load_bound(q["scorer"], "rr_fold_scorer")
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    monitor["install"]()

    def publish(name, data):
        monitor["check"]()
        result = single.publish(out, name, data)
        files[name] = result
        return result

    precursor = read(q["pilot_result"])
    evidence = read(q["pilot_audit"])
    require(evidence["status"] == "PASS_FORMAL_READONLY_C001_PILOT_FREEZE"
            and evidence["pilot_json"] == q["pilot_result"] and evidence["arrays"] == q["pilot_arrays"],
            "C001 reuse audit")
    all_cases = [q["reuse_case"], *new_cases]
    t0 = time.monotonic()
    for idx, case in enumerate(all_cases):
        monitor["check"]()
        cid = case["case"]["case_id"]
        with np.load(BytesIO(exact(case["case"]["reference"])), allow_pickle=False) as f:
            ref = {k:f[k] for k in ("a_is_j","a_weights")}
        c, atoms = select_case(case, ref, q["historical_risk"][cid])
        if idx == 0:
            with np.load(BytesIO(exact(q["pilot_arrays"])), allow_pickle=False) as saved:
                require(all(np.array_equal(v,saved[k]) for k,v in atoms.items()), "C001 count reuse")
            for arm in ARMS:
                for field, value in precursor["arms"][arm]["counts"].items():
                    require(value == c[arm][field], "C001 counter reuse")
            identity = q["pilot_arrays"]
        else:
            identity = publish(f"{idx:03d}_counts.npz", raw_npz(atoms))
        counts_index.append(dict(case_id=cid, cases_reused=idx==0, counts=c, atoms=identity))
    for arm in ARMS:
        total = sum(r["counts"][arm]["k"] + r["counts"][arm]["rejected_occupied"] for r in counts_index)
        require(total == q["historical_mate_low"][arm], "historical fold mate-low count")
    count_time = time.monotonic()-t0
    barrier = publish("counts_freeze.json", single.json_bytes(counts_index))
    frozen_index = json.loads(stored(out,"counts_freeze.json",barrier))
    require(len(frozen_index)==len(all_cases),"all count rows frozen")
    with tarfile.open(fileobj=BytesIO(exact(q["archive"])),mode="r:gz") as archive:
        t0=time.monotonic()
        for idx, (case, data) in enumerate(zip(all_cases, frozen_index, strict=True)):
            monitor["check"]()
            cid = case["case"]["case_id"]
            require(cid==data["case_id"],"count freeze order")
            if idx==0:
                continue
            package = stored(out, f"{idx:03d}_counts.npz", data["atoms"])
            with np.load(BytesIO(package),allow_pickle=False) as f:
                selections = {arm:f[arm+"_selected_ids"] for arm in ARMS}
            donors, ref, a2, gt, norm = case_inputs(case,archive,metric)
            normalized = np.concatenate([d["prediction"] for d in donors])
            arrays, scores = {}, {}
            for arm, ids in selections.items():
                result, distance = rr.score_selection(pilot,scorer,metric,*donors,ids,ref,a2,gt,norm)
                arrays.update({arm+"_world":metric.world_points(normalized[ids],norm),arm+"_normalized":normalized[ids],
                               arm+"_A1":distance})
                scores[arm] = dict(score=result,counts=data["counts"][arm])
            atoms = publish(f"{idx:03d}_scored.npz",raw_npz(arrays))
            publish(f"{idx:03d}_score.json",single.json_bytes(dict(case_id=cid,atoms=atoms,arms=scores)))
        score_time=time.monotonic()-t0
        t0=time.monotonic()
        for idx, (case, data) in enumerate(zip(all_cases, frozen_index, strict=True)):
            monitor["check"]()
            cid=case["case"]["case_id"]
            if idx==0:
                with np.load(BytesIO(exact(q["pilot_arrays"])),allow_pickle=False) as f:
                    count_data = {k:f[k] for k in f.files}
                score_atoms, scores = count_data, precursor["arms"]
                scores = {arm:dict(v,counts=data["counts"][arm]) for arm,v in scores.items()}
            else:
                with np.load(BytesIO(stored(out,f"{idx:03d}_counts.npz",data["atoms"])),allow_pickle=False) as f:
                    count_data={k:f[k] for k in f.files}
                name=f"{idx:03d}_score.json"
                saved=json.loads(stored(out,name,files[name]))
                require(saved["case_id"]==cid,"scored case identity")
                with np.load(BytesIO(stored(out,f"{idx:03d}_scored.npz",saved["atoms"])),allow_pickle=False) as f:
                    score_atoms={k:f[k] for k in f.files}
                scores=saved["arms"]
            values, diag = audit_case(case,archive,metric,count_data,score_atoms,scores,reused=idx==0)
            identity=publish(f"{idx:03d}_diagnostics.npz",raw_npz(diag))
            rows.append(dict(case_id=cid,source_id=case["case"]["source_id"],reused=idx==0,
                             results=values,diagnostics=identity))
    rows_sha=publish("audited_case_ledger.jsonl",b"".join(single.json_bytes(row) for row in rows))
    draws=np.load(BytesIO(exact(q["bootstrap"])),allow_pickle=False)
    baseline = {case["case"]["case_id"]:read(case["result"])["results"] for case in all_cases}
    summary=publish("fold_summary.json",single.json_bytes(summarize(rows,baseline,q["source_ids"],draws)))
    audit_time=time.monotonic()-t0
    return dict(files=[dict(name=name,**record) for name,record in files.items()],ledger=rows_sha,
                summary=summary,phases_s=dict(count=count_time,score=score_time,audit=audit_time),
                new_scores=2*len(new_cases),independent_new_scores=2*len(new_cases),reuse_scores=2,
                cases=len(rows),forward=0,updates=0)


def summarize(rows, baseline, sources, draws):
    require(draws.shape==(2000,len(sources)) and draws.dtype.kind in "iu"
            and np.all((draws>=0)&(draws<len(sources))), "bootstrap index")
    groups=[[row for row in rows if row["source_id"]==source] for source in sources]
    require(all(len(g)==5 for g in groups) and sum(map(len,groups))==len(rows),"source balance")
    comparisons = [("O-RR","O1"),("F-RR","F"),("O-RR","N"),("O-RR","S"),
                   ("F-RR","N"),("F-RR","S"),("O-RR","F"),("O-RR","F-RR")]

    def arm(row, name):
        return row["results"][name] if name in row["results"] else baseline[row["case_id"]][name]

    paired={}
    for left,right in comparisons:
        stats={}
        for key in rows[0]["results"][left]["dense"]:
            multiplier=100 if "Cover@" in key or "Cover_at" in key or key=="far20" else 1
            x=np.array([np.mean([arm(row,left)["dense"][key]-arm(row,right)["dense"][key]
                                 for row in g])*multiplier for g in groups])
            loo=(x.sum()-x)/(len(x)-1)
            stats[key]=dict(mean=float(x.mean()),by_source=x.tolist(),
                           CI95=np.percentile(np.mean(x[draws],axis=1),(2.5,97.5)).tolist(),
                           LOO=[float(loo.min()),float(loo.max())],
                           positive=int((x>0).sum()),negative=int((x<0).sum()),zero=int((x==0).sum()))
        severe=[{r["case_id"] for r in rows if arm(r,a)["severe_geometry"]} for a in (left,right)]
        stats["severe"]=dict(new=sorted(severe[0]-severe[1]),rescued=sorted(severe[1]-severe[0]),
                             common=sorted(severe[0]&severe[1]),total_delta=len(severe[0])-len(severe[1]))
        paired[left+" minus "+right]=stats
    loss={a:{key:[float(np.mean([r["results"][a]["native_transfer"][key]["Loss"] for r in g])) for g in groups]
              for key in rows[0]["results"][a]["native_transfer"]} for a in LABELS.values()}
    return dict(source_ids=sources,paired=paired,native_loss_pp_by_source=loss)


def main():
    started=time.monotonic()
    parser=argparse.ArgumentParser()
    for k in ("request","request-sha256","authorization","authorization-sha256"):
        parser.add_argument("--"+k,required=True)
    a=parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode,"isolated interpreter")
    req=Path(a.request).resolve()
    raw=req.read_bytes()
    require(pilot.sha(raw)==a.request_sha256,"request SHA256 mismatch")
    auth=Path(a.authorization).read_bytes()
    require(pilot.sha(auth)==a.authorization_sha256 and json.loads(auth)==dict(scope=SCOPE,
            request_sha256=a.request_sha256,explicit_user_authorization=True),"separate full-fold authorization")
    q=json.loads(raw)
    names=[q["reuse_case"]["case"]["case_id"],*[x["case"]["case_id"] for x in q["cases"]]]
    require(q["scope"]==SCOPE and q["single_attempt"] is True and q["automatic_retry"] is False
            and names[0]==single.CASE and len(set(names))==len(names)==105 and names==q["case_ids"]
            and len(q["source_ids"])==21 and set(q["historical_risk"])==set(names),"fixed 105-case scope")
    require(q["runtime"]==dict(executable=str(Path(sys.executable).resolve()),
            python=sys.version.split()[0],numpy=np.__version__,scipy=single.scipy.__version__,
            psutil=single.psutil.__version__),"bound CPU runtime")
    limits=q["limits"]
    require(limits["ram_bytes"]>=8*single.GIB and limits["disk_bytes"]>=4*single.GIB
            and 0<limits["seconds"]<=1800-q["prior_seconds_reserved"]
            and 0<limits["rss_bytes"]<=2*single.GIB and 0<limits["output_bytes"]<=2*single.GIB,
            "resource contract")
    out=Path(q["output"])
    require(out.is_absolute() and out.resolve()==out and out.parent==req.parent and not out.exists(),"fresh output")
    all_cases=[q["reuse_case"],*q["cases"]]
    require(all(x["case"]["fold"]=="C" for x in all_cases),"Fold C only")
    records=[*q["sources"],*q["anchors"],q["metric"],q["scorer"],q["archive"],q["bootstrap"],
             q["pilot_audit"],q["pilot_arrays"],q["pilot_result"]]
    records.extend(r for c in all_cases for r in (c["case"]["point_file"],c["case"]["reference"],c["result"],c["arrays"]))
    bound={Path(r["path"]):r for r in records}
    for m in (sys.modules[__name__],single,rr,audit,pilot,single.previous_audit):
        exact(bound[Path(m.__file__).resolve()])
    for r in {Path(x["path"]):x for x in q["anchors"]}.values():
        exact(r)
    names=["failure.json","completion.json","counts_freeze.json","audited_case_ledger.jsonl","fold_summary.json"]
    names.extend(f"{i:03d}_{suffix}" for i in range(1,105) for suffix in ("counts.npz","scored.npz","score.json"))
    names.extend(f"{i:03d}_diagnostics.npz" for i in range(105))
    writable={out/(name+suffix) for name in names for suffix in ("",".tmp")}
    with np.load(BytesIO(raw_npz({"primer":np.zeros(1,np.uint8)})),allow_pickle=False) as probe:
        require(probe["primer"].size==1,"NPZ runtime")
    single.resources(out,limits)
    out.mkdir()
    done=threading.Event()
    peak=0

    def check():
        nonlocal peak
        elapsed=time.monotonic()-started
        peak=max(peak,single.psutil.Process().memory_info().rss)
        require(elapsed<limits["seconds"] and peak<=limits["rss_bytes"],"wall clock or RSS limit")
        require(single.shutil.disk_usage(out.parent).free>=limits["disk_bytes"],"disk reserve")
        size=sum(p.stat().st_size for p in out.iterdir() if p.is_file())
        require(size<=limits["output_bytes"],"output byte cap")

    def monitor():
        while not done.wait(.5):
            try:
                check()
            except Exception as error:
                try:
                    single.publish(out,"failure.json",single.json_bytes(dict(reason=str(error),request_sha256=a.request_sha256)))
                finally:
                    os._exit(2)

    worker=threading.Thread(target=monitor,daemon=True)
    worker.start()
    try:
        result=process(q,out,dict(check=check,install=lambda:single.guard(bound,out,writable)))
        check()
        single.publish(out,"completion.json",single.json_bytes(dict(status="FOLDC_COMPLETE_AWAITING_FORMAL_FREEZE",
             request_sha256=a.request_sha256,total_s=time.monotonic()-started,peak_rss_bytes=peak,**result)))
    except Exception as error:
        single.publish(out,"failure.json",single.json_bytes(dict(reason=str(error),request_sha256=a.request_sha256)))
        raise
    finally:
        done.set()
        worker.join()


if __name__=="__main__":
    main()

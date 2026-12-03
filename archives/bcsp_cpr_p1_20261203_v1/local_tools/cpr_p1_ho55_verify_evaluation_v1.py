"""Independently verify the saved HO label evaluation without raw-volume reads."""
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np


def verify(done):
    raw=done.read_bytes()
    c=json.loads(raw)
    root=done.parent
    rows=c["rows"]
    assert c["status"]=="HO55_LABEL_EVALUATION_COMPLETE_AWAITING_FREEZE"
    assert len(rows)==len({r["case_id"] for r in rows})==55
    assert len(c["sources"])==11 and not (root/"failure.json").exists()
    assert c["new_forward"]==c["training"]==c["CA_label_reads"]==c["complete_reallocated_output_scores"]==0
    assert {p.name for p in root.iterdir()}=={"attempt.json","completion.json",*(r["case_id"]+".npz" for r in rows)}
    audit_path=Path(c["visible_audit"]["path"])
    a_raw=audit_path.read_bytes()
    assert hashlib.sha256(a_raw).hexdigest()==c["visible_audit"]["sha256"]
    a=json.loads(a_raw)
    assert c["sources"]==list(dict.fromkeys(r["source_id"] for r in a["rows"]))
    assert [r["case_id"] for r in rows]==a["case_order"]
    counts=defaultdict(lambda:defaultdict(lambda:np.zeros(7,np.float64)))
    support=defaultdict(list)
    ap_data=defaultdict(list)
    geometry=[]
    label_bytes=0
    for row,frozen in zip(rows,a["rows"],strict=True):
        cid=row["case_id"]
        source=row["source_id"]
        assert source==frozen["source_id"] and row["k"]==frozen["k"]
        p=root/(cid+".npz")
        blob=p.read_bytes()
        rr=row["artifact"]
        assert str(p)==rr["path"] and p.resolve()==p and len(blob)==rr["bytes"]
        assert hashlib.sha256(blob).hexdigest()==rr["sha256"]
        label_bytes+=len(blob)
        score_rec=frozen["files"]["scores"]
        sp=Path(score_rec["path"])
        sr=sp.read_bytes()
        assert len(sr)==score_rec["bytes"] and hashlib.sha256(sr).hexdigest()==score_rec["sha256"]
        with np.load(p,allow_pickle=False) as lab,np.load(sp,allow_pickle=False) as score:
            f=score["F"]; k=int(score["GD_k"])
            aa,rr,bb,yy,f20=(lab[x] for x in ("a","r","b","y","far20"))
            line=np.sort(aa[8192:])[7782]+.5
            assert row["line"]==line==float(lab["line"])
            np.testing.assert_array_equal(rr,aa>line)
            np.testing.assert_array_equal(bb,lab["d1"]<=3.)
            np.testing.assert_array_equal(yy,rr&~bb)
            np.testing.assert_array_equal(f20,aa>20.)
            assert int(np.count_nonzero(yy[f]))==row["opportunities"][0]
            support[source].append(min(409,row["opportunities"][0]))
            ap_data[source].append((yy[f],score["y_rank"][1,f],score["B0_B5"][f,2]))
            labels=("GD_policy",*a["control_order"])
            t=np.vstack((score["GD_T"],score["controls_T"]))
            l=np.vstack((score["GD_L"],score["controls_L"]))
            for i,name in enumerate(labels):
                dt,ins=t[i,:k],l[i,:k]
                independent=[k, np.count_nonzero(yy[dt]),np.count_nonzero(bb[dt]),
                             np.count_nonzero(rr[ins]),np.count_nonzero(f20[ins]),
                             math.fsum(aa[dt]),math.fsum(aa[ins])]
                np.testing.assert_allclose(independent,row["matched"][name],atol=1e-10,rtol=1e-12)
                counts[name][source]+=independent
            n=int(lab["deletion_A1_count"])
            w=lab["deletion_area"]
            is_j=np.unpackbits(lab["deletion_is_J"],count=n).astype(bool)
            start,end,native=[np.unpackbits(lab["deletion_"+x],axis=1,count=n).astype(bool)
                              for x in ("F","retained","N")]
            lost=start&~end
            assert row["matched"]["GD_policy"][2]>0 or not lost.any()
            assert not (end&~start).any() and np.count_nonzero(is_j)==row["E_J_faces"][1]
            for name,mask in (("loss_pp",lost),("N_F_shared_loss_pp",lost&native),
                              ("N_covered_already_missing_in_F_pp",native&~start)):
                vals=[100*math.fsum(w[region&m])/math.fsum(w[region])
                      for region in (~is_j,is_j) for m in mask]
                np.testing.assert_allclose(vals,row["deletion"][name],atol=1e-10,rtol=1e-12)
                if name=="loss_pp":
                    geometry.append(vals)
    assert label_bytes==c["label_bytes"]
    np.testing.assert_allclose(np.mean(geometry,axis=0),c["deletion_mean_pp"],atol=1e-10)
    np.testing.assert_allclose(np.max(geometry,axis=0),c["deletion_max_pp"],atol=1e-10)
    sources=sorted(c["sources"])
    for name,group in counts.items():
        for source in sources:
            np.testing.assert_allclose(group[source],c["matched_by_source"][name][source]["counts"],rtol=1e-12)
        mat=np.stack([group[src] for src in sources])
        nonzero=mat[:,0]>0
        total=mat.sum(axis=0)
        macro=(mat[nonzero,1:5]/mat[nonzero,0,None]).mean(axis=0)
        micro=total[1:5]/total[0]
        eligible=np.array([sum(support[s]) for s in sources])
        g=c["matched"][name]["metrics"]
        np.testing.assert_allclose(macro,list(g["source_macro"].values()),rtol=1e-12)
        np.testing.assert_allclose(micro,list(g["row_micro"].values()),rtol=1e-12)
        np.testing.assert_allclose((mat[eligible>0,1]/eligible[eligible>0]).mean(),g["opportunity_recall"],rtol=1e-12)
    def ap(values,truth):
        edges,inverse=np.unique(values,return_inverse=True)
        hits=np.bincount(inverse,weights=truth,minlength=len(edges))[::-1]
        mass=np.bincount(inverse,minlength=len(edges))[::-1]
        return float(np.dot(hits,np.cumsum(hits)/np.cumsum(mass))/hits.sum()) if 0<hits.sum()<len(truth) else None
    for source,batch in ap_data.items():
        truth,gd,b2=[np.concatenate(v) for v in zip(*batch,strict=True)]
        for name,value in (("GD",gd),("B2",b2)):
            got=ap(value,truth)
            target=c["source_readouts"][source][name]["y_AP"]["AP"]
            assert got is None and target is None or math.isclose(got,target,abs_tol=1e-12)
    gd=c["matched"]["GD_policy"]["metrics"]
    print(json.dumps(dict(completion_sha256=hashlib.sha256(raw).hexdigest(),cases=len(rows),
          groups=c["group_status"],decision=c["scientific_decision_pending_freeze"],GD=gd,
          y_AP_gain=c["source_AP_pairs"]["GD-B2"]["y_AP"]["point"],
          matched_safe_gain=c["matched_pairs"]["B2"]["SafePrec"]["point"],
          support_increment=c["support_increment_supported"],elapsed=c["elapsed_s"],
          max_EJ_loss=max(c["deletion_max_pp"]),mean_EJ_loss_max=max(c["deletion_mean_pp"]),
          failed_atoms=[g for g in c["gates"] if g["status"]=="FAIL"])))


if __name__=="__main__":
    verify(Path(sys.argv[1]).resolve(strict=True))

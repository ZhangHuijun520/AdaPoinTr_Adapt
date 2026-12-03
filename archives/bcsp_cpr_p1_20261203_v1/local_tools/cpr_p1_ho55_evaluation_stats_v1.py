"""Independent-source summaries and the preregistered HO gates."""
import numpy as np
from scipy.stats import rankdata, spearmanr


RATES = ("SafePrec","SupportFDR","InsertFAR","InsertFar20")
SEED = 2026120207


def discrimination(truth, value):
    p=int(truth.sum())
    n=len(truth)
    out=dict(prevalence=p/n,AP=None,AUROC=None,AP_minus_prevalence=None)
    if not 0<p<n:
        return out
    idx=np.argsort(-value,kind="stable")
    edges=np.r_[np.flatnonzero(value[idx][1:]!=value[idx][:-1]), n-1]
    tp=np.cumsum(truth[idx])[edges]
    ap=float(np.sum(np.diff(tp,prepend=0)*tp/(edges+1))/p)
    auc=float((rankdata(value)[truth].sum()-p*(p+1)/2)/(p*(n-p)))
    return dict(prevalence=p/n,AP=ap,AUROC=auc,AP_minus_prevalence=ap-p/n)


def calibration(truth, p):
    bins=np.minimum(9,(p*10).astype(int))
    gap=np.bincount(bins,weights=p-truth,minlength=10)
    return dict(Brier=float(np.mean((p-truth)**2)),ECE=float(np.abs(gap).sum()/len(truth)))


def readouts(cases, methods, arms):
    inside=np.stack([s["F"] for s,l in cases])
    outer=np.stack([np.setdiff1d(np.arange(16384),f,assume_unique=True) for f in inside])
    labels={k:np.stack([l[k] for s,l in cases]) for k in ("r","b","y","a","far20")}
    def select(x,ids):
        return np.take_along_axis(x,ids,axis=1).ravel()
    result={}
    for method in methods:
        if method in arms:
            index=arms.index(method)
            fields=[np.stack([s[k][index] for s,l in cases]) for k in ("y_rank","p_r","p_b","a_hat")]
            y,r,b,a=fields
            vals=(y,r,1-b,-a)
        else:
            col=np.stack([s["B0_B5"][:,int(method[1])] for s,l in cases])
            vals=(col,col,col,-col)
        x={}
        for field,t,s,i in zip(("y_AP","r_AP","non_support_AP","insert_AP"),
                               (labels["y"],labels["r"],~labels["b"],~labels["r"]),
                               vals,(inside,inside,inside,outer),strict=True):
            x[field]=discrimination(select(t,i),select(s,i))
        if method in arms:
            diff=np.abs(a-labels["a"])
            corr=spearmanr(a.ravel(),labels["a"].ravel()).statistic
            far=a>20
            true=labels["far20"]
            x.update(MAE_mm=float(diff.mean()),MAE_log=float(np.abs(np.log1p(a)-np.log1p(labels["a"])).mean()),
                     Spearman=float(corr) if np.isfinite(corr) else None,R=calibration(labels["r"].ravel(),r.ravel()),
                     B=calibration(labels["b"].ravel(),b.ravel()),
                     far20_recall=float((far&true).sum()/true.sum()) if true.any() else None,
                     far20_FPR=float((far&~true).sum()/(~true).sum()) if (~true).any() else None,
                     per_case_median_mm= list(map(float,np.median(diff,axis=1))),
                     per_case_max_mm=list(map(float,np.max(diff,axis=1))))
        result[method]=x
    return result


def compare(values, source_ids):
    actual=[(s,float(values[s])) for s in source_ids if values[s] is not None]
    if not actual:
        return dict(n=0,point=None,CI=None,LOO_min=None,LOO_max=None,positive=0,sources=[],indices=[])
    src,val=zip(*actual)
    y=np.asarray(val)
    idx=np.random.Generator(np.random.PCG64(SEED)).integers(0,len(y),size=(2000,len(y)))
    loo=(y.sum()-y)/(len(y)-1) if len(y)>1 else []
    return dict(n=len(y),point=float(y.mean()),CI=np.quantile(y[idx].mean(1),[.025,.975]).tolist(),
                LOO_min=float(min(loo)) if len(loo) else None,LOO_max=float(max(loo)) if len(loo) else None,
                positive=int(np.count_nonzero(y>0)),sources=list(src),indices=idx.tolist())


def evaluate(rows, source_readouts, core):
    sources=sorted(source_readouts)
    if len(sources)!=11 or any(sum(r["source_id"]==s for r in rows)!=5 for s in sources):
        raise ValueError("HO statistics source balance")
    groups=[[r for r in rows if r["source_id"]==source] for source in sources]
    def counts(delegate):
        return np.array([[delegate(r) for r in g] for g in groups],dtype=np.float64)
    opp=counts(lambda r:r["opportunities"][0])
    idx=np.random.Generator(np.random.PCG64(SEED)).integers(0,11,size=(2000,11))
    def aggregate(d):
        return dict(metrics=core.aggregate(d,opp),CI=core.bootstrap(d,opp,idx))
    matched_keys=tuple(rows[0]["matched"])
    cm={name:counts(lambda row:row["matched"][name]) for name in matched_keys}
    fixed={n:{b:aggregate(counts(lambda r:r["fixed"][n][b]))
              for b in ("81","245","409")} for n in rows[0]["fixed"]}
    matched={n:aggregate(d) for n,d in cm.items()}
    policies={n:aggregate(counts(lambda r:r["policies"][n])) for n in rows[0]["policies"]}
    def by_source(matrix):
        src=matrix.sum(1)
        out={}
        for name,v,o in zip(sources,src,opp,strict=True):
            k=int(v[0])
            out[name]=dict(counts=v.tolist(),metrics=dict(zip(RATES,(v[1:5]/k).tolist() if k else [None]*4)),
                           opportunity=int(np.minimum(409,o).sum()),
                           opportunity_recall=float(v[1]/np.minimum(409,o).sum()) if o.sum() else None,
                           distance_gain_mm=float((v[5]-v[6])/k) if k else None)
        return out
    match_source={n:by_source(d) for n,d in cm.items()}
    pairs={}
    for name in matched_keys:
        if name=="GD_policy":
            continue
        pairs[name]={}
        for metric in (*RATES,"distance_gain_mm"):
            a,b=match_source["GD_policy"],match_source[name]
            def get(row):
                return row["distance_gain_mm"] if metric=="distance_gain_mm" else row["metrics"][metric]
            data={s:get(a[s])-get(b[s]) if get(a[s]) is not None and get(b[s]) is not None else None for s in sources}
            pairs[name][metric]=compare(data,sources)
    ap_keys=("y_AP","r_AP","insert_AP","non_support_AP")
    source_pairs={}
    for a,b in (("GD","B2"),("GD","G"),("Full","GH"),("Full","GD"),("Full","Hperm"),("GH","G")):
        source_pairs[a+"-"+b]={}
        for k in ap_keys:
            d={}
            for s,sr in source_readouts.items():
                x,z=sr[a][k]["AP"],sr[b][k]["AP"]
                d[s]=None if x is None or z is None else x-z
            source_pairs[a+"-"+b][k]=compare(d,sources)
    support={k:source_pairs["GD-B2"][k]["n"] for k in ap_keys[:3]}
    losses=counts(lambda r:r["deletion"]["loss_pp"])
    loss_mean=losses.mean((0,1)).tolist()
    loss_max=losses.max((0,1)).tolist()
    gates=[]
    def atom(group,key,observed,threshold,passed,unit="ratio"):
        gates.append(dict(gate_id=group,key=key,applicable=True,observed=observed,threshold=threshold,
                          unit=unit,status="PASS" if passed else "FAIL"))
    def ge(group,key,v,b,unit="ratio"):
        atom(group,key,v,f">={b}",v is not None and v>=b,unit)
    def le(group,key,v,b,unit="ratio"):
        atom(group,key,v,f"<={b}",v is not None and v<=b,unit)
    def positive(group,key,v,unit="ratio"):
        atom(group,key,v,">0",v is not None and v>0,unit)
    def ci_lower(t):
        return t["CI"][0] if t["CI"] is not None else None
    for name,n in support.items():
        ge("P1-1",name,n,8,"sources")
    gd=matched["GD_policy"]["metrics"]
    ci=matched["GD_policy"]["CI"]
    ge("P1-1","opportunity_sources",gd["opportunity_sources"],8,"sources")
    info=source_pairs["GD-B2"]
    y=info["y_AP"]
    ge("P1-3","y_AP_increment",y["point"],.05)
    positive("P1-3","y_AP_CI_lower",ci_lower(y))
    positive("P1-3","y_AP_LOO_min",y["LOO_min"])
    ge("P1-3","y_AP_strict_positive",y["positive"],8,"sources")
    for k in ("r_AP","insert_AP"):
        ge("P1-3",k+"_increment",info[k]["point"],0)
    def fixed_rate(arm,key):
        return fixed[arm]["409"]["metrics"]["source_macro"][key]
    ge("P1-3","fixed409_safe_increment",fixed_rate("GD","SafePrec")-fixed_rate("B2","SafePrec"),0)
    for typ in ("source_macro","row_micro"):
        for name,limit in zip(RATES,(.90,.05,.05,.01),strict=True):
            test=ge if name=="SafePrec" else le
            test("P1-5",typ+"_"+name,gd[typ][name],limit)
    positive("P1-5","distance_gain_mm",gd["distance_gain_mm"],"mm")
    positive("P1-5","distance_gain_CI_lower_mm",ci["distance_gain_mm"]["interval"][0],"mm")
    ge("P1-5","opportunity_recall",gd["opportunity_recall"],.20)
    le("P1-5","no_action_bootstrap",ci["no_action_draws"]/2000,.01)
    ge("P1-6","mean_k",gd["mean_k"],82,"rows")
    ge("P1-6","active_sources",gd["active_sources"],8,"sources")
    ge("P1-6","active_cases",gd["active_cases"],33,"cases")
    ge("P1-6","opportunity_sources",gd["opportunity_sources"],8,"sources")
    t=pairs["B2"]["SafePrec"]
    ge("P1-7","safe_vs_B2",t["point"],.03)
    positive("P1-7","safe_vs_B2_CI_lower",ci_lower(t))
    positive("P1-7","safe_vs_B2_LOO_min",t["LOO_min"])
    ge("P1-7","safe_vs_B2_strict_positive",t["positive"],6,"sources")
    for name in RATES[1:]:
        le("P1-7",name+"_vs_B2",pairs["B2"][name]["point"],0)
    le("P1-7","support_vs_Risk-only",pairs["Risk-only"]["SupportFDR"]["point"],0)
    ge("P1-7","safe_vs_Risk-only",pairs["Risk-only"]["SafePrec"]["point"],0)
    for i,(mean,maximum) in enumerate(zip(loss_mean,loss_max,strict=True)):
        name=("E" if i<4 else "J")+"@"+str((.5,1,2,3)[i%4])
        le("P1-8",name+"_mean",mean,.50,"pp")
        le("P1-8",name+"_max",maximum,2.00,"pp")
    atom("P1-8","independent_bitmap_match",55,"all 55",all(r["deletion"]["verified"] for r in rows),"cases")
    atom("P1-8","zero_support_deletion_implies_zero_loss",True,"true",all(
        r["matched"]["GD_policy"][2]>0 or not any(r["deletion"]["loss_pp"]) for r in rows))
    for b in ("GD","Hperm"):
        z=source_pairs["Full-"+b]["y_AP"]
        ge("P1-9",b+"_y_AP",z["point"],.02)
        positive("P1-9",b+"_CI_lower",ci_lower(z))
        positive("P1-9",b+"_LOO_min",z["LOO_min"])
        ge("P1-9",b+"_positive",z["positive"],8,"sources")
        ge("P1-9",b+"_fixed409_safe",fixed_rate("Full","SafePrec")-fixed_rate(b,"SafePrec"),0)
        le("P1-9",b+"_fixed409_support",fixed_rate("Full","SupportFDR")-fixed_rate(b,"SupportFDR"),0)
    support_cmp=pairs["No-support-screen"]
    supp=support_cmp["SupportFDR"]
    support_increment=bool(supp["point"] is not None and supp["CI"] is not None and supp["point"]<0
        and supp["CI"][1]<0 and support_cmp["SafePrec"]["point"]>=0)
    group_status={g:"PASS" if all(x["status"]=="PASS" for x in gates if x["gate_id"]==g) else "FAIL"
                  for g in sorted({x["gate_id"] for x in gates})}
    if group_status["P1-1"]=="FAIL":
        decision="SUPPORT_INSUFFICIENT"
    elif any(group_status[g]=="FAIL" for g in ("P1-3","P1-5","P1-6","P1-7","P1-8")):
        decision="NO_ADVANCE"
    else:
        decision="REVIEW_READY_H_SUPPORTED" if group_status["P1-9"]=="PASS" else "REVIEW_READY_PROBE_ONLY"
    strata={}
    for defect in ("bilateral","frontoorbital","parietotemporal","random_1","random_2"):
        sub=[r for r in rows if r["case_id"].split("__")[-1]==defect]
        count=np.array([r["matched"]["GD_policy"] for r in sub])[:,None,:]
        strata[defect]=core.aggregate(count,np.array([[r["opportunities"][0]] for r in sub]))
    return dict(group_status=group_status,gates=gates,scientific_decision_pending_freeze=decision,
                support_increment_supported=support_increment,source_readouts=source_readouts,
                source_AP_pairs=source_pairs,matched=matched,matched_by_source=match_source,
                matched_pairs=pairs,fixed=fixed,frozen_policies=policies,deletion_mean_pp=loss_mean,
                deletion_max_pp=loss_max,bootstrap_indices=idx.tolist(),bootstrap_sources=sources,
                defect_strata=strata)

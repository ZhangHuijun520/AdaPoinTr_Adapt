"""Bind the already authorized d3 scope without reading label volume bytes."""
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import sys

import numpy as np


ROOT=Path(__file__).resolve().parents[1]
P1=ROOT/"outputs"/"bcsp_cpr_p1_20261202_v2"
A3=P1/"a3_rt205_readonly_readiness_v1"
HO=A3/"ho_visible_preparation_v1"/"request_and_transport_v1"
CA=A3/"ca_visible_preparation_v1"/"ca_supervision_screen_v1"
AUDIT="864329523a885627381dece1638743215716dc3991c333411e98482c0dc00c69"
VISIBLE="84a7a673aa92bf5e2ff7362d719cb82ed332a2e49ff3436343898babcf67d82d"
ASSETS="c84057059812338588e55460af6f3b97cb319e5f4286069139b6ea859f8b1642"


def synthetic(calc,stats,core):
    p=np.arange(16384)
    f=p[:8192]
    rates=dict(a=p.astype(float),b=p%2==0,r=p%4<2,y=(p%4==1),far20=p>20)
    t=np.r_[[1,3,4],np.full(406,-1)]
    l=np.r_[[8192,8193,8194],np.full(406,-1)]
    cnt,donors=calc["case_count"](t,l,3,f,rates)
    assert cnt[:5]==[3,1,1,2,3] and [d[:2] for d in donors]==[[3,0],[0,3]]
    assert calc["case_count"](np.full(409,-1),np.full(409,-1),0,f,rates)[0]==[0]*7
    world=np.zeros((8192,3)); world[0,0]=2
    ref=dict(A1=np.array([[2.5,0,0],[2.5,0,0]]),A1_area=np.array([1.,2.]),
             A1_is_J=np.array([False,True]))
    result,_=calc["deletion_geometry"](world,np.arange(8192),np.array([0]),ref,False)
    assert result["loss_pp"]==[100,100,100,0]*2
    t=np.array([True,False,False,True])
    report=stats["discrimination"](t,np.array([1.,1.,0.,0.]))
    assert report["AP"]==report["AUROC"]==report["prevalence"]==.5
    assert stats["discrimination"](np.ones(4,bool),np.ones(4))["AP"] is None
    s=[f"s{i:02}" for i in range(11)]
    z=stats["compare"](dict.fromkeys(s,.1),s)
    assert z["positive"]==11 and z["n"]==11 and len(z["indices"])==2000 and z["CI"][0]>0
    dummy=[82,82,0,0,0,164,0]
    methods=("B0","B1","B2","B3","B4","B5","G","GD","GH","Full","Hperm","Risk-only")
    matched={key:dummy for key in ("GD_policy",*methods,"No-support-screen")}
    fixed={n:dict.fromkeys(("81","245","409"),dummy) for n in methods}
    rows=[dict(case_id=f"{source}__{defect}",source_id=source,opportunities=[82,82,82,82],
               matched=matched,fixed=fixed,policies={n:dummy for n in ("G","GD","GH","Full")},
               deletion=dict(loss_pp=[0]*8,verified=True))
          for source in s for defect in ("bilateral","frontoorbital","parietotemporal","random_1","random_2")]
    sr={source:{name:{axis:{"AP":(.7 if name=="GD" else .5)}
                 for axis in ("y_AP","r_AP","insert_AP","non_support_AP")}
                 for name in methods} for source in s}
    summary=stats["evaluate"](rows,sr,core)
    assert summary["group_status"]["P1-3"]=="PASS" and summary["group_status"]["P1-7"]=="FAIL"
    return ["k/padding/membership/counts","closed balls at threshold","AP ties and single class",
            "source bootstrap","atomic preregistered gates"]


def main():
    here=Path(__file__).resolve().parent
    entry=here/"cpr_p1_ho55_evaluate_once_v1.py"
    stats_path=here/"cpr_p1_ho55_evaluation_stats_v1.py"
    calc=runpy.run_path(str(entry))
    stats=runpy.run_path(str(stats_path))
    rec,read,need,emit=(calc[k] for k in ("record","json_record","need","emit"))
    source_path=CA/"CPR_P1_CA50_supervision_policy_request_v1.json"
    sources=json.loads(source_path.read_bytes())
    core=calc["load"](sources["scoring_core"],"frozen_CA_metrics")
    tests=synthetic(calc,stats,core)
    audit=rec(HO/"CPR_P1_HO55_visible_formal_post_execution_freeze_audit_v1.json")
    visible=rec(HO/"CPR_P1_HO55_visible_execution_request_v1.json")
    need(audit["sha256"]==AUDIT and visible["sha256"]==VISIBLE,"audited visible identities")
    a,v=read(audit),read(visible)
    assets_file=rec(A3/"CPR_P1_RT205_local_assets_v2.json")
    need(assets_file["sha256"]==ASSETS,"frozen split carrier")
    assets=read(assets_file)
    roles=assets["split"]["roles"]
    labels=read(assets["scopes"]["train_manifest"])
    by_case={r["case_id"]:r for r in labels["cases"]}
    need(len(by_case)==315 and [len(roles[x]) for x in ("RT","CA","HO")]==[42,10,11] and
         len(set(roles["RT"]+roles["CA"]+roles["HO"]))==63,"original split")
    baseline=read(v["evidence"]["baseline"])
    lock=read(v["evidence"]["CA_lock"])
    need(lock["baseline"]=="B2" and lock["config"]==51 and lock["arm"]=="GD","locked confirmatory rule")
    rows=[]
    proofs=[]
    for vr in v["rows"]:
        cid=vr["case_id"]
        r=by_case[cid]
        proof=read(r["proof"])
        need(r["source_id"]==vr["source_id"]==proof["source_id"] and vr["source_id"] in roles["HO"] and
             proof["case_id"]==cid and r["point"]==vr["point"] and proof["ordered_target_byte_match"] and
             proof["normalization"]==vr["frame"] and proof["source_point_sha256"]==vr["point"]["sha256"],
             "frozen label manifest joins visible case")
        raw={}
        for key in ("defective","implant"):
            frozen=proof["raw"][key]
            p=Path(frozen["path"])
            need(p.resolve(strict=True)==p and p.is_file(),"frozen label path exists")
            raw[key]=dict(frozen,bytes=p.stat().st_size)
        rows.append(dict(case_id=cid,source_id=vr["source_id"],**raw,affine_sha256=proof["affine_sha256"],
                         reference_expectation={k:proof[k] for k in ("E_area_mm2","J_area_mm2")}))
        proofs.append(r["proof"])
    need([r["case_id"] for r in rows]==a["case_order"] and list(dict.fromkeys(r["source_id"] for r in rows))==roles["HO"],
         "HO 55 identities and 11 source order")
    frozen_notes=read(rec(CA/"ca_policy_aggregation_from_frozen50_v1"/"CA50_policy_formal_readonly_freeze_audit_v1.json"))
    eval_dir=HO/"d3_label_evaluation_v1"
    need(not eval_dir.exists() and shutil.disk_usage(HO).free>=16*2**30,"fresh local evaluation path")
    eval_dir.mkdir()
    receipt=eval_dir/"HO55_label_evaluation_CPU_contract_v1.json"
    emit(receipt,dict(status="ARTIFICIAL_HO_D3_CONTRACT_PASS",tests=tests,label_volume_reads=0,
                      HO_cases=55,raw_label_paths=110,split_carrier=assets_file,visible_audit=audit))
    mods={k:sources[k] for k in ("reader","metrics","pilot","kernel","timing")}
    mods.update(counts=sources["scoring_core"],stats=rec(stats_path))
    q=dict(schema="bcsp-cpr-p1-ho55-d3-evaluation-v1",
           created_bjt=datetime.now(timezone(timedelta(hours=8))).isoformat(),
           entry=rec(entry),python=v["python"],visible_audit=audit,visible_request=visible,
           frozen_plan=assets["scopes"]["plan"],train_manifest=assets["scopes"]["train_manifest"],
           role_lock=assets_file,CA_lock=v["evidence"]["CA_lock"],CA_audit_status=frozen_notes["status"],
           RT_main_baseline="B2",RT_baseline_evidence=v["evidence"]["baseline"],proofs=proofs,
           rows=rows,modules=mods,CPU_test=rec(receipt),
           output=str(eval_dir/"once_HO55_label_evaluation_v1"),
           limits=dict(wall_seconds=900,rss_bytes=8*2**30,output_bytes=1024*2**20),
           counts=dict(visible_cases=55,new_forward=0,training=0,CA_labels=0,full_cloud_scores=0,
                       matched_comparators=715,delete_geometry_cases=55))
    qr=eval_dir/"CPR_P1_HO55_label_evaluation_request_v1.json"
    emit(qr,q)
    qa=eval_dir/"CPR_P1_HO55_label_evaluation_user_authorization_v1.json"
    emit(qa,dict(request_sha256=rec(qr)["sha256"],explicit_user_authorization=True))
    print(json.dumps(dict(request=rec(qr),authorization=rec(qa),tests=tests)))


if __name__=="__main__":
    main()

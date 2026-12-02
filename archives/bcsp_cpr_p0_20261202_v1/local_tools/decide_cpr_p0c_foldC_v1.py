"""Apply CPR v2 C-fold gates only after the formal independent audit passes."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1] / "outputs/bcsp_cpr_p0_20261202_v2"
REQUEST = ROOT / "p0c_foldC_pending_request_v1/CPR_P0c_FoldC_O1_F_execution_request_v1.json"
AUDIT = ROOT / "p0c_foldC_formal_freeze_audit_v1/formal_freeze_receipt_v1.json"
RID = "dc68857d9dc82b0ba5dc8616647bb226130085c4f560a8185363ee758988881f"


def record(path):
    b = path.read_bytes()
    return dict(path=str(path), bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def read(path):
    return json.loads(path.read_bytes())


def exact(binding):
    p = Path(binding["path"])
    if record(p) != binding:
        raise ValueError("Frozen evidence mismatch: "+str(p))
    return p


def main():
    if record(REQUEST)["sha256"] != RID:
        raise ValueError("Request hash mismatch")
    q = read(REQUEST)
    audit = read(AUDIT)
    if audit["status"] != "PASS_FORMAL_CPR_P0C_FOLD_C_READONLY_FREEZE" or audit["request_sha256"] != RID:
        raise ValueError("Awaiting formal independent freeze audit")
    if (audit["cases"],audit["new_cases"],audit["reused_cases"],audit["scoring_rows"],audit["model_forwards"]) != (105,104,1,525,0):
        raise ValueError("Invalid audit count")
    out = Path(q["output"])
    done = read(out/"completion.json")
    if done["summary"] != audit["score_summary"] or not audit["source_summaries_recomputed"]:
        raise ValueError("Independent summary evidence mismatch")
    plan = exact(q["plan"])
    s = read(exact(audit["score_summary"]))
    ledger = [json.loads(line) for line in exact(done["case_ledger"]).read_bytes().splitlines()]
    cases = {r["case_id"]:r for r in ledger}
    if list(cases) != q["case_ids"] or len(cases) != len(ledger):
        raise ValueError("Case identity mismatch")
    atoms = []

    def add(branch, gate, compare, metric, val, direction, bound):
        ok = {">=": lambda:val>=bound, "<=": lambda:val<=bound, ">": lambda:val>bound,
              "==":lambda:val==bound}[direction]()
        atoms.append(dict(branch=branch,gate=gate,comparison=compare,metric=metric,actual=val,
                          direction=direction,threshold=bound,passed=bool(ok),denominator="21 sources (5 cases each)"
                          if "sources" in metric or not metric.startswith("severe_") else "105 cases",
                          evidence_sha256=audit["score_summary"]["sha256"]))

    def gain(branch, key, gate, margin):
        x=s["paired"][key]["J_Cover_at_2"]
        for m,v,op,n in (("J_Cover_at_2_pp",x["mean"],">=",margin),
                         ("strict_positive_sources",x["improved_sources"],">=",14),
                         ("CI95_lower_pp",x["CI95"][0],">",0),
                         ("LOO_min_pp",x["LOO"][0],">",0)):
            add(branch,gate,key,m,v,op,n)

    def protect(branch,key,g4,g5):
        x=s["paired"][key]
        for metric,op,k in [
            ("E_P95_mm","<=",.25),("J_P95_mm","<=",.25),("CD_L1_mm","<=",.25),
            ("reverse_A2_P95_mm","<=",.5),("far20","<=",.25),("E_Cover_at_2",">=",-.5),
            *[(f"{r}_Cover_at_{t}",">=",-.5) for r in "EJ" for t in (1,3)]
        ]:
            units="_pp" if metric=="far20" or "Cover" in metric else ""
            add(branch,g4,key,metric+units,x[metric]["mean"],op,k)
        z=x["severe"]
        add(branch,g5,key,"severe_total_delta",z["left"]-z["right"],"<=",0)
        add(branch,g5,key,"severe_new",len(z["new"]),"<=",1)

    for a,limit in (("N",2.),("S",1.)):
        key="U_minus_"+a
        add("capacity","BOUND",key,"J_Cover_at_2_pp",s["union_J2_capacity"][key]["mean"],">=",limit)
    for a,margin in (("N",2.),("S",1.)):
        for branch in ("O1","F"):
            key=branch+"_minus_"+a
            gain(branch,key,"G3",margin)
            protect(branch,key,"G4","G5")
    gain("O1","O1_minus_F","G6",1.)
    protect("O1","O1_minus_F","G6_geometry","G6_severe")
    for t in ("2.0","3.0"):
        for r in ("E","J"):
            l=s["native_transitions"]["F"][t][r]["Loss"]
            add("F","F_loss","F_minus_N",f"{r}_Loss_at_{t}_pp",l["mean"],"<=",1.)
            exact_native=[v["transfers"]["O1"][t][r]["Loss"] for v in ledger]
            if any(x!=0 for x in exact_native):
                raise ValueError("Contradiction with exact native-mask audit")
    def passed(branch):
        return all(x["passed"] for x in atoms if x["branch"]==branch)
    upper_ok, opass, fpass = (passed(k) for k in ("capacity","O1","F"))
    positive = sum(r["transfers"]["O1"]["2.0"]["J"]["Gain"]>0 for r in ledger)
    if not upper_ok:
        status, path = "CAPACITY_BOUND_NO_ADVANCE", None
    elif opass:
        status,path = "C_PASSES_D_REPLICATION_REVIEW_O1", "O1"
    elif fpass:
        status,path = "C_PASSES_D_REPLICATION_REVIEW_SIMPLE_FUSION", "F"
    else:
        status,path = ("FEASIBLE_BUT_INSUFFICIENT" if positive else "SEARCH_NO_ADVANCE"), None
    risk={}
    for k,x in s["paired"].items():
        severe=x["severe"]
        sides=k.split("_minus_")
        risk[k]=dict(severe,changed={case_id:{arm:{m:cases[case_id]["results"][arm]["dense"][m] for m in
            ("E_P95_mm","J_Cover_at_2","far20")} for arm in sides} for case_id in severe["new"]+severe["rescued"]})
    result=dict(status=status,D_replication_path=path,D_execution_authorized=False,
                request=record(REQUEST),plan=record(plan),audit=record(AUDIT),source_summary=audit["score_summary"],
                contracts=dict(G0="PASS",G1="PASS",G2_O1="PASS",G7="NOT_APPLICABLE_O1_F",G8="PASS"),
                gates=atoms,upper_capacity_pass=upper_ok, O1_advances=opass,F_advances=fpass,
                J2_positive_legal_O1_cases=positive,comparison_details=s["paired"],severe=risk,
                expanded_layers_executed=False,scope="C-fold development, frozen candidate rows, target-aware O1")
    dst=ROOT/"p0c_foldC_decision_v1"
    dst.mkdir()
    with (dst/"CPR_P0c_FoldC_preregistered_decision_v1.json").open("x",encoding="utf-8") as fh:
        json.dump(result,fh,ensure_ascii=False,indent=2,allow_nan=False)
    print(json.dumps(dict(status=status,D=path,capacity=upper_ok,O1=opass,F=fpass,positive=positive,
                          failed=[a for a in atoms if not a["passed"]]),ensure_ascii=True))


if __name__=="__main__":
    main()


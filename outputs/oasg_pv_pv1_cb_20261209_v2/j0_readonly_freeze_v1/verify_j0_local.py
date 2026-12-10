"""Verify local PV1-CB evidence and emit the J0 receipt to stdout."""
import collections
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile

workspace = Path(__file__).resolve().parents[3]
pv = workspace / "outputs/oasg_pv_mq_20261208_v2"
backup = Path("E:/ResearchBackups/AdaPoinTr/OASG_PV_MQ/2026-12-09_archive_v1")


def pin(path):
    path = Path(path)
    sha = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            sha.update(block)
    return dict(path=path.as_posix(), bytes=path.stat().st_size, sha256=sha.hexdigest())


def exact(v):
    r = pin(v["path"])
    assert (r["bytes"], r["sha256"]) == (v["bytes"], v["sha256"]), v["path"]
    return r


def load(path):
    return json.loads(Path(path).read_bytes())


def rows(path):
    return [json.loads(x) for x in Path(path).read_bytes().splitlines()]


def git(*args):
    return subprocess.run(["git", "-C", str(workspace/"work/PoinTr"), *args],
                          capture_output=True, check=True).stdout.decode().strip()


def audit_fold(fold, assets, ck, refs):
    fl = fold.lower()
    home = pv/f"fold{fl}_pair_contract_v1"
    training = {k:pin(home/f"PV_MQ_FOLD{fold}_{k}_v1.json")
                for k in ("order","exposure","pair_contract","training_rows")}
    order, exposure, roster = [load(training[k]["path"]) for k in ("order","exposure","training_rows")]
    train = {r["case_id"]:r for r in roster}
    assert len(train)==len(roster)==315 and set(train)==set(order["case_ids"])
    assert len({r["source_id"] for r in roster})==63
    assert all(len(r[k])==64 for r in roster for k in ("sha256","d8_row_bytes_sha256","g8_row_bytes_sha256"))
    batches, drops = [], []
    for ep, row in enumerate(order["epochs"]):
        assert row["epoch"]==ep and len(row["batches"])==39 and len(row["dropped"])==3
        case_ids = [c for batch in row["batches"] for c in batch]+row["dropped"]
        assert all(len(batch)==8 for batch in row["batches"]) and len(set(case_ids))==315 and set(case_ids)==set(train)
        batches.extend((ep,i,batch) for i,batch in enumerate(row["batches"]))
        drops.extend(row["dropped"])
    exposure_counts = collections.Counter(c for _,_,batch in batches for c in batch)
    assert len(batches)==3900 and sum(exposure_counts.values())==31200 and len(drops)==300
    assert exposure_counts==exposure["per_arm"]["by_case"]
    overlap = [c for c,r in train.items() if r["br_ho_overlap"]]
    assert sum(exposure_counts[c] for c in overlap)==exposure["per_arm"]["br_ho_exposures"]
    for arm in ("M8","T8"):
        label = f"{arm}_{fold}"
        folder = pv/f"{arm.lower()}_{fl}_training_preparation_v1/post_training_freeze_audit_v1"
        log, audit = folder/"metrics.jsonl", next(folder.glob("*formal*.json"))
        events = rows(log)
        assert len(events)==3900
        for step, ((ep,i,cids),r) in enumerate(zip(batches,events),1):
            assert (r["step"],r["epoch"],r["batch"],r["case_ids"],r["source_ids"],r["optimizer_step_committed"])==(
                step,ep,i,cids,[train[c]["source_id"] for c in cids],True),(label,step)
        cp, ap = pin(backup/"checkpoints"/ck[label]["local_file"]), pin(audit)
        assert (cp["bytes"],cp["sha256"],ap["sha256"])==(ck[label]["bytes"],ck[label]["sha256"],ck[label]["audit_sha256"])
        refs[label] = dict(checkpoint=cp, training_audit=ap, train_log=pin(log), steps=3900, exposures=31200,
                           role="primary" if arm=="M8" else "secondary",
                           archive_geometry="PASS", current_device_replay="PENDING_P0", resources="PENDING_P4")
    scorer = {k:exact(v) for k,v in assets["scorer"].items()}
    evidence = {k:exact(assets[k]) for k in ("case_index","bootstrap_indices","scoring_request","scoring_audit","prediction_audit")}
    sa, pa = [load(evidence[k]["path"]) for k in ("scoring_audit","prediction_audit")]
    for field,asset in (("case_index_sha256","case_index"),("prediction_audit_sha256","prediction_audit"),
                        ("bootstrap_sha256","bootstrap_indices"),("request_sha256","scoring_request")):
        assert sa[field]==evidence[asset]["sha256"]
    script = [pin(x) for x in Path(evidence["scoring_audit"]["path"]).parent.glob("audit*.py")]
    evidence["independent_audit_script"], = [s for s in script if s["sha256"]==sa["script_sha256"]]
    dev = {r["case_id"]:r for r in load(evidence["case_index"]["path"])["cases"]}
    assert len(dev)==105 and not set(train)&set(dev)
    assert sorted(collections.Counter(r["source_id"] for r in dev.values()).values())==[5]*21
    pred = {k:exact(v) for k,v in assets["downloaded"].items()}
    members = {m["name"]:m for m in pa["archive_members"]}
    seen = set()
    with tarfile.open(pred["predictions.tar.gz"]["path"],"r|gz") as tar:
        for m in tar:
            expected = members[m.name]
            assert m.isfile() and m.name not in seen and m.size==expected["bytes"]
            assert hashlib.sha256(tar.extractfile(m).read()).hexdigest()==expected["sha256"]
            seen.add(m.name)
    assert len(seen)==211 and seen==set(members)
    score_pin = exact(assets["scored_assets"]["model_scores.jsonl"])
    p_rows = load(pred["prediction_manifest.json"]["path"])["rows"]
    s_rows = rows(score_pin["path"])
    scores = {(r["arm"],r["case_id"]):r for r in s_rows}
    assert len(s_rows)==len(p_rows)==210
    assert set(scores)=={(arm,c) for arm in ("M8","T8") for c in dev}
    assert {(r["arm"],r["case_id"]) for r in p_rows}==set(scores)
    for r in p_rows:
        c = dev[r["case_id"]]
        score = scores[r["arm"],r["case_id"]]
        assert r["member"]==members[r["member"]["name"]]
        assert (score["prediction_sha256"],score["reference_sha256"],r["input_sha256"])==(
            r["member"]["sha256"], c["reference"]["sha256"], c["point_file"]["sha256"])
        assert score["source_id"]==r["source_id"]==c["source_id"]
    return dict(training=training,scorer=scorer,evidence=evidence,prediction=pred,score_rows=score_pin,
                train_cases=315,train_sources=63,dev_cases=105,dev_sources=21,verified_archive_members=211,
                br_ho_training_overlap=len(overlap),br_ho_training_exposures=exposure["per_arm"]["br_ho_exposures"])


def main():
    up, head = git("rev-parse","upstream/master"), git("rev-parse","HEAD")
    files = ("models/AdaPoinTr.py","models/Transformer_utils.py","cfgs/PCN_models/AdaPoinTr.yaml",
             "extensions/chamfer_dist/__init__.py","utils/misc.py","tools/runner.py","LICENSE")
    source = dict(local_head=head,cached_upstream=up,files={f:dict(upstream_blob=git("rev-parse",f"{up}:{f}"),
                local_head_blob=git("rev-parse",f"HEAD:{f}"),working=pin(workspace/"work/PoinTr"/f)) for f in files},
                upstream_diff=git("diff","--numstat",up,"--",*files),uncommitted_diff=git("diff","--numstat","HEAD","--",*files))
    assets = load(pv/"pv_mq_diag_v1/diag0_readonly_freeze_v1/asset_freeze_v1.json")
    ck = load(backup/"checkpoints/checkpoint_manifest_v1.json")["files"]
    refs = {}
    folds = {f:audit_fold(f,assets["folds"][f],ck,refs) for f in "CD"}
    impl = backup/"inherited_code"
    wrapper = pin(impl/"parent_sources/extensions/chamfer_dist/__init__.py/__init__.py")
    helpers = [pin(impl/f"{f}/implementation/preflight_helper/bcsp_artificial_gpu_preflight_v3.py") for f in "CD"]
    workers = [pin(x) for f in "CD" for x in (impl/f"{f}/worker").glob("*.py")]
    return dict(status="J0_LOCAL_EVIDENCE_FROZEN",source=source,folds=folds,references=refs,
                chamfer=dict(import_name="extensions.chamfer_dist",
                             historical_path="/home/jovyan/adapointr_work/PoinTr/extensions/chamfer_dist/__init__.py",
                             archived_wrapper=wrapper,helpers=helpers,workers=workers,required="chamfer is None; Torch cdist"),
                pending=["Pin PCN immutable source in isolated P0", "Check live import paths and CUDA",
                         "Bind actual train payloads to the frozen row hashes", "Replay reference checkpoints on current device"],
                counts=dict(model_calls=0, checkpoint_loads=0, new_scores=0, server_calls=0, train_payloads_rehashed=0))


if __name__=="__main__":
    print(json.dumps(main(),indent=2))

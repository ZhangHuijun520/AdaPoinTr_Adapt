"""Guarded end-to-end synthetic fold and frozen production scope tests."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
import cpr_p0_core_v1 as core

import cpr_rr_p0_foldC_once_v1 as fold
from verify_cpr_rr_p0_c001_once_v1 import test as pilot_fixture, record


def verify(root):
    pilot_fixture(root)
    prior = fold.read(record(root / "normal_request.json"))
    bind=prior["binding"]
    metric=fold.pilot.load_bound(bind["assets"]["metrics"],"fixture_fold_metric")
    n,s,ref,_,norm,_=fold.pilot.load_case(bind,fold.single.CASE)
    world=metric.world_points(np.concatenate((n["prediction"],s["prediction"])),norm)
    graph=core.build_graph(world,ref["a_centers"])
    with np.load(prior["parent_arrays"]["path"],allow_pickle=False) as z:
        augmented={k:z[k] for k in z.files}
    for arm,ids in (("N",np.arange(8192)),("S",np.arange(8192,16384)),
                    ("O1",augmented["ids_O1"]),("F",augmented["ids_F"])):
        augmented["distance_"+arm]=metric.nearest(ref["a_centers"],world[ids])
    expanded=root/"expanded_parent.npz"
    np.savez_compressed(expanded,**augmented,csr_faces=graph.faces,csr_inside2=graph.inside2)
    base = dict(case=prior["binding"]["case"], members=prior["binding"]["members"],
                result=prior["parent_result"], arrays=record(expanded))
    reuse = root / "test_run"
    result, atoms = [record(reuse / name) for name in ("pilot.json", "arrays.npz")]
    frozen = root / "fixture_freeze.json"
    fold.pilot.save(frozen, dict(status="PASS_FORMAL_READONLY_C001_PILOT_FREEZE",
                                 pilot_json=result, arrays=atoms))
    historical = fold.read(result)["arms"]
    cases, risks = [], {}
    for i in range(10):
        current = deepcopy(base)
        cid = fold.single.CASE if i == 0 else f"synthetic_{i:03d}"
        current["case"].update(case_id=cid, source_id=f"fixture:{i//5}")
        source = fold.read(base["result"])
        source.update(case_id=cid,array_sha256=base["arrays"]["sha256"])
        p = root / f"parent_{i}.json"
        fold.pilot.save(p, source)
        current["result"] = record(p)
        risks[cid] = {a:[historical[a]["counts"]["h"],historical[a]["counts"]["h"]
                        - historical[a]["counts"]["rejected_supported"]] for a in fold.ARMS}
        cases.append(current)
    boot = root/"boot.npy"
    np.save(boot,np.random.default_rng(10).integers(0,2,size=(2000,2)))
    q = dict(cases=cases[1:],reuse_case=cases[0], metric=prior["binding"]["assets"]["metrics"],
             scorer=prior["binding"]["assets"]["scorer"],archive=prior["binding"]["archive"],
             pilot_result=result,pilot_arrays=atoms,pilot_audit=record(frozen),
             historical_risk=risks,source_ids=["fixture:0","fixture:1"],bootstrap=record(boot),
             historical_mate_low={a:10*(historical[a]["counts"]["k"]
                 +historical[a]["counts"]["rejected_occupied"]) for a in fold.ARMS})
    output = root/"synthetic_fold"
    output.mkdir()
    descriptor = root/"fold_fixture.json"
    fold.pilot.save(descriptor,q)
    child = """
import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import cpr_rr_p0_foldC_once_v1 as m
from io import BytesIO
q=json.loads(Path(sys.argv[2]).read_bytes())
out=Path(sys.argv[3])
with m.np.load(BytesIO(m.raw_npz({'primer':m.np.zeros(1)})),allow_pickle=False) as z:
    assert z['primer'].size==1
def paths(obj):
    if isinstance(obj,dict):
        if set(('path','bytes','sha256')) <= obj.keys(): yield obj['path']
        for item in obj.values(): yield from paths(item)
    if isinstance(obj,list):
        for item in obj: yield from paths(item)
files=['counts_freeze.json','audited_case_ledger.jsonl','fold_summary.json']
files += [f'{i:03d}_{s}' for i in range(1,10) for s in ('counts.npz','score.json','scored.npz')]
files += [f'{i:03d}_diagnostics.npz' for i in range(10)]
def check():
    if (out/'001_scored.npz').exists():
        assert len(json.loads((out/'counts_freeze.json').read_bytes()))==10
install=lambda:m.single.guard(paths(q),out,{out/(f+s) for f in files for s in ('','.tmp')})
print(json.dumps(m.process(q,out,dict(check=check,install=install))))
"""
    run=subprocess.run([sys.executable,"-I","-B","-c",child,str(Path(__file__).resolve().parent),
                        str(descriptor),str(output)],capture_output=True,timeout=90)
    assert run.returncode==0,run.stderr.decode(errors="replace")
    done=json.loads(run.stdout)
    assert done["new_scores"]==done["independent_new_scores"]==18 and done["reuse_scores"]==2
    assert done["cases"]==10 and done["forward"]==done["updates"]==0
    assert not (output/"000_scored.npz").exists()
    for row in done["files"]:
        identity = record(output/row["name"])
        assert identity["sha256"] == row["sha256"] and identity["bytes"] == row["bytes"]
    assert len(json.loads((output/"fold_summary.json").read_bytes())["paired"])==8
    assert len((output/"audited_case_ledger.jsonl").read_bytes().splitlines())==10
    # Two face weights straddle the 5% cutoff, making the first row fractional.
    ref = dict(a_weights=np.array([8.,92.]))
    ids, w = fold.tail_weights(np.array([2.,1.]),ref,np.array([True,True]))
    np.testing.assert_array_equal(ids,[0])
    np.testing.assert_array_equal(w,[5])
    return dict(synthetic_cases=10,new_scores=18,independent_scores=18,C001_fixture_reused_scores=2,paired_groups=8)


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as temp:
        print(json.dumps(verify(Path(temp).resolve())))

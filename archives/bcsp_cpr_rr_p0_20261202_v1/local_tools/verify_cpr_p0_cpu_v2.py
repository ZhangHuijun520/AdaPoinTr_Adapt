"""Artificial CPU-only CPR-P0 contracts, including the actual isolated entry."""
from datetime import datetime, timedelta, timezone
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import unittest

import numpy as np
import psutil
import scipy

DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DIR))
import cpr_p0_core_v1 as core
import cpr_p0_pilot_v2 as pilot


def record(path):
    path = path.resolve()
    raw = path.read_bytes()
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def npz(**fields):
    output = io.BytesIO()
    np.savez(output, **fields)
    return output.getvalue()


class Checks(unittest.TestCase):
    def test_thresholds_and_unique_faces(self):
        centers = np.array([[0,0,0],[2,0,0],[2.000001,0,0],[3,0,0],[3.000001,0,0]])
        g = core.build_graph(centers[:1], centers)
        np.testing.assert_array_equal(g.row(0,0), [0,1])
        np.testing.assert_array_equal(g.row(0,1), [0,1,2,3])

    def test_zero_owners_remain_dynamic(self):
        points = np.array([[0,0,0],[0,0,0],[10,0,0],[10,0,0]], float)
        centers = points[[0,2]]
        g = core.build_graph(points, centers)
        w = core.weights_pp(np.array([2.,9.]), np.array([True,False]))
        n = core.counts_for(g, np.array([True,True,False,False]),len(centers))
        first = core.effect(g,n,n>0,0,2,w)
        self.assertIsNotNone(first)
        copy = n.copy()
        for j,(ids,counts) in enumerate(first[1]):
            copy[j,ids] = counts
        self.assertIsNone(core.effect(g,copy,n>0,1,3,w))
        np.testing.assert_array_equal(n, [[2,0],[2,0]])

    def test_two_swap_trap_by_enumeration(self):
        # N0 guards A, N1 guards B; S0 offers B+new, S1 guards A.
        graph = core.Graph(np.array([0,1,2,4,5]),np.array([0,1,1,2,0]),np.ones(5,bool))
        weights = core.weights_pp(np.ones(3), np.array([False,False,True]))
        selection, counts, trace = core.search(graph,weights,np.zeros(4),np.arange(2),layer=1,children=1,floor=1)
        np.testing.assert_array_equal(selection, [0,1])
        self.assertEqual(trace["stop"],"no_accept")
        candidates = [(i,j) for i in (0,2) for j in (1,3)]
        valid = [core.counts_for(graph, np.isin(np.arange(4),ids),3)[0]>0 for ids in candidates]
        self.assertEqual(max((weights[0] @ cov) for cov in valid if cov[:2].all()),100)

    def test_mixed_slot_quotas(self):
        core.validate_selection(np.array([0,4,2,6]),2,4,2,1)
        with self.assertRaisesRegex(ValueError,"paired"):
            core.validate_selection(np.array([0,4,2,6]),1,4,2,1)
        core.validate_selection(np.array([0,1,4,2]),3,4,2,1)
        with self.assertRaisesRegex(ValueError,"variable"):
            core.validate_selection(np.array([0,1,4,5]),3,4,2,1)

    def test_risk_order_and_strict_far(self):
        r = np.concatenate([np.arange(8192) / 400, [20.,20.00001]])
        near,far,rank,cap = core.risk_flags(r,8192)
        self.assertEqual(rank,7783)
        self.assertEqual(cap,211)
        self.assertEqual(far[-2:].tolist(),[False,True])
        self.assertGreaterEqual(near[:8192].sum(),rank)

    def test_fps_and_random_ties(self):
        np.testing.assert_array_equal(core.fps(np.zeros((8,3)),4),[0,1,2,3])
        ids=np.array([0,2,5,7])
        x=core.random_match(ids,"C","fixture",1,children=2)
        np.testing.assert_array_equal(x,core.random_match(ids,"C","fixture",1,children=2))
        self.assertEqual((x>=4).sum(),2)
        core.validate_selection(x,1,4,2,1)

    def test_empty_partition(self):
        with self.assertRaisesRegex(ValueError,"partition"):
            core.weights_pp(np.ones(2),np.ones(2,bool))

    def test_numeric_replay_guard(self):
        with self.assertRaisesRegex(ValueError,"historical endpoint"):
            pilot.check_historical({"severe_geometry":False,"coarse":{"E_Cover_at_2":.2},"dense":{}},
                                   {"severe_geometry":False,"coarse":{"E_Cover_at_2":.21},"dense":{}})


def fixture(out):
    root = DIR.parent
    scorer_p = root/"outputs/bcsp_oasg_20261124_v1/p4_cpu_scoring_v1/oasg_ba_d_score_v1.py"
    metric_p = root/"outputs/cranial_bcsp_geov1_20261024/blue_pair_eval_v1/bcsp_eval_metrics_v1.py"
    scorer = pilot.load_bound(record(scorer_p),"fixture_scorer")
    metric = pilot.load_bound(record(metric_p),"fixture_metric")
    n_pts = np.zeros((8192,3), np.float32)
    # N retains both original patches; S contributes a third patch.
    n_pts[4096:] = [10,0,0]
    s_pts = n_pts.copy()
    s_pts[0] = [20,0,0]
    grid = np.array([[0.,0,0],[10.,0,0],[20.,0,0]])
    ref = dict(a_centers=grid,a_weights=np.array([2.,3.,7.]),a_is_j=np.array([False,True,True]),
               a_axes=np.zeros(3,np.int64),affine=np.eye(3),origin=np.zeros(3))
    refp = out/"fixture_ref.npz"
    refp.write_bytes(npz(**ref))
    pt = out/"fixture_points.npz"
    pt.write_bytes(npz(implant=s_pts,partial=n_pts))
    qpts = n_pts[::32].copy()
    common = dict(coarse=qpts, S=qpts.copy(), delta=np.zeros_like(qpts),parent_index=np.arange(8192)//32,token_index=np.arange(256))
    arrays = {arm:dict(common,prediction=p) for arm,p in (("N",n_pts),("S",s_pts))}
    ap = out/"fixture_predictions.tar.gz"
    member = {}
    with tarfile.open(ap,"x:gz") as tar:
        for arm,arr in arrays.items():
            b = npz(**arr)
            attr = tarfile.TarInfo(f"{arm}.npz")
            attr.size = len(b)
            tar.addfile(attr,io.BytesIO(b))
            member[arm] = dict(name=attr.name,bytes=len(b),sha256=pilot.sha(b),
                               arrays_sha256={k:pilot.sha(v.tobytes()) for k,v in arr.items()})
    norm = dict(center=[1.,2.,3.],scale=1.25)
    ref["a_centers"] = metric.world_points(ref["a_centers"],norm)
    refp.write_bytes(npz(**ref))
    a2 = metric.a2_reference(ref)[0]
    gt = metric.world_points(s_pts,norm)
    frozen_scores = {arm:pilot.original_score(scorer,metric,v,ref,a2,gt,norm)[0] for arm,v in arrays.items()}
    result = {}
    root = DIR.parent
    p0a = root/"outputs/bcsp_cpr_p0_20261202_v2/p0a_local_readonly_v1/CPR_P0a_asset_delta_freeze_receipt_v1.json"
    raw = p0a.read_bytes()
    assert pilot.sha(raw) == "56bbd5b22f8fd705ae088087656411899390373b132a6e27c77b4b3ac3f5352d"
    assets = json.loads(raw)["folds"]
    for f,cid in pilot.PILOTS.items():
        old = [json.loads(line) for line in pilot.exact(assets[f]["score_outputs"]["model_scores.jsonl"]).splitlines()]
        historical = [r for r in old if r["arm"] in ("N", "S")]
        assert len(historical) == 210
        for stage in ("coarse", "dense"):
            keysets = {frozenset(r[stage]) for r in historical}
            assert len(keysets) == 1, (f, stage, "historical schema drift")
            expected, = keysets
            for arm, row in frozen_scores.items():
                assert set(row[stage]) == expected, (f, stage, arm, sorted(set(row[stage]) ^ expected))
            for arm in ("N", "S"):
                frozen_scores[arm][stage] = {key:frozen_scores[arm][stage][key] for key in sorted(expected)}

        hp=out/f"fixture_historical_{f}.jsonl"
        hp.write_text("".join(json.dumps(dict(value,case_id=cid,arm=arm))+"\n" for arm,value in frozen_scores.items()),encoding="utf-8")
        result[f] = dict(assets=dict(archive=record(ap),scorer=record(scorer_p),metrics=record(metric_p)),
                         score_outputs={"model_scores.jsonl":record(hp)},
                         cases=[dict(case=dict(case_id=cid,reference=record(refp),point_file=record(pt),
                                               normalization=norm),members=member)])
    p0a = out/"fixture_p0a.json"
    pilot.save(p0a,dict(status="PASS_CPR_P0A_LOCAL_READONLY_ASSET_DELTA",folds=result))
    return dict(schema="bcsp-cpr-p0b-pair-v1",cases=pilot.PILOTS,single_attempt=True,automatic_retry=False,
                runtime=dict(executable=str(Path(sys.executable).resolve()),python=sys.version.split()[0],
                             numpy=np.__version__,scipy=scipy.__version__,psutil=psutil.__version__),
                entry=record(DIR/"cpr_p0_pilot_v2.py"),core=record(DIR/"cpr_p0_core_v1.py"),p0a=record(p0a),
                deadline=(datetime.now(timezone.utc)+timedelta(minutes=12)).isoformat(),
                limits=dict(seconds_each=180,rss_bytes=2*2**30,output_bytes=2**28,disk_free_bytes=24*2**30),
                output=str(out/"artificial_only"))


def entry_regression(out):
    q=fixture(out)
    req, auth = out/"fixture_request.json", out/"fixture_authorization.json"
    h=pilot.save(req,q)
    ah=pilot.save(auth,dict(request_sha256=h,explicit_user_authorization=True,scope="CPR_P0B_FIXED_TWO_CASES_ONCE"))
    cmd=[sys.executable,"-I","-B",q["entry"]["path"],"--request",str(req),"--request-sha256",h,
         "--authorization",str(auth),"--authorization-sha256",ah]
    def invoke(args,expected,log):
        r=subprocess.run(args,capture_output=True,timeout=80)
        (out/log).write_bytes(r.stdout+r.stderr)
        if expected is None:
            if r.returncode != 0:
                raise RuntimeError(r.stderr.decode(errors="replace"))
        elif r.returncode == 0 or expected not in r.stderr:
            raise ValueError(f"expected specific rejection in {log}")
    bad=cmd.copy()
    bad[bad.index(h)]="0"*64
    invoke(bad,b"request SHA256 mismatch","reject_bad_hash.log")
    invoke(cmd+["--worker","C"],b"claim.json","reject_direct_worker.log")
    assert not Path(q["output"]).exists()
    invoke(cmd,None,"artificial_run.log")
    dest=Path(q["output"])
    done=json.loads((dest/"completion.json").read_bytes())
    for f in pilot.PILOTS:
        raw=(dest/f/"case_result.json").read_bytes()
        scored=json.loads(raw)
        assert done["cases"][f]["result_sha256"]==pilot.sha(raw)
        assert scored["full_cpu_scores"]==11 and scored["transfers"]["O1"]["2.0"]["J"]["Gain"]>0
        assert all(scored["transfers"][arm][t][r]["Loss"]==0
                   for arm in pilot.ORACLES for t in ("2.0","3.0") for r in "EJ")
        assert scored["array_sha256"]==record(dest/f/"arrays.npz")["sha256"]
    invoke(cmd,b"output already exists","reject_duplicate_run.log")
    return dict(artificial_cases=2,artificial_score_rows=22,historical_schema_folds=["C","D"],historical_schema_rows=420,rejected=["bad hash","direct worker","duplicate run"])


if __name__=="__main__":
    out=Path(sys.argv[1]).resolve()
    out.mkdir(exist_ok=False)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Checks))
    if not result.wasSuccessful():
        raise SystemExit(1)
    checks=entry_regression(out)
    pilot.save(out/"CPU_contract_receipt_v1.json",dict(status="PASS_CPR_P0_CPU_CONTRACTS",
               unit_tests=result.testsRun,entry=checks,real_cases=0,model_forward=0,optimizer_steps=0,
               sources={n:record(DIR/n) for n in ("cpr_p0_core_v1.py","cpr_p0_pilot_v2.py",Path(__file__).name)}))
    print("PASS_CPR_P0_CPU_CONTRACTS", flush=True)


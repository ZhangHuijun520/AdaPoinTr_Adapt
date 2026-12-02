"""Artificial GR-c regression for strict gates, replay, budgets and file scope."""

from fractions import Fraction
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import cpr_gr_p0_foldC_bounds_once_v1 as entry
import numpy as np
from verify_cpr_gr_p0_c001_once_v2 import fixture


def verify(root):
    rows = [
        dict(source_id=f"s{i}", E05_upper=entry.encode(Fraction(19, 200)),
             E05_S=entry.encode(Fraction(1, 10)))
        for i in range(21) for _ in range(5)
    ]
    names = [f"s{i}" for i in range(21)]
    on_gate = entry.fold_bound(rows, names, 5)
    assert not on_gate["strictly_excluded"] and len(on_gate["sources"]) == 21
    rows[0]["E05_upper"] = entry.encode(Fraction(19, 200)-Fraction(1, 10**25))
    assert entry.fold_bound(rows, names, 5)["strictly_excluded"]
    rows[0]["E05_upper"] = entry.encode(Fraction(1, 10))
    assert not entry.fold_bound(rows, names, 5)["strictly_excluded"]
    try:
        entry.fold_bound(rows[:-1], names, 5)
    except ValueError as error:
        assert str(error) == "canonical source composition"
    else:
        raise AssertionError("missing case accepted")
    pilot = dict(a1_rows=100, csr_edges=200, precondition={"A":8000,"k":600})
    harder = dict(a1_rows=200, csr_edges=400, precondition={"A":8000,"k":1200})
    phases = {name:1. for name in ("asset_hashes_and_identity","asset_and_world_load","array_pack_and_publish",
        "graph_exchange_and_bounds","GR-R_select","GR-C_select","historical_replay","GR-R_primary_score",
        "GR-C_primary_score","independent_exchange_edges_and_ranking","GR-R_independent_score_and_geometry",
        "GR-C_independent_score_and_geometry")}
    budget = dict(safety_factor=1.3,cumulative_s=2700,external_audit_reserve_s=180,contingency_s=120)
    projection = entry.project([harder]*104,pilot,phases,660.,budget)
    assert projection["remaining_cases"]==104
    assert projection["by_phase_raw_s"]["independent_replay"]==208
    assert projection["projected_total_s"]==960+104*24*1.3 and not projection["fits"]
    assert entry.project([pilot]*104,pilot,phases,660.,budget)["fits"]

    q = fixture(root)
    case = q["case"]
    b = q["binding"]
    mother = case["parent_atoms"]
    with np.load(BytesIO(entry.exact(mother)),allow_pickle=False) as z:
        fields = {key:z[key] for key in z.files}
    donors = entry.load_donors({"archive":b["archive"]},[case])
    refs = entry.grb.read_arrays(b["case"]["reference"],("a_centers",))
    normalization = b["case"]["normalization"]
    xyz = donors[b["members"]["S"]["name"]].astype(np.float64)*normalization["scale"]+normalization["center"]
    fields["distance_S"] = entry.grb.prior.nearest(refs["a_centers"],entry.grb.cKDTree(xyz))

    def atom(stem,values):
        p=root/stem
        p.write_bytes(entry.grb.fold.raw_npz(values))
        return entry.grb.prior.record(p)

    new_mother = atom("mother_grc_fixture.npz",fields)
    old = entry.grb.read_object(case["mother_score"])
    score_path=root/"mother_grc_fixture.json"
    entry.pilot.save(score_path,dict(old,array_sha256=new_mother["sha256"]))
    case=dict(case,case=dict(case["case"],source_id="synthetic"),
              parent_atoms=new_mother,mother_score=entry.grb.prior.record(score_path),
              rr_counts=atom("rr_counts_grc_fixture.npz",dict(F_parent_ids=fields["ids_F"],F_selected_ids=fields["ids_F"])))
    s=old["results"]["S"]["dense"]["E_Cover_at_0.5"]
    calculated, selections = entry.read_atom(case,donors,s)
    assert len(calculated["bounds"])==6 and len(calculated["full_pool_U"])==8
    assert len(selections["removed"])==8 and len(selections["retained"])==8184
    assert entry.fraction(calculated["E05_upper"])<=entry.fraction(calculated["full_pool_U"]["E@0.5"])
    immutable = dict(case)
    immutable["rr_counts"] = {"path":"NOT_ALLOWED_FOR_REUSE"}
    rr = entry.grb.read_arrays(case["rr_scored"],("F_A1",))
    reuse = (dict(case_id=entry.grb.CASE,weight_denominator=calculated["exact_area_denominator"],
                  counts=calculated["counts"],bounds=calculated["bounds"]),
             dict(selections,native=entry.grb.bitmaps(fields["distance_N"]),base=entry.grb.bitmaps(rr["F_A1"])))
    recycled, reused = entry.read_atom(immutable,{},s,reuse=reuse)
    assert recycled==dict(calculated,reused_pilot=True) and recycled["reused_pilot"]
    assert all(np.array_equal(reused[key],values) for key,values in selections.items())
    command=[sys.executable,"-I","-B",entry.__file__,"--request",str(score_path),
             "--request-sha256","0"*64,"--authorization",str(score_path),"--authorization-sha256","0"*64]
    run=subprocess.run(command,capture_output=True,timeout=30)
    assert run.returncode and b"request SHA256 mismatch" in run.stderr
    probe = """from pathlib import Path
import sys
sys.path.insert(0,sys.argv[1])
import cpr_gr_p0_foldC_bounds_once_v1 as entry
root=Path(sys.argv[2])
out=root/'probe'
read=root/'mother_grc_fixture.json'
entry.single.guard([read],out,{out/'000_bound.npz',out/'000_bound.npz.tmp'})
out.mkdir()
assert read.read_bytes()
entry.single.publish(out,'000_bound.npz',b'evidence')
for operation in (lambda: read.write_bytes(b'bad'),lambda: (out/'unbound').read_bytes(),
                  lambda: entry.single.publish(out,'000_bound.npz',b'bad')):
    try:
        operation()
    except ValueError:
        continue
    raise AssertionError('guard accepted forbidden operation')
assert (out/'000_bound.npz').read_bytes()==b'evidence'
"""
    run=subprocess.run([sys.executable,"-I","-B","-c",probe,
                        str(Path(entry.__file__).resolve().parent),str(root)],capture_output=True,timeout=30)
    assert run.returncode==0,run.stderr.decode(errors="replace")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as directory:
        verify(Path(directory).resolve())
    print(json.dumps(dict(status="PASS",artificial_case_paths=2,simulated_fold_rows=105,
        source_groups=21,strict_fraction_gate_cases=3,budget_outcomes=2,real_cases=0,
        file_guard_rejections=3,request_hash_rejections=1)))

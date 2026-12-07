"""Artificial-only test and read-only freezing of PV-SCALE preparation assets."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import shutil

import numpy as np
import psutil

import g0_sampling_v1 as sampler


HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
OUT=ROOT.parent
J0=ROOT/"j0_readonly_v1"
SOURCE=OUT/"cranial_bcsp_geov1_20261024/real_data_qc_v1.py"
GEO=SOURCE.parent/"real_data_qc_v1"


def read(path):
    return json.loads(Path(path).read_bytes())


def record(path,expected=None):
    path=Path(path).resolve()
    with path.open("rb") as f:
        h=sha256()
        for part in iter(lambda:f.read(2**20),b""):h.update(part)
    rec=dict(path=str(path),bytes=path.stat().st_size,sha256=h.hexdigest())
    if expected and any(rec[k]!=expected[k] for k in ("bytes","sha256") if k in expected):
        raise ValueError(f"frozen mismatch for {path.name}")
    return rec


def dump(path,data):
    with path.open("x",encoding="utf-8") as f:
        json.dump(data,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write("\n")


def check_geometry():
    """Independent face enumeration and frozen V1 sampling parity on artificial masks."""
    source=ast.parse(SOURCE.read_bytes())
    definitions=[n for n in source.body if isinstance(n,ast.FunctionDef) and n.name in ("face_geometry","sample")]
    assert {n.name for n in definitions}=={"face_geometry","sample"}
    namespace={"np":np}
    exec(compile(ast.Module(body=definitions,type_ignores=[]),str(SOURCE),"exec"),namespace)
    G=np.zeros((5,5,5),bool)
    G[0,1:3,1:3]=True
    G[1,2,2]=True
    D=np.zeros_like(G);D[1,1:3,1:3]=True;D&=~G
    o=np.array([-3.,7.,9.])
    frozen_center=np.array([-5.,7.,12.])
    scale=11.
    results=[]
    for A in (np.diag([2.,.5,1.]),np.array([[0.,2.,0.],[-.5,0.,0.],[0.,0.,-1.]]),
              np.array([[2.,.25,0.],[0.,.5,0.],[0.,0.,1.]])):
        faces=sampler.exposure(G,A,o)
        expect=[]
        for axis in range(3):
            for side in (-1,1):
                for q in np.argwhere(G):
                    adjacent=q.copy();adjacent[axis]+=side
                    inside=np.all((adjacent>=0)&(adjacent<np.array(G.shape)))
                    if not (inside and G[tuple(adjacent)]):
                        expect.append((tuple(q),axis,side))
        assert [(tuple(q),k,d) for q,k,d in zip(faces.voxel,faces.axis,faces.side)]==expect
        master,seed=sampler.sample_G_nested(G,D,A,o,"artificial__001",frozen_center,scale)
        old_points,old_ids,_,old_weights=namespace["sample"]((faces.voxel,faces.axis,faces.side),A,o,seed,32768)
        assert np.array_equal(old_points,master["world"]) and np.array_equal(old_ids,master["face_ids"])
        np.testing.assert_allclose(old_weights,faces.area,rtol=0,atol=0)
        index=(master["world"]-o)@np.linalg.inv(A)
        target=master["face_voxel"].astype(float)
        rr=np.arange(len(index)); kk=master["face_axis"]
        target[rr,kk]+=.5*master["face_side"]
        target[rr,(kk+1)%3]+=master["uv"][:,0]
        target[rr,(kk+2)%3]+=master["uv"][:,1]
        np.testing.assert_allclose(index,target,rtol=0,atol=1e-12)
        back=master["normalized"].astype(float)*scale+frozen_center
        assert np.max(np.abs(back-master["world"]))<=max(1e-6,2e-6*scale)
        true_j=[]
        for q,axis,side in expect:
            neighbor=list(q);neighbor[axis]+=side
            true_j.append(all(0<=x<n for x,n in zip(neighbor,D.shape)) and D[tuple(neighbor)])
        assert np.array_equal(master["is_J"],np.asarray(true_j)[old_ids])
        assert np.any(master["is_J"]) and np.any(~master["is_J"])
        freq=np.bincount(old_ids,minlength=len(old_weights))/len(old_ids)
        rate=old_weights/old_weights.sum()
        assert np.all(abs(freq-rate)<6*np.sqrt(rate*(1-rate)/32768)+2/32768)
        other=D.copy()
        other[:]=False;other[-1,-1,-1]=True
        other_sample,_=sampler.sample_G_nested(G,other,A,o,"artificial__001",frozen_center,scale)
        assert np.array_equal(master["world"],other_sample["world"]) and not other_sample["is_J"].any()
        sets=sampler.prefixes(master)
        for n in sampler.COUNTS:
            for k,v in sets[n].items():assert v.tobytes()==master[k][:n].tobytes()
        result_same,same_seed=sampler.sample_G_nested(G,D,A,o,"artificial__001",frozen_center,scale)
        assert same_seed==seed and all(x.tobytes()==result_same[k].tobytes() for k,x in master.items())
        results.append(dict(axes=A.tolist(),faces=len(expect),j_rows=int(master["is_J"].sum()),
                            max_frequency_error=float(max(abs(freq-rate))),
                            point_prefix_sha256={str(n):sha256(sets[n]["normalized"].tobytes()).hexdigest() for n in sets}))
    assert len({sampler.seed("artificial__001",r,f,s) for r,f,s in
                (("G","R","primary"),("D","R","primary"),("G","F","append"),("G","R","independent"))})==4
    for invalid_args in ((G,G,A,o,"artificial__001",frozen_center,scale),(G,D,A,o,"artificial__001",frozen_center,0.)):
        try:
            sampler.sample_G_nested(*invalid_args)
        except ValueError:
            pass
        else:
            raise AssertionError("expected contract rejection")
    return results


def main():
    j0p=J0/"PV_SCALE_J0_readonly_receipt_v1.json"
    j0=read(j0p)
    j0_id=record(j0p,{"sha256":"013ffd371febd367fc40f2cf5612e60fc72cd40b5ecabed3728c353fa08c6808"})
    for k in ("assets","roster","role_conflict"):record(j0[k]["path"],j0[k])
    roster=read(j0["roster"]["path"])
    assets=read(j0["assets"]["path"])
    conflict=read(j0["role_conflict"]["path"])
    # Artificial sampling is validated before consulting any real input metadata.
    tests=check_geometry()
    test_path=HERE/"G0_artificial_sampling_receipt_v1.json"
    dump(test_path,dict(status="PASS_ARTIFICIAL",tests=tests,master_draw_counts=[32768]*3,
        exact_historical_V1_equivalence=True,independent_face_and_J_geometry=True,RNG_role_separation=True,
        plane_and_roundtrip=True,rejects_overlap_and_invalid_scale=True,case_payloads_read=0,
        sampler=record(HERE/"g0_sampling_v1.py"),validation=record(Path(__file__)),frozen_V1=record(SOURCE)))

    sealed={c for v in roster["HO_identity_only"] for c in v["case_ids"]}
    requested=conflict["S0_earliest_whole_batch_disjoint_candidate"]
    order_id=record(assets["old_batch_order"]["path"],assets["old_batch_order"])
    order=read(order_id["path"])
    first=next((i+1,b) for i,b in enumerate(order["epochs"][0]["batches"]) if not (set(b)&sealed))
    assert first==(requested["step_1based"],requested["ordered_cases"]) and requested["epoch"]==0
    assert len(set(first[1]))==8 and first[0]==3
    def cases(ids):
        assert len(set(ids))==len(ids) and not sealed.intersection(ids)
        result=[]
        for cid in ids:
            x=assets["point_banks"][cid]
            result.append(dict(case_id=cid,source=x["source"],normalization=x["normalization"],
                               frozen_8K=record(x["original"]["path"],x["original"]),
                               historical_input_only_16K=record(x["legacy_D16_G8"]["path"],x["legacy_D16_G8"]),
                               G8_target_sha256=x["target_G8"]))
        return result
    first_batch=cases(first[1])
    s0=HERE/"PV_SCALE_S0_no_HO_batch_freeze_v1.json"
    dump(s0,dict(status="FROZEN_S0_MEASUREMENT_BATCH",role="S0 measurement only, historical training schedule unchanged",
        epoch=0,historical_step_1based=first[0],batch=first_batch,original_first_batch=roster["S0_batch8"],
        original_first_batch_HO_overlap=sorted(set(roster["S0_batch8"])&sealed),
        three_inference_cases=cases(roster["S0_training_cases"]),historical_8K_replay=cases(roster["S0_8K_replay_cases"]),
        rules=dict(reuse_same_batch_for_both_architectures=True,historical_16K_target_rows=8192,
                   same_scale_16K_training_requires_F_materialization=True,full_S1_role_resolution_pending=True),
        checkpoint=record(assets["historical_checkpoint"]["path"],assets["historical_checkpoint"]),
        order=order_id,case_roster=j0["roster"],launch_authorized=False,HO_payload_reads=0))

    # Select the original G0 identities only. This section reads the manifest and
    # checks audited raw records; it never decodes D/G or generates a real sample.
    file8=GEO/"manifest_8192.jsonl"
    input_rows={}
    file_identity=record(file8,{"sha256":"f94dbe21cb9e406db49a51f6578496db3228d783f15c07b28e3d8ae234a33758"})
    ids=roster["G0_first_five"]
    assert len(ids)==len(set(ids))==5 and not set(ids)&sealed and all(x.startswith("train__023__") for x in ids)
    for line in file8.read_bytes().splitlines():
        row=json.loads(line)
        if row["case_id"] not in ids:continue
        already=assets.get("raw_grid_spotchecks",{})
        assert row["case_id"] in already
        for role,asset in row["raw"].items():
            path=Path(asset["path"]).resolve()
            match=next(x for x in assets["evidence"] if Path(x["path"])==path)
            assert match["sha256"]==asset["sha256"]
        input_rows[row["case_id"]]=dict(case_id=row["case_id"],normalization=row["normalization"],
            D=row["raw"]["defective"],G=row["raw"]["implant"],G8_target_sha256=row["target_array_sha256"],
            old_point_bank=assets["point_banks"][row["case_id"]]["original"],
            seed_R_G=sampler.seed(row["case_id"],"G","R","primary"),
            expected_grid=assets["raw_grid_spotchecks"][row["case_id"]])
    assert set(input_rows)==set(ids)
    g0=HERE/"PV_SCALE_G0_pilot5_scope_v1.json"
    dump(g0,dict(status="SCOPE_FROZEN_PENDING_REAL_EXECUTION_REQUEST",ordered_inputs=[input_rows[k] for k in ids],
        quantities=dict(cases=5,master_rows_per_case=32768,prefixes_per_case=[8192,16384,32768],
                        new_master_rows_total=163840,historical_G8_assets=5),
        contract=dict(family="R",role="G",stream="primary",face_order="axis/-+/C order",
            sequence="choice of face for complete master, then paired uniform draws for complete master",
            J="offline paired face provenance; never furnished to a model or bridge",
            normalized_dtype="float32",physical_dtype="float64",
            relative_to_formal_plan="G0 sampling and reference diagnosis only; no SAP or model calls"),
        geo_manifest=file_identity,case_roster=j0["roster"],artificial_evidence=record(test_path),real_execution_authorized=False))
    host="shu-common-25721452-notebook-agka68-0"
    dump(HERE/"PV_SCALE_G0_S0_preparation_receipt_v1.json",dict(status="PREPARATION_COMPLETE",
        J0=j0_id,G0_scope=record(g0),S0_batch=record(s0),G0_artificial=record(test_path),
        local=dict(available_ram=psutil.virtual_memory().available,free_disk=shutil.disk_usage(HERE).free),
        remote_target=dict(hostname=host,namespace="shu-ai",reported_by_user=True,independently_bound=False,
            GPU_verified=False,installation_performed=False,
            environment_intent="Use this container for later verified Mamba runtime and separate SAP environment if needed."),
        actions=dict(real_new_samples=0,raw_case_volume_reads=0,model_forwards=0,SAP_calls=0,HO_payload_reads=0),
        obligations=dict(G0_real_runner="Prepare exact bounded real sampling and scoring request; input paths supplied by frozen scope.",
            S0="Use batch at historical epoch index 0 step 3 for timing only. Historical training order and S1 policy remain separate.",
            remote="Read-only verify current hostname, GPU UUID and available Mamba / SAP environments before proposing changes.")))
    print("G0 artificial cases:",len(tests),"G0 fixed cases:",len(ids),"S0 batch:",first[0],len(first_batch))


if __name__=="__main__":
    main()

"""Synthetic CPU contract checks through the isolated P1-NET command line."""
import gzip
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

import numpy as np


ROOT=Path(__file__).resolve().parents[1]
ENTRY=ROOT/"local_tools/cpr_ds_p1_net_case_v1.py"
PILOT=ROOT/"local_tools/cpr_p1_a2_pilot_v1.py"
READER=ROOT/"outputs/cranial_geometry_diagnostic_20261023/analyze_raw_pairs_v1.py"
METRIC=ROOT/"outputs/cranial_bcsp_geov1_20261024/development_eval_v1/bcsp_eval_metrics_v1.py"


def record(path):
    b=path.read_bytes()
    return dict(path=str(path),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def invoke(mode,job,expect=None):
    run=subprocess.run([sys.executable,"-I","-B",str(ENTRY),mode],input=json.dumps(job),
                       capture_output=True,text=True,timeout=30)
    if expect is not None:
        assert run.returncode and expect in run.stderr,run.stderr
        assert not Path(job["output"]).exists()
        return
    assert run.returncode==0,run.stderr
    assert json.loads(run.stdout)["sha256"]==record(Path(job["output"]))["sha256"]


def volume(path,v):
    head=("NRRD0005\ntype: uint8\ndimension: 3\nsizes: 6 6 6\nencoding: gzip\n"
          "space directions: (1,0,0) (0,1,0) (0,0,1)\nspace origin: (0,0,0)\n\n")
    path.write_bytes(head.encode()+gzip.compress(v.tobytes(order="F"),mtime=0))


def check(base):
    c=runpy.run_path(str(ENTRY))
    metric=runpy.run_path(str(METRIC))
    g=np.zeros((6,6,6),np.uint8);g[2,2,2]=1
    d=np.zeros_like(g);d[3,2,2]=1
    a=np.eye(3);o=np.zeros(3)
    ref=metric["surface_references"](g,d,a,o)
    j=ref["a_is_j"]; weights=ref["a_weights"]; centers=ref["a_centers"]
    volume(base/"d.nrrd",d);volume(base/"g.nrrd",g)
    world=np.tile([20.,20.,20.],(16384,1))
    world[0]=centers[j][0]+[0.,2.,0.]
    world[8192]=world[0]
    f=np.arange(8192)
    t=np.full(409,-1);l=t.copy();t[0]=0;l[0]=8192
    control=[f"unused-{i}" for i in range(13)]
    control[2]="B2";control[12]="No-support-screen"
    np.savez(base/"visible.npz",world=world,F=f)
    sv=dict(F=f,candidate_id=np.arange(16384),GD_k=np.array(1),GD_T=t,GD_L=l,
            controls_T=np.tile(t,(13,1)),controls_L=np.tile(l,(13,1)))
    np.savez(base/"scores.npz",**sv)
    v=dict(case_id="fixture",visible=record(base/"visible.npz"),scores=record(base/"scores.npz"),
           k=1,control_order=control,output=str(base/"selected.npz"))
    gt=np.tile(centers[j][0],(8192,1)).astype(np.float32)
    p=base/"mixed_reference.npz"
    np.savez(p,implant=gt,partial=gt.copy())
    invoke("visible",dict(v,target=record(p),output=str(base/"blocked_schema.npz")),"strict visible job schema")
    invoke("visible",v)
    old=base/"old_deletion.npz"
    mask=lambda ids:np.packbits(np.array(c["THRESHOLDS"])[:,None]>=
                              metric["nearest"](centers,world[ids]),axis=1)
    np.savez(old,deletion_A1_count=np.array(len(j)),deletion_is_J=np.packbits(j),deletion_area=weights,
             deletion_F=mask(f),deletion_retained=mask(f[1:]))
    job=dict(case_id="fixture",selected=record(base/"selected.npz"),world_frame=dict(center=o.tolist(),scale=1),
             target=record(p),target_array_sha256=c["sha"](gt.tobytes()),metric=record(METRIC),pilot=record(PILOT),
             reader=record(READER),frozen_deletion=record(old),output=str(base/"result.json"),
             raw=dict(defective=record(base/"d.nrrd"),implant=record(base/"g.nrrd"),
                      affine_sha256=c["sha"](np.column_stack((a,o)).tobytes()),
                      reference_expectation=dict(E_area_mm2=float(weights[~j].sum()),J_area_mm2=float(weights[j].sum()))))
    invoke("evaluate",dict(job,target_array_sha256="0"*64,output=str(base/"bad_ref.json")),"ordered G target sample")
    invoke("evaluate",job)
    r=json.loads((base/"result.json").read_bytes())
    same=r["geometry"]["GD-NET"]["reference_F"]["J@2"]
    assert same["deleted_pp"]==same["restored_pp"]==100
    assert same["loss_pp"]==same["gain_pp"]==same["net_pp"]==0
    assert r["geometry"]["GD-NET"]["reference_F"]["J@1"]["recovery_fraction"] is None
    assert r["geometry"]["GD-NET"]["A2_mean_gain_mm"]==0
    assert r["arms"]["GD-NET"]["CD_L1_mm"]==r["arms"]["F"]["CD_L1_mm"]
    np.savez(base/"unapproved_label.npz",**{"label":np.array(42)})
    guard_check="""import pathlib,runpy,sys
d=runpy.run_path(sys.argv[1])
base=pathlib.Path(sys.argv[2])
d['guard']([base/'visible.npz'],base/'permitted.json')
for p,mode in ((base/'unapproved_label.npz','rb'),(base/'visible.npz','wb'),(base/'elsewhere.bin','wb')):
 try:
  p.open(mode).close()
 except PermissionError:
  continue
 raise AssertionError('guard bypass')
"""
    subprocess.run([sys.executable,"-I","-B","-c",guard_check,str(ENTRY),str(base)],check=True,timeout=15)
    np.savez(p,implant=np.zeros_like(gt),partial=gt.copy())
    invoke("visible",dict(v,output=str(base/"selected_again.npz")))
    assert record(base/"selected.npz")["sha256"]==record(base/"selected_again.npz")["sha256"]
    t[0]=9999
    np.savez(base/"invalid_scores.npz",**sv)
    invoke("visible",dict(v,scores=record(base/"invalid_scores.npz"),output=str(base/"invalid.npz")),"delete/insert role")
    pad=np.full(409,-1)
    assert np.array_equal(c["swapped"](f,pad,pad,0,16384)[1],f)
    tests=["isolated visible and evaluator subprocesses","frozen pool, ID roles and k=0",
           "literal closed-ball threshold and duplicate coordinates","area recovery and zero-denominator",
           "raw D/G affine and frozen deletion bitmap","ordered G hash and historical CD",
           "A2 mean identity and rank", "guard negative controls and label perturbation"]
    print(json.dumps(dict(status="CPU_CONTRACT_PASS",tests=tests,new_real_cases=0,model_calls=0)))


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="cpr_ds_net_cpu_") as t:
        check(Path(t).resolve())

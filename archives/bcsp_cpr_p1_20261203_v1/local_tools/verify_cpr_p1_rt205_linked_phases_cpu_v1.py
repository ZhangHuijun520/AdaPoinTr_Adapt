"""Artificial real-adapter integration. All networks and model calls are substituted."""
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

import numpy as np

import cpr_p1_rt205_linked_phases_v1 as phase

ROOT=Path(__file__).resolve().parents[1]
FILE=Path(phase.__file__).resolve()
ENV=dict(os.environ,OMP_NUM_THREADS="1",MKL_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",NUMEXPR_NUM_THREADS="1")
HASH="0"*64

def write(p,obj):
    p.write_text(json.dumps(obj),encoding="utf8")
    return phase.record(p)

def child(exe,job,*,case=False,fail=False,secs=90):
    args=[sys.executable,"-I","-B",str(exe)]+(["--case"] if case else [])
    result=subprocess.run(args,input=json.dumps(job),text=True,capture_output=True,env=ENV,timeout=secs)
    if fail:
        assert result.returncode and fail in result.stderr,result.stderr
        return
    assert not result.returncode,result.stderr
    return json.loads(result.stdout)

def phase_call(t,name,q,prior,*,negative=False):
    rec=write(t/(name+"_control.json"),dict(q,phase=name))
    e=dict(name=name,phase_control=rec,request_sha256=HASH,authorization_sha256=HASH,
        prior_receipts=[prior],seconds=90,remaining_output_bytes=2**30,receipt_path=str(t/(name+"_receipt.json")))
    return child(FILE,e,fail=negative)

def integrate(t):
    ids=[f"fixture_{i:03d}" for i in range(205)]
    returned=t/"returned"
    mock=t/"mock_remote.tar.gz"
    out="mock_remote.tar.gz"
    pt=np.random.default_rng(1).normal(size=(8192,3)).astype(np.float32)
    mask=np.stack([pt,pt],0)
    buf=io.BytesIO()
    np.savez(buf,S=pt)
    raw=buf.getvalue()
    with tarfile.open(mock,"w:gz") as tar:
        for case in ids:
            info=tarfile.TarInfo(case+".npz")
            info.size=len(raw)
            tar.addfile(info,io.BytesIO(raw))
    rec=phase.record(mock)
    fake=t/"fake_client.py"
    fake.write_text("""import json,shutil,sys
from pathlib import Path
here=Path(__file__).parent
if sys.argv[1]=='get':
    name=sys.argv[-1]
    if name.startswith('/mnt/'): name=name[5].upper()+':'+name[6:]
    shutil.copyfile(here/'mock_remote.tar.gz',name)
elif '/bin/sh' in sys.argv[-1]: print((here/'mock_remote.json').read_text())
""",encoding="utf8")
    cfg=dict(client=[sys.executable,str(fake)],device=dict(hostname="fixture",gpu_uuid="GPU-fixture",python="/mock/python"),
             archive=out,remote_entry=dict(path="/mock/phase.py",sha256=HASH),remote_control=dict(path="/mock/q.json",sha256=HASH))
    write(t/"mock_remote.json",dict(counts=dict(S_FC=205,S_native=0,training=0),
          request_sha256=HASH,archive=dict(rec,path=out)))
    before=write(t/"preflight.json",dict(name="device_and_installation",request_sha256=HASH))
    fc=phase_call(t,"remote_fc",cfg,before)
    receipt=phase_call(t,"return_S",dict(cfg,local_archive=str(t/"received.tar.gz"),
                    returned_root=str(returned),case_paths={k:str(returned/(k+".npz")) for k in ids}),fc["receipt"])
    data=phase.read(receipt["receipt"])
    assert list(data["returned"])==ids
    ret=data["returned"][ids[0]]
    cache=dict(H=np.zeros((256,384),np.float32),Q=np.zeros((256,3),np.float32),
               P0=pt,parent_id=np.repeat(np.arange(256,dtype=np.int64),32))
    np.savez(t/"original_cache.npz",**cache,supervision_poison=np.ones(1))
    np.savez(t/"point.npz",partial=pt,gt=np.ones((2,3)))
    helpers={k:phase.record(ROOT/"local_tools"/v) for k,v in dict(
      kernel="cpr_p1_rt205_materialization_v1.py",pilot="cpr_p1_a2_pilot_v1.py",
      timing="cpr_p1_a2_missing_timing_v1.py",fps="cpr_p0_core_v1.py").items()}
    projected=child(FILE,dict(mode="project",budget=2**20,target=str(t/"projected.npz"),spec=dict(
          point_stager_source=phase.record(t/"point.npz"),source_visible_cache=phase.record(t/"original_cache.npz"),
          partial_sha256=phase.hashlib.sha256(pt.tobytes()).hexdigest(),
          array_hashes={k:phase.hashlib.sha256(x.tobytes()).hexdigest() for k,x in cache.items()})),case=True)
    spec=dict(normalization=dict(center=[0,0,0],scale=1.),output=str(t/"visible.npz"))
    vv=child(FILE,dict(mode="visible",budget=8*2**20,spec=spec,projected=projected,returned=ret,
                 dependencies={k:helpers[k] for k in ("kernel","timing","fps")}),case=True)
    header=("NRRD0005\ntype: uint8\ndimension: 3\nsizes: 4 4 4\nencoding: gzip\n"
         "space directions: (2,0,0) (0,3,0) (0,0,4)\nspace origin: (5,6,7)\n\n").encode()
    refs={}
    for name,i in (("defective",1),("implant",2)):
        a=np.zeros((4,4,4),np.uint8)
        a[i,2,2]=1
        path=t/(name+".nrrd")
        path.write_bytes(header+gzip.compress(a.tobytes(order="F")))
        refs[name]=phase.record(path)
    helpers["reader"]=phase.record(ROOT/"outputs/cranial_geometry_diagnostic_20261023/analyze_raw_pairs_v1.py")
    helpers["metrics"]=phase.record(ROOT/"outputs/cranial_bcsp_geov1_20261024/development_eval_v1/bcsp_eval_metrics_v1.py")
    aff=np.column_stack((np.diag([2.,3.,4.]),[5.,6.,7.]))
    supervision=child(FILE,dict(mode="supervision",budget=8*2**20,visible=vv,dependencies=helpers,spec=dict(
         output=str(t/"labels.npz"),reference_output=str(t/"reference.npz"),reference_inputs=refs,
         reference_expectation=dict(E_area_mm2=40.,J_area_mm2=12.),
         affine_sha256=phase.hashlib.sha256(aff.tobytes()).hexdigest())),case=True)
    wrong=dict(ret,sha256=HASH)
    child(FILE,dict(mode="visible",budget=8*2**20,spec=spec,projected=projected,returned=wrong,
           dependencies=helpers),case=True,fail="bound file identity")
    # Shape-complete RT210 synthetic handoff. No real labels or FC calls.
    shell=ROOT/"local_tools/cpr_p1_rt210_transform_phase_v1.py"
    v=[]
    paths={}
    from numpy.random import default_rng
    rng=default_rng(12)
    feats=np.zeros((16384,40),np.float64)
    for cid in ["pilot"+str(i) for i in range(5)]+ids:
        path=t/(cid+"_v.npz")
        h=(rng.standard_normal((256,384))*np.linspace(4.,1.,384)).astype(np.float32)
        np.savez_compressed(path,G30_D10=feats,H_parent=h)
        v.append(dict(case_id=cid,visible=phase.record(path),supervision=supervision["supervision"]))
        paths[cid]=[str(path),supervision["supervision"]["path"],str(t/"normalized"/(cid+".npz"))]
    mat=write(t/"materialization_synthetic_receipt.json",
          dict(name="local_materialization",request_sha256=HASH,cases=v))
    ctl=write(t/"transform_control.json",dict(kernel=helpers["kernel"],case_order=list(paths),case_paths=paths,
        transform_path=str(t/"transform.npz"),pca_numerics=dict(gap_relative=1e-8,rank_relative=1e-12)))
    tr=child(shell,dict(name="transform",request_sha256=HASH,prior_receipts=[mat],
        phase_control=ctl,receipt_path=str(t/"transform_receipt.json"),remaining_output_bytes=2**30),secs=85)
    report=phase.read(tr["receipt"])
    assert report["counts"]=={"normalized_cases":210}
    assert report["production"]["counts"]["training"]==0
    print("PASS linked FC mock dispatch, 205-member transfer, real isolated artificial case materialization, RT210 transform; tamper stopped")

if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        integrate(Path(tmp).resolve())

"""One bounded PV1-CB Native prediction run using frozen baseline checkpoints."""
import argparse
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import random
import shutil
import socket
import subprocess
import sys
import tarfile
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
REQUEST = "PV1_CB_CD_native420_request_v1.json"
ARMS = {"D": ("PCN8", "Ada8-DN"), "C": ("Ada8-DN", "PCN8")}
DEFECTS = ("bilateral", "frontoorbital", "parietotemporal", "random_1", "random_2")


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_pin(path):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        size = 0
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
            size += len(chunk)
    return dict(bytes=size, sha256=h.hexdigest())


def exact(pin):
    path = Path(pin["path"])
    require(path == path.resolve(strict=True) and path.is_file(), f"file path: {path}")
    require(file_pin(path) == {k: pin[k] for k in ("bytes", "sha256")}, f"file identity: {path}")
    return path


def write_json(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(value, f, allow_nan=False, indent=2)
        f.write("\n")


def validate_scope(scope):
    require(set(scope) == set(ARMS), "fold scope")
    sources = {}
    for fold, rows in scope.items():
        require(len(rows)==105 and len({x["case_id"] for x in rows})==105, "105 cases per fold")
        sources[fold] = {x["source_id"] for x in rows}
        require(len(sources[fold])==21, "21 sources per fold")
        origin = "foldc" if fold == "D" else "foldd"
        root = Path("/home/jovyan/adapointr_work/PoinTr/data") / f"bcsp_geov1_{origin}_8192_seed0_v1/points"
        for i,row in enumerate(rows):
            source = row["source_id"]
            cid = row["case_id"]
            require(source.startswith("train:") and len(source)==9 and source[6:].isdigit()
                    and cid==f"train__{source[6:]}__{DEFECTS[i%5]}"
                    and row["n_input"]==8192 and Path(row["input"]["path"])==root/(cid+"_8192.npz")
                    and source==rows[i//5*5]["source_id"], "frozen development row")
    require(sources["C"].isdisjoint(sources["D"]), "development source separation")


def read_input(np, row):
    path = Path(row["input"]["path"])
    require(path == path.resolve(strict=True) and path.is_file(), "development input path")
    with np.load(path, allow_pickle=False) as data:
        require(data.files.count("partial")==1, "frozen D8 member")
        partial = np.ascontiguousarray(data["partial"])
    center = np.asarray(row["normalization"]["center"], dtype=np.float64)
    scale = float(row["normalization"]["scale"])
    require(partial.shape==(8192,3) and partial.dtype==np.float32 and np.isfinite(partial).all()
            and sha(partial.tobytes())==row["partial_array_sha256"], "D8 rows")
    require(center.shape==(3,) and np.isfinite(center).all() and np.isfinite(scale) and scale>0, "normalization")
    return partial,center,scale


def state_sha(model):
    h = hashlib.sha256()
    for key,value in sorted(model.state_dict().items()):
        a = value.detach().cpu().contiguous().numpy()
        h.update(key.encode()+b"\0"+str(a.dtype).encode()+repr(a.shape).encode()+b"\0"+a.tobytes())
    return h.hexdigest()


def rng_capture(torch,np,cuda):
    return (random.getstate(),np.random.get_state(),torch.get_rng_state(),torch.cuda.get_rng_state_all() if cuda else [])


def rng_sha(state):
    py,na,torch_cpu,devices = state
    h = hashlib.sha256(repr(py).encode()+repr((na[0],*na[2:])).encode()+na[1].tobytes())
    for tensor in (torch_cpu,*devices):
        h.update(tensor.numpy().tobytes())
    return h.hexdigest()


@contextlib.contextmanager
def rng_preserved(torch,np,cuda,record):
    start = rng_capture(torch,np,cuda)
    record["rng_before"] = rng_sha(start)
    try:
        yield
    finally:
        record["rng_forward_end"] = rng_sha(rng_capture(torch,np,cuda))
        random.setstate(start[0])
        np.random.set_state(start[1])
        torch.set_rng_state(start[2])
        if cuda:
            torch.cuda.set_rng_state_all(start[3])
        record["rng_restored"] = rng_sha(rng_capture(torch,np,cuda))
        require(record["rng_restored"]==record["rng_before"], "RNG restoration")


def predict(torch,cb,pointnet,model,arm,x):
    require(not model.training, "Native eval only")
    if arm=="PCN8":
        with torch.no_grad():
            result=cb.normalize_output(arm,model(x),False)
        diag={}
    else:
        fps_trace=[]
        ranking={}
        fps=pointnet.furthest_point_sample
        argsort=torch.argsort
        def sample(points,n):
            idx=fps(points,n)
            fps_trace.append((n,idx.detach()))
            return idx
        def hook(_module, args, output):
            ranking["bank"],=args
            ranking["scores"]=output
        def sort(value,*args,**kwargs):
            idx=argsort(value,*args,**kwargs)
            if value is ranking.get("scores"):
                require("order" not in ranking, "duplicate rank sort")
                ranking["order"]=idx.detach()
            return idx
        handle=model.base_model.query_ranking.register_forward_hook(hook)
        try:
            with patch.object(pointnet,"furthest_point_sample",sample),patch.object(torch,"argsort",sort),torch.no_grad():
                result=cb.normalize_output(arm,model(x),False)
        finally:
            handle.remove()
        require([n for n,_ in fps_trace]==[512,256,128], "Native Ada FPS trace")
        require(ranking["bank"].shape==(1,384,3) and ranking["scores"].shape==(1,384,1)
                and ranking["order"].shape==(1,384,1), "Native Ada candidate trace")
        chosen=ranking["order"][:,:256]
        require(torch.equal(result.coarse,ranking["bank"].gather(1,chosen.expand(-1,-1,3))), "selected Ada parent rows")
        diag=dict(fps512=fps_trace[0][1],fps256=fps_trace[1][1],fps128=fps_trace[2][1],
                  candidate_bank=ranking["bank"],candidate_scores=ranking["scores"],rank_indices=ranking["order"],
                  selected_indices=chosen)
    points=dict(coarse=result.coarse.squeeze(0),dense=result.dense.squeeze(0),
                parent_index=result.parent_index(),child_slot=torch.arange(8192,device=x.device)%result.children)
    require(all(torch.isfinite(v).all().item() for v in (*points.values(),*diag.values())), "finite predictions")
    return {k:v.detach().cpu().numpy() for k,v in (points|{k:v.squeeze(0) for k,v in diag.items()}).items()}


def load_weights(torch, model, pin, fold, arm):
    # The full archived file is authenticated before deserializing its NumPy RNG state.
    path=exact(pin)
    saved=torch.load(path,map_location="cpu",weights_only=False)
    require((saved["fold"],saved["arm"],saved["updates"],saved["request_sha256"])==
            (fold,arm,3900,pin["training_request_sha256"]), "terminal checkpoint metadata")
    model.load_state_dict(saved["base_model"],strict=True)
    require(state_sha(model)==pin["model_state_sha256"], "terminal checkpoint model state")


def run(q,scope,digest):
    import numpy as np
    import torch
    from extensions import chamfer_dist
    with patch("torch.utils.cpp_extension.load",side_effect=RuntimeError("PointNet2 JIT prohibited")):
        from pointnet2_ops import pointnet2_utils
    import cb_adapter as cb
    env=q["environment"]
    require(Path(cb.__file__).resolve()==Path(q["model_root"])/"cb_adapter.py"
            and Path(chamfer_dist.__file__).resolve()==Path(q["model_root"])/"extensions/chamfer_dist/__init__.py"
            and chamfer_dist.chamfer is None, "frozen baseline imports")
    for name in ("torch","torch_binary","pointnet2","pointnet2_ops._ext"):
        module={"torch":torch,"torch_binary":torch._C,"pointnet2":pointnet2_utils}.get(name) or sys.modules[name]
        require(Path(module.__file__).resolve()==Path(env["ops"][name]["path"]),f"runtime origin: {name}")
    require(str(torch.__version__)==env["torch_version"] and torch.version.cuda==env["cuda_build"]
            and torch.cuda.device_count()==1, "GPU runtime")
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cudnn.benchmark=False
    torch.backends.cudnn.deterministic=True
    output=Path(q["output"])
    limits=q["limits"]
    since=time.monotonic()
    used=0
    rows=[]
    evidence=dict(request_sha256=digest,attempted_forwards=0,committed=0,arms={})
    def resources():
        free,total=torch.cuda.mem_get_info()
        require(free>=max(2<<30,int(total*.10)) and time.monotonic()-since<limits["wall_s"],
                "runtime GPU or wall limit")
        require(2*used<limits["output_bytes"], "output size limit")
        return free
    resources()
    output.mkdir()
    (output/"predictions").mkdir()
    write_json(output/"attempt.json",dict(request_sha256=digest,automatic_retry=False))
    try:
        with rng_preserved(torch,np,True,evidence):
            for fold,arms in ARMS.items():
                for arm in arms:
                    tag=f"{fold}_{arm}"
                    rec=evidence["arms"][tag]={}
                    pin=q["checkpoints"][tag]
                    with rng_preserved(torch,np,True,rec):
                        torch.manual_seed(q["seed"])
                        model=cb.construct(arm)
                        load_weights(torch,model,pin,fold,arm)
                        model=model.eval().cuda()
                        before=state_sha(model)
                        require(before==pin["model_state_sha256"], "GPU state")
                        for row in scope[fold]:
                            resources()
                            partial,center,scale=read_input(np,row)
                            record=dict(fold=fold,arm=arm,case_id=row["case_id"],source_id=row["source_id"],
                                        input_sha256=row["input"]["sha256"],partial_array_sha256=row["partial_array_sha256"],
                                        checkpoint_sha256=pin["sha256"])
                            start=time.monotonic()
                            with rng_preserved(torch,np,True,record):
                                evidence["attempted_forwards"]+=1
                                geometry=predict(torch,cb,pointnet2_utils,model,arm,torch.from_numpy(partial).unsqueeze(0).cuda())
                                torch.cuda.synchronize()
                            record["forward_wall_s"]=time.monotonic()-start
                            name=tag+"__"+row["case_id"]+".npz"
                            member=output/"predictions"/name
                            with member.open("xb") as stream:
                                np.savez(stream,**geometry,center=center,scale=scale)
                            record["member"]=dict(name=name,**file_pin(member))
                            used+=record["member"]["bytes"]
                            record["gpu_free_bytes"]=resources()
                            rows.append(record)
                            evidence["committed"]+=1
                        after=state_sha(model)
                        clean=all(p.grad is None for p in model.parameters())
                        require(before==after and clean,"prediction state mutation")
                        rec.update(state_before=before,state_after=after,gradients_absent=clean)
                        del model
                    torch.cuda.empty_cache()
        require(evidence["attempted_forwards"]==evidence["committed"]==420, "forward count")
        manifest=output/"prediction_manifest.json"
        write_json(manifest,dict(rows=rows,counts=q["counts"]))
        archive=output/"predictions.tar.gz"
        tmp=output/"predictions.tar.gz.partial"
        with tarfile.open(tmp,"x:gz",compresslevel=1) as f:
            f.add(manifest,arcname=manifest.name,recursive=False)
            for row in rows:
                name=row["member"]["name"]
                f.add(output/"predictions"/name,arcname=name,recursive=False)
        require(used+tmp.stat().st_size+manifest.stat().st_size<limits["output_bytes"],"archive budget")
        tmp.rename(archive)
        archive_pin=file_pin(archive)
        with (output/"predictions.tar.gz.sha256").open("x",encoding="ascii") as f:
            f.write(f"{archive_pin['sha256']}  {archive.name}\n")
        evidence.update(status="COMPLETE_PENDING_READONLY_AUDIT",archive=archive_pin,
                        archive_members=421,manifest=file_pin(manifest),counts=q["counts"])
    except BaseException as e:
        evidence.update(status="FAILED_STOP_NO_RETRY",error=f"{type(e).__name__}: {e}")
        raise
    finally:
        evidence["wall_s"]=time.monotonic()-since
        write_json(output/"completion.json",evidence)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("sha256")
    a=p.parse_args()
    raw=(ROOT/REQUEST).read_bytes()
    require(sha(raw)==a.sha256,"request SHA256")
    q=json.loads(raw)
    require(q["schema"]=="PV1_CB_CD_NATIVE420_V1" and q["automatic_retry"] is False
            and q["counts"]==dict(forward=420,backward=0,step=0) and q["batch_size"]==1
            and q["precision"]=="FP32","request scope")
    env=q["environment"]
    require(str(ROOT)==q["install_root"] and socket.gethostname()==env["host"]
            and Path(sys.executable).resolve()==Path(env["python"]["path"]), "process identity")
    require(q["output"]==str(ROOT/"run") and not os.path.lexists(q["output"])
            and shutil.disk_usage(ROOT).free>=q["limits"]["disk_min_bytes"], "output and disk")
    def gpu(flag):
        return subprocess.check_output(["nvidia-smi",flag,"--format=csv,noheader,nounits"],text=True,timeout=6).strip()
    g=gpu("--query-gpu=uuid,driver_version").split(", ")
    require(g==[env["gpu"][0],env["gpu"][2]] and not gpu("--query-compute-apps=pid"),"GPU identity and idle")
    for pin in [env["python"],*q["runtime"],*q["payload"]]:
        exact(pin)
    require(set(q["checkpoints"])=={f"{f}_{a}" for f,arms in ARMS.items() for a in arms},"checkpoint scope")
    for cp in q["checkpoints"].values():
        exact(cp)
    scope=json.loads(exact(q["scope"]).read_bytes())
    validate_scope(scope)
    for cases in scope.values():
        for row in cases:
            exact(row["input"])
    sys.path[:0]=[str(ROOT),q["model_root"],q["provider_root"]]
    run(q,scope,a.sha256)


if __name__=="__main__":
    main()


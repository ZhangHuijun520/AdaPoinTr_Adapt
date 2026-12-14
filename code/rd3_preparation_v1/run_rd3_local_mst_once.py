"""One isolated P16 nativeMST counterfactual using read-only RD-2 inputs."""
import hashlib
import importlib
import json
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else stream_sha(f)


def stream_sha(f):
    h=hashlib.sha256()
    for chunk in iter(lambda:f.read(4<<20),b""):h.update(chunk)
    return h.hexdigest()


def pin(p):
    return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))


def write(p,data):
    with p.open("x",encoding="utf-8") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.flush()
        os.fsync(f.fileno())


def check(x,i):
    assert x.shape==(8,16384,3) and x.dtype.name=="float32"
    assert i.shape==(8,16384) and i.dtype.name=="int32"
    import numpy as np
    j=np.arange(i.shape[1])
    assert np.isfinite(x).all() and np.all((i==-1)|((i>=0)&(i<16384)&(i//64==j//64)&(i!=j)))


def main():
    path=Path(sys.argv[1])
    assert len(sys.argv)==3 and path.resolve()==path and sha(path)==sys.argv[2]
    q=json.loads(path.read_bytes())
    assert q["scope"]==dict(mst_forward=2,mst_backward=4,model_forward=0,parameter_backward=0,updates=0)
    assert socket.gethostname()==q["host"] and os.getuid()==1000
    assert os.stat("/home/jovyan").st_dev==q["mount_device"] and os.stat("/tmp").st_dev==q["scratch_device"]
    assert os.environ["CUDA_VISIBLE_DEVICES"]==q["gpu"][0] and "CUBLAS_WORKSPACE_CONFIG" not in os.environ
    assert pin(Path(__file__))==q["entry"] and pin(Path(sys.executable).resolve())==q["interpreter"]
    for obj in [q["native"],*q["geometry"]]:
        p=Path(obj["path"])
        assert p.resolve()==p and pin(p)==obj
    def smi(query):
        return subprocess.check_output(["/usr/bin/nvidia-smi","--query-"+query,"--format=csv,noheader,nounits"],text=True,timeout=10).strip()
    gpu=smi("gpu=uuid,compute_cap,driver_version,memory.free").split(", ")
    assert gpu[:3]==q["gpu"] and int(gpu[3])>=20480 and not smi("compute-apps=pid")
    cg=Path("/sys/fs/cgroup/memory")
    assert int((cg/"memory.limit_in_bytes").read_text())-int((cg/"memory.usage_in_bytes").read_text())>=12<<30
    assert shutil.disk_usage("/home/jovyan").free>=8<<30 and shutil.disk_usage("/tmp").free>=(8<<30)+(64<<20)
    out=Path(q["out"])
    assert out.parent==Path("/tmp") and out.resolve()==out
    out.mkdir(mode=0o700)
    records=[]
    try:
        sys.path[:0]=["/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages",str(Path(q["native"]["path"]).parent)]
        import torch
        import numpy as np
        torch.set_num_threads(2)
        assert torch.__version__=="2.4.1+cu118" and torch.cuda.device_count()==1
        torch.backends.cuda.matmul.allow_tf32=False
        torch.backends.cudnn.allow_tf32=False
        torch.backends.cudnn.benchmark=False
        ext=importlib.import_module("expansion_penalty")
        assert Path(ext.__file__).resolve()==Path(q["native"]["path"])
        a,b=[torch.load(i["path"],map_location="cpu",weights_only=True,mmap=True) for i in q["geometry"]]
        host_x=a["coords"]["@P16"]
        assert torch.equal(host_x,b["coords"]["@P16"])
        fixed=[z["mst"][1][0] for z in (a,b)]
        for i in fixed:check(host_x.numpy(),i.numpy())
        assert int((fixed[0]!=fixed[1]).sum())==42
        x=host_x.cuda().contiguous()
        assert not x.requires_grad
        grad=torch.full(x.shape[:2],0.05/x.shape[0]/x.shape[1],device=x.device,dtype=torch.float32)
        values={}
        with torch.inference_mode():
            for n in range(2):
                label=f"F{n+1}"
                d=x.new_zeros(x.shape[:2])
                i=torch.full(x.shape[:2],-1,device=x.device,dtype=torch.int32)
                neighbors=torch.zeros((8,16384*512),device=x.device,dtype=torch.int32)
                costs=x.new_zeros((8,16384*512))
                group=x.new_zeros((8,))
                write(out/(label+"_attempt.json"),dict(operation="native_forward"))
                assert ext.forward(x,64,i,d,1.2,neighbors,costs,group)==1
                torch.cuda.synchronize()
                values.update({label+"_idx":i.cpu().numpy(),label+"_dist":d.cpu().numpy(),label+"_accum":group.cpu().numpy()})
                check(host_x.numpy(),values[label+"_idx"])
                assert bool(torch.isfinite(d).all() and torch.isfinite(group).all())
                records.append(label)
                del neighbors,costs
            for lane, index in zip(("A","B"),fixed):
                i=index.cuda().contiguous()
                for n in range(2):
                    label=f"{lane}{n+1}"
                    g=torch.zeros_like(x)
                    write(out/(label+"_attempt.json"),dict(operation="native_backward",frozen_index=lane))
                    assert ext.backward(x,g,grad,i)==1
                    torch.cuda.synchronize()
                    assert bool(torch.isfinite(g).all())
                    values[label]=g.cpu().numpy()
                    records.append(label)
        assert torch.equal(host_x,x.cpu())
        for lane,index in zip(("A","B"),fixed):
            values[lane+"_fixed_idx"]=index.numpy()
        with (out/"arrays.npz").open("xb") as f:
            np.savez(f,**values)
            f.flush()
            os.fsync(f.fileno())
        write(out/"completion.json",dict(status="COMPLETE",records=records,counts=q["scope"],arrays=pin(out/"arrays.npz")))
        print(json.dumps(dict(status="COMPLETE",records=records,out=str(out))))
    except Exception as e:
        write(out/"failure.json",dict(status="STOPPED",records=records,error=repr(e)))
        raise


if __name__=="__main__":
    main()

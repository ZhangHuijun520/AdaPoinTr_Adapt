"""Isolated C-CD/C-MST synthetic CUDA worker. One requested fixture per process."""
import hashlib
import importlib
import json
import os
from pathlib import Path
import socket
import sys
from unittest.mock import patch


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_pin(pin):
    p=Path(pin["path"])
    raw=p.read_bytes()
    check(p.resolve()==p and len(raw)==pin["bytes"] and hashlib.sha256(raw).hexdigest()==pin["sha256"],str(p))
    return raw


def run(q, f, output):
    import numpy as np
    import torch
    from numeric_reference import cd_reference,close,mst_reference
    check(socket.gethostname()==q["host"] and os.getuid()==1000 and Path("/home/jovyan").stat().st_dev==q["device"],"server identity")
    check(os.environ.get("CUDA_VISIBLE_DEVICES")==q["gpu"][0] and torch.cuda.device_count()==1,"single CUDA device")
    check(torch.__version__=="2.4.1+cu118" and torch.version.cuda=="11.8" and not torch.compiled_with_cxx11_abi()
          and torch.cuda.get_device_capability()==(8,9),"CUDA/ABI")
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.set_num_threads(2)
    kind=f["kind"]
    mod=importlib.import_module({"cd":"chamfer","mst":"expansion_penalty"}[kind])
    pin=q["modules"][kind]
    check(Path(mod.__file__).resolve()==Path(pin["path"]),"module path")
    read_pin(pin)
    check(torch.cuda.current_stream()==torch.cuda.default_stream(),"default stream")
    data={"x":np.asarray(f["x"],np.float32)}
    x=torch.tensor(data["x"],device="cuda",requires_grad=True)
    calls={"forward":0,"backward":0}
    result={"id":f["id"],"kind":kind,"case":f["case"],"status":"TECH_FAIL","updates":0,"counts":calls}
    def cpu(t):return t.detach().cpu().numpy()
    try:
        if kind=="cd":
            from extensions.chamfer_dist import ChamferDistanceL1
            target=np.asarray(f["y"],np.float32);data["y"]=target
            y=torch.tensor(target,device="cuda",requires_grad=True)
            native_f,native_b=mod.forward,mod.backward
            check(Path(sys.modules["extensions.chamfer_dist"].__file__).resolve()==Path(q["wrappers"][kind]["path"]),"CD wrapper")
            read_pin(q["wrappers"][kind])
            def forward(*args):
                calls["forward"]+=1
                values=native_f(*args)
                data.update({key:cpu(t) for key,t in zip(("d2x","d2y","ix","iy"),values,strict=True)})
                return values
            def backward(*args):
                calls["backward"]+=1
                data.update(upstream_x=cpu(args[-2]),upstream_y=cpu(args[-1]))
                return native_b(*args)
            with patch.object(mod,"forward",forward),patch.object(mod,"backward",backward):
                loss=ChamferDistanceL1(ignore_zeros=False)(x,y)
                gx,gy=torch.autograd.grad(loss,(x,y))
            torch.cuda.synchronize()
            data.update(loss=cpu(loss),grad_x=cpu(gx),grad_y=cpu(gy))
            dx,dy,rx,ry=cd_reference(data["x"],target,data["ix"],data["iy"])
            ref=float((np.sqrt(dx).mean()+np.sqrt(dy).mean())/2)
            data.update(ref_d2x=dx,ref_d2y=dy,ref_grad_x=rx,ref_grad_y=ry,ref_loss=np.asarray(ref))
            check(close(np.sqrt(data["d2x"]),np.sqrt(dx),2e-6,1e-4,both=True)
                  and close(np.sqrt(data["d2y"]),np.sqrt(dy),2e-6,1e-4,both=True)
                  and abs(float(loss)-ref)<=2e-6,"CD distances/loss")
            if not (np.isfinite(data["grad_x"]).all() and np.isfinite(data["grad_y"]).all()):
                result["status"]="NONFINITE_GRADIENT"
                result["zero_distance"] = bool((dx==0).any() or (dy==0).any())
            else:
                check(close(data["grad_x"],rx,1e-4,1e-3,both=True)
                      and close(data["grad_y"],ry,1e-4,1e-3,both=True),"CD gradient reference")
                result["status"]="PASS"
        else:
            from extensions.expansion_penalty.expansion_penalty_module import expansionPenaltyModule
            check(Path(sys.modules["extensions.expansion_penalty.expansion_penalty_module"].__file__).resolve()
                  ==Path(q["wrappers"][kind]["path"]),"MST wrapper")
            read_pin(q["wrappers"][kind])
            group,alpha=f["group"],f["alpha"]
            if f["case"]=="noncontiguous":
                rev=torch.stack((x,x),dim=-1)[...,0]
                check(not rev.is_contiguous() and tuple(rev.shape)==tuple(x.shape),"rejection fixture")
                candidate=rev
            else:
                candidate=x
            if not candidate.is_contiguous():
                check(f["case"]=="noncontiguous","unexpected input layout")
                result["status"]="EXPECTED_REJECT"
            else:
                check(group in (2,16,64) and x.shape[1]%group==0 and x.dtype==torch.float32,"MST input")
                up=torch.linspace(.2,1.1,x.shape[0]*x.shape[1],device="cuda").reshape(x.shape[:2])
                def wrap(fn,name):
                    def checked(*args):
                        calls[name]+=1
                        status=fn(*args)
                        check(status==1,"MST CUDA return "+name)
                        torch.cuda.synchronize()
                        return status
                    return checked
                with patch.object(mod,"forward",wrap(mod.forward,"forward")),patch.object(mod,"backward",wrap(mod.backward,"backward")):
                    dist,idx,mean=expansionPenaltyModule()(x,group,alpha)
                    data.update(dist=cpu(dist),assignment=cpu(idx),mean=cpu(mean),upstream=cpu(up))
                    grad,=torch.autograd.grad((up*dist).sum(),x)
                    data.update(grad=cpu(grad))
                m,native,exact=mst_reference(data["x"],data["dist"],data["assignment"],group,alpha,data["upstream"])
                data.update(ref_mean=np.asarray(m),ref_native=native,ref_exact=exact)
                check(close(data["mean"],m,2e-6,1e-4),"MST mean")
                check(close(data["grad"],native,1e-4,1e-3,both=True),"MST source-end gradient")
                result["status"]="PASS"
                result["exact_gradient_max_difference"]=float(np.max(np.abs(data["grad"]-exact)))
    except Exception as exc:
        result.update(error=repr(exc),status="TECH_FAIL")
    finally:
        data["counts"]=np.array([calls["forward"],calls["backward"]])
        with (output/"arrays.npz").open("xb") as sink:np.savez(sink,**data)
        with (output/"result.json").open("x") as sink:json.dump(result,sink,indent=2,allow_nan=False)
    return 0 if result["status"] in {"PASS","EXPECTED_REJECT","NONFINITE_GRADIENT"} else 1


def main():
    request=Path(sys.argv[1])
    raw=request.read_bytes()
    check(hashlib.sha256(raw).hexdigest()==sys.argv[2],"request hash")
    q=json.loads(raw)
    check(q["status"]=="AWAITING_EXPLICIT_EXECUTION_AUTHORIZATION","unbound readiness")
    check(request.parent==Path(q["stage"]) and request.resolve()==request,"request path")
    check(read_pin(q["worker"])==Path(__file__).read_bytes(),"worker binding")
    read_pin(q["reference"])
    read_pin(q["readiness_receipt"])
    fixtures=json.loads(read_pin(q["fixtures"]))
    f=fixtures[int(sys.argv[3])]
    output=Path(sys.argv[4])
    check(output==Path(q["output"])/f["id"] and output.parent.resolve()==output.parent,"output identity")
    sys.path[:0]=[str(request.parent),q["build_author"],q["build_library"]]
    output.mkdir(mode=0o700)
    raise SystemExit(run(q,f,output))


if __name__=="__main__":main()

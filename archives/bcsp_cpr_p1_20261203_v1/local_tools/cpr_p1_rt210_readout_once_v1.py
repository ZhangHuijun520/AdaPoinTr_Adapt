"""One-use, RT210-only CPR-P1 readout training and initialization."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time

import numpy as np

ARMS=("G","GD","GH","Full","Hperm")
TASKS=("A","R","B")
INIT_SEED=2026120204


def need(valid,message):
    if not valid:
        raise ValueError(message)


def exact(r):
    p=Path(r["path"])
    need(p.is_absolute() and p.resolve(strict=True)==p and p.is_file(),"bound regular path")
    need(record(p)==r,f"asset identity {p.name}")
    return p


def record(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for d in iter(lambda:f.read(2**20),b""):
            h.update(d)
    return dict(path=str(p),bytes=p.stat().st_size,sha256=h.hexdigest())


def hashed_json(p,expected):
    p=Path(p)
    need(p.resolve(strict=True)==p and p.stat().st_size<=2**20,"control path")
    b=p.read_bytes()
    need(hashlib.sha256(b).hexdigest()==expected,"control hash")
    return json.loads(b)


def tensor_sha(x):
    return hashlib.sha256(x.detach().cpu().contiguous().numpy().tobytes()).hexdigest()


def model(torch):
    nn=torch.nn
    return nn.Sequential(nn.Linear(72,64),nn.GELU(),nn.Linear(64,32),nn.GELU(),nn.Linear(32,1)).float().cpu()


def common(torch):
    torch.set_num_threads(1)
    torch.manual_seed(INIT_SEED)
    m=model(torch)
    need(sum(x.numel() for x in m.parameters())==6785,"readout parameter count")
    return dict(seed=INIT_SEED,state=m.state_dict(),rng=torch.get_rng_state())


def masked(features, cases, ids, permutation, arm):
    """The canonical column masks and within-parent H permutation."""
    x=features[cases[:,None],ids].copy()
    if arm in ("G","GH"):
        x[:,:,30:40]=0
    if arm in ("G","GD"):
        x[:,:,40:72]=0
    if arm=="Hperm":
        p=permutation[cases[:,None],(ids%8192)//32].astype(np.int64)
        x[:,:,40:72]=features[cases[:,None],p*32,40:72]
    return x.reshape(-1,72)


def train_step(torch,m,optim,x,y,task):
    optim.zero_grad(set_to_none=True)
    pred=m(torch.from_numpy(x)).flatten()
    target=torch.from_numpy(y)
    if task=="A":
        loss=torch.nn.functional.huber_loss(pred,target,delta=1.)
    else:
        loss=torch.nn.functional.binary_cross_entropy_with_logits(pred,target)
    need(bool(torch.isfinite(loss)),"nonfinite loss")
    loss.backward()
    norm=torch.nn.utils.clip_grad_norm_(m.parameters(),5.,error_if_nonfinite=True)
    optim.step()
    return float(loss.detach()),float(norm)


def exclusive_json(p,x):
    with p.open("x",encoding="utf8",newline="\n") as f:
        json.dump(x,f,allow_nan=False,indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


def save_checkpoint(torch,path,payload):
    tmp=path.with_suffix(".tmp")
    need(not os.path.lexists(path),"fresh checkpoint")
    with tmp.open("xb") as f:
        torch.save(payload,f)
        f.flush()
        os.fsync(f.fileno())
    readback=torch.load(tmp,map_location="cpu",weights_only=True)
    need({k:tensor_sha(v) for k,v in readback["state"].items()}==
         {k:tensor_sha(v) for k,v in payload["state"].items()},"checkpoint state readback")
    os.rename(tmp,path)
    return record(path)


def run(q,request_hash,auth,torch):
    import psutil
    start=time.monotonic()
    need(q["schema"]=="bcsp-cpr-p1-rt210-readout-v1" and q["status"]=="AWAITING_EXPLICIT_AUTHORIZATION"
         and q["execution_authorized"] is False and auth==dict(request_sha256=request_hash,explicit_user_authorization=True),
         "explicit authorization required")
    need(torch.__version__==q["torch_version"] and torch.version.cuda is None,"bound CPU PyTorch")
    need(Path(sys.executable).resolve()==Path(q["python"]).resolve(strict=True),"bound Python")
    need(q["limits"]==dict(seconds=4500,rss_bytes=8*2**30,disk_start_bytes=16*2**30,output_bytes=64*2**20),"budget")
    need(q["arms"]==list(ARMS) and q["tasks"]==list(TASKS) and q["steps_per_head"]==400,"matrix")
    for key in ("audit","baseline_lock","completion"):exact(q[key])
    out=Path(q["output"])
    need(out.parent.resolve(strict=True)==out.parent and not os.path.lexists(out)
         and shutil.disk_usage(out.parent).free>=q["limits"]["disk_start_bytes"],"fresh output and disk floor")
    manifest=json.loads(exact(q["completion"]).read_bytes())["cases"]
    need([r["case_id"] for r in manifest]==q["case_ids"] and len(manifest)==210,"frozen RT order")
    schedule=exact(q["schedule"])
    init=exact(q["initial_state"])
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with np.load(schedule,allow_pickle=False) as z:
        table={k:z[k] for k in z.files}
    need(table["candidate"].shape==(400,8,2,512) and table["case_index"].shape==(400,8)
         and table["Hperm"].shape==(210,256),"schedule shape")
    pt=torch.load(init,map_location="cpu",weights_only=True)
    need(pt["seed"]==INIT_SEED and {k:tensor_sha(v) for k,v in pt["state"].items()}==q["state_tensors"]
         and tensor_sha(pt["rng"])==q["starting_rng_sha256"],"common initialization contract")
    out.mkdir()
    exclusive_json(out/"attempt.json",dict(request_sha256=request_hash))
    receipts=[]
    process=psutil.Process()
    peak=0
    def monitor():
        nonlocal peak
        peak=max(peak,process.memory_info().rss)
        need(peak<=q["limits"]["rss_bytes"] and time.monotonic()-start<q["limits"]["seconds"],"RSS or wall cap")
        need(sum(x.stat().st_size for x in out.iterdir() if x.is_file())<=q["limits"]["output_bytes"],"output cap")
    try:
        features=np.empty((210,16384,72),np.float32)
        targets=np.empty((3,210,16384),np.float32)
        for i,r in enumerate(manifest):
            with np.load(exact(r["normalized"]),allow_pickle=False) as a,np.load(exact(r["supervision"]),allow_pickle=False) as y:
                features[i]=a["features"]
                targets[0,i]=np.log1p(y["a"])
                targets[1,i]=y["r"]
                targets[2,i]=y["b"]
            monitor()
        need(np.isfinite(features).all() and np.isfinite(targets).all(),"finite RT arrays")
        for arm in ARMS:
            for j,task in enumerate(TASKS):
                m=model(torch)
                m.load_state_dict(pt["state"],strict=True)
                torch.set_rng_state(pt["rng"])
                start_rng=tensor_sha(torch.get_rng_state())
                need(start_rng==q["starting_rng_sha256"],"head starting RNG")
                before={k:tensor_sha(v) for k,v in m.state_dict().items()}
                need(before==q["state_tensors"],"paired head initial state")
                optim=torch.optim.AdamW(m.parameters(),lr=.001,betas=(.9,.999),eps=1e-8,
                                        weight_decay=.01,foreach=False,fused=False)
                steps=[]
                for i in range(400):
                    monitor()
                    cases=table["case_index"][i].astype(np.int64)
                    ids=table["candidate"][i].reshape(8,1024).astype(np.int64)
                    x=masked(features,cases,ids,table["Hperm"],arm)
                    y=np.ascontiguousarray(targets[j,cases[:,None],ids].reshape(-1))
                    loss,norm=train_step(torch,m,optim,x,y,task)
                    steps.append(dict(step=i+1,loss=loss,preclip_grad_norm=norm))
                adamw={str(i):int(v["step"].item()) for i,v in optim.state_dict()["state"].items()}
                need(len(adamw)==6 and set(adamw.values())=={400},"400 optimizer steps per tensor")
                nm=arm+"_"+task
                end_rng=tensor_sha(torch.get_rng_state())
                checkpoint=save_checkpoint(torch,out/(nm+"_step400.pt"),dict(state=m.state_dict(),rng=torch.get_rng_state(),
                     request_sha256=request_hash,arm=arm,task=task,step=400))
                ledger=out/(nm+"_ledger.json")
                exclusive_json(ledger,dict(arm=arm,task=task,checkpoint=checkpoint,steps=steps,optimizer_steps=adamw,
                     initial_state=before,final_state={k:tensor_sha(v) for k,v in m.state_dict().items()},
                     starting_rng_sha256=start_rng,ending_rng_sha256=end_rng,schedule_sha256=q["schedule"]["sha256"],
                     exposures=3276800))
                receipts.append(dict(arm=arm,task=task,checkpoint=checkpoint,ledger=record(ledger)))
        monitor()
        exclusive_json(out/"completion.json",dict(status="COMPLETE_AWAITING_FREEZE",request_sha256=request_hash,
            heads=receipts,optimizer_steps=6000,candidate_exposures=49152000,donor_updates=0,
            elapsed_s=time.monotonic()-start,peak_rss_sampled=peak,CA_HO_access=0))
    except BaseException as error:
        exclusive_json(out/"failure.json",dict(status="FAILED_STOP_NO_RETRY",request_sha256=request_hash,
            completed_heads=receipts,error=str(error),elapsed_s=time.monotonic()-start))
        raise


if __name__=="__main__":
    a=argparse.ArgumentParser()
    for key in ("request","request-sha256","authorization","authorization-sha256"):
        a.add_argument("--"+key,required=True)
    args=a.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode,"isolated startup")
    q=hashed_json(args.request,args.request_sha256)
    auth=hashed_json(args.authorization,args.authorization_sha256)
    need(auth==dict(request_sha256=args.request_sha256,explicit_user_authorization=True),"explicit authorization")
    need(exact(q["entry"])==Path(__file__).resolve(),"readout source hash")
    torch_root=Path(q["torch_root"])
    need(torch_root.is_absolute() and torch_root.resolve(strict=True)==torch_root,"Torch runtime root")
    exact(q["torch_package_record"])
    for r in q["runtime_assets"]:
        exact(r)
    sys.path.insert(0,str(torch_root))
    import torch
    need(Path(torch.__file__).resolve().is_relative_to(torch_root),"bound Torch import")
    run(q,args.request_sha256,auth,torch)


"""Run resized methods from the real frozen head and decoder on artificial inputs."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
import torch
from torch import nn

from attention_scaled import attention_arm, mixers
from token_scale import scale_eval_512

root=Path(__file__).resolve().parent
pv=root.parent.parent
j=json.loads((pv/"j0_readonly_v1/PV_SCALE_J0_asset_delta_manifest_v1.json").read_bytes())
scope=json.loads((pv/"g0_s0_preparation_v1/PV_SCALE_S0_no_HO_batch_freeze_v1.json").read_bytes())
hash_bytes=lambda b:hashlib.sha256(b).hexdigest()


def load(name,key):
    row=j["wrapper_sources"][key]
    path=Path(row["path"])
    assert hash_bytes(path.read_bytes())==row["sha256"]
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module


def mock_model(enc,dec,head):
    m=nn.Module()
    m.num_query,m.num_points,m.factor=256,8192,32
    m.base_model=base=nn.Module()
    base.num_query,base.center_num,base.query_selection,base.use_denoise=256,[512,256],"learned_only",False
    base.coarse_pred=head.ObservationAnchoredHead()
    base.encoder=nn.Module()
    base.encoder.blocks=nn.Module()
    base.encoder.blocks.blocks=nn.ModuleList()
    for _ in range(6):
        b=nn.Module()
        b.attn=enc.BidirectionalSpatialMamba(nn.Identity())
        base.encoder.blocks.blocks.append(b)
    base.decoder=dec.LQIDecoder.__new__(dec.LQIDecoder)
    nn.Module.__init__(base.decoder)
    base.decoder.knn=lambda k,x,y:torch.arange(k).expand(y.shape[0],y.shape[1],k)
    base.decoder.coordinate_pe=nn.Linear(3,384,bias=False)
    base.decoder.blocks=nn.ModuleList()
    for _ in range(8):
        b=dec.LQIBlock.__new__(dec.LQIBlock)
        nn.Module.__init__(b)
        b.self_ssm=nn.Identity()
        b.cond_ssm=nn.Identity()
        for name in ("norm1","norm_q","norm_v","norm2","mlp","drop_path1","ls1","drop_path4","ls4","drop_path2","ls2"):
            setattr(b,name,nn.Identity())
        b.local_self_attn=b.local_cross_attn=None
        base.decoder.blocks.append(b)
    return m.eval()


torch.set_num_threads(1)
torch.manual_seed(2026120511)
enc=load("bcsp_mamba_encoder_v1","encoder")
dec=load("bcsp_lqi_decoder_v1","lqi_decoder")
head=load("bcsp_oasg_head_v1","oasg_head")
receipts={}
for count in (256,512):
    for arm in ("M","T"):
        model=mock_model(enc,dec,head)
        old_keys={k:tuple(v.shape) for k,v in model.state_dict().items()}
        if count==512:
            scale_eval_512(model)
            assert old_keys=={k:tuple(v.shape) for k,v in model.state_dict().items()}
        if arm=="T":
            attention_arm(model)
        base=model.base_model
        mods=mixers(model)
        calls=[[] for _ in mods]
        hooks=[m.register_forward_pre_hook(lambda _,a,i=i:calls[i].append(a[0].shape[1])) for i,m in enumerate(mods)]
        x=torch.randn(1,count,384)
        pos=torch.randn(1,count,3)
        with torch.inference_mode():
            for b in base.encoder.blocks.blocks:
                b.attn(x,pos)
            coarse,delta=base.coarse_pred(torch.randn(1,1024),x,pos)
            final=base.decoder(x,x,coarse,pos)
            assert torch.equal(pos+delta,coarse) and final.shape==x.shape and torch.isfinite(final).all()
        for h in hooks:
            h.remove()
        assert calls==[[count]*(2 if arm=="M" else 1)]*6+[
            seq for _ in range(8) for seq in ([count]*(2 if arm=="M" else 1),[2*count])]
        receipts[f"{arm}{count}"]={"calls":sum(map(len,calls)), "condition_length":2*count,
                                    "first_fps_config":base.center_num[0],"second_fps_config":base.center_num[1]}

inputs=[]
for row in scope["three_inference_cases"]:
    blocks={}
    for name in ("frozen_8K","historical_input_only_16K"):
        rec=row[name]
        path=Path(rec["path"])
        assert hash_bytes(path.read_bytes())==rec["sha256"]
        with np.load(path,allow_pickle=False) as f:
            xyz=f["partial"]
            assert xyz.shape==((8192 if name=="frozen_8K" else 16384),3) and xyz.dtype==np.float32
            assert np.isfinite(xyz).all()
            blocks[name]={"file_sha256":rec["sha256"],"partial_sha256":hash_bytes(xyz.tobytes()),"rows":len(xyz)}
    inputs.append({"case_id":row["case_id"],**blocks})
out={"status":"PASS_CPU_LENGTH_CONTRACT","artificial_paths":receipts,"fixed_inputs":inputs,
     "real_model_forwards":0,"cuda_forwards":0,"optimizer_steps":0}
with (root/"cpu_length_contract_receipt.json").open("x",encoding="utf-8") as f:
    json.dump(out,f,indent=2)
    f.write("\n")
print(json.dumps(receipts))

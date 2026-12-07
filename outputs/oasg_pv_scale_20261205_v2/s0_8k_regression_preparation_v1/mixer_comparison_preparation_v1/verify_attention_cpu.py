"""Check the real frozen rewrite points and causal SDPA on CPU."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import torch
from torch import nn
from attention_8k import SDPA, attention_arm, mixers

here=Path(__file__).resolve().parent
j=json.loads((here.parent.parent/"j0_readonly_v1/PV_SCALE_J0_asset_delta_manifest_v1.json").read_bytes())


def frozen(name,key):
    row=j["wrapper_sources"][key]
    path=Path(row["path"])
    assert hashlib.sha256(path.read_bytes()).hexdigest()==row["sha256"]
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module


torch.set_num_threads(1)
torch.manual_seed(1457)
enc=frozen("bcsp_mamba_encoder_v1","encoder")
dec=frozen("bcsp_lqi_decoder_v1","lqi_decoder")

for causal in (False,True):
    m=SDPA(causal)
    x=torch.randn(2,8,384)
    q,k,v=m.qkv(x).reshape(2,8,3,6,64).permute(2,0,3,1,4).unbind(0)
    score=(q@k.transpose(-1,-2))/8
    if causal:
        score=score.masked_fill(torch.ones(8,8,dtype=torch.bool).triu(1),float("-inf"))
    oracle=m.output((score.softmax(-1)@v).transpose(1,2).reshape(2,8,384))
    torch.testing.assert_close(m(x),oracle,atol=1e-6,rtol=1e-5)
    y=x.clone()
    y[:,4:]+=10
    if causal:
        torch.testing.assert_close(m(x)[:,:4],m(y)[:,:4],atol=0,rtol=0)
    else:
        assert not torch.allclose(m(x)[:,:4],m(y)[:,:4])

model=nn.Module()
model.base_model=base=nn.Module()
base.encoder=nn.Module()
base.encoder.blocks=nn.Module()
base.encoder.blocks.blocks=nn.ModuleList()
base.decoder=nn.Module()
base.decoder.blocks=nn.ModuleList()
for _ in range(6):
    b=nn.Module()
    b.attn=enc.BidirectionalSpatialMamba(nn.Identity())
    base.encoder.blocks.blocks.append(b)
for _ in range(8):
    b=dec.LQIBlock.__new__(dec.LQIBlock)
    nn.Module.__init__(b)
    b.self_ssm=b.cond_ssm=nn.Identity()
    for k in ("norm1","norm_q","norm_v","norm2","mlp","drop_path1","ls1","drop_path4","ls4","drop_path2","ls2"):
        setattr(b,k,nn.Identity())
    b.local_self_attn=b.local_cross_attn=None
    base.decoder.blocks.append(b)
model.shared=nn.Linear(1,1)
rng=torch.get_rng_state().clone()
state=attention_arm(model)
assert torch.equal(rng,torch.get_rng_state())
mods=mixers(model)
assert len(mods)==22 and sum(m.causal for m in mods)==8
calls=[[] for m in mods]
hooks=[m.register_forward_pre_hook(lambda m,a,i=i:calls[i].append(a[0].shape[1])) for i,m in enumerate(mods)]
x=torch.randn(1,256,384)
p=torch.randn(1,256,3)
order,inv=enc.lexicographic_order(p)
idx=torch.arange(8).expand(1,256,8)
for block in base.encoder.blocks.blocks:
    block.attn(x,p)
for block in base.decoder.blocks:
    y=block(x,x,p,p,x,x,order,inv,order,idx,idx)
    assert y.shape==x.shape
assert calls==[[512] if m.causal else [256] for m in mods]
for h in hooks:
    h.remove()
receipt=dict(status="PASS",device="CPU",explicit_score_matrix_reference=True,future_perturbation_check=True,
             frozen_method_rewrites=True,mixers=22,causal_mixers=8,sequence_lengths=calls,shared_digest=state)
with (here/"cpu_contract_receipt.json").open("x",encoding="utf-8") as out:
    json.dump(receipt,out,indent=2)
    out.write("\n")
print(json.dumps(receipt))

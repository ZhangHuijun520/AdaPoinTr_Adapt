import json
import random
import sys
import tempfile
from pathlib import Path
import numpy as np
import torch
import pv1_cb_native420_once as native
here=Path(__file__).resolve().parent
base=here.parent
sys.path[:0]=[str(base/"ada8_dn_c_training_preparation_v1"),str(base/"p0_cpu_v1")]
from verify_ada8_dn_c_cpu import install_cpu_imports
install_cpu_imports()
import cb_adapter as cb
from cpu_contract import bind_test_only_imports
bind_test_only_imports()
from pointnet2_ops import pointnet2_utils
torch.set_num_threads(2)
points=torch.rand((1,8192,3),generator=torch.Generator().manual_seed(384))-.5
model_evidence={}
seen=[]
for fold,arms in native.ARMS.items():
 for arm in arms:
  model=cb.construct(arm).eval()
  state=native.state_sha(model)
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp).resolve()
   f=root/"ckpt-last.pth"
   torch.save(dict(base_model=model.state_dict(),fold=fold,arm=arm,updates=3900,request_sha256="1"*64,
                   rng=dict(numpy=np.random.get_state())),f)
   pin=native.file_pin(f)|dict(path=str(f),training_request_sha256="1"*64,model_state_sha256=state)
   native.load_weights(torch,model,pin,fold,arm)
   np.savez(root/"D8.npz",partial=points[0].numpy(),implant=np.array([object()],dtype=object))
   row=dict(input=dict(path=str(root/"D8.npz")),partial_array_sha256=native.sha(points[0].numpy().tobytes()),
            normalization=dict(center=[1,2,3],scale=4))
   d,c,s=native.read_input(np,row)
   np.testing.assert_array_equal(d,points[0].numpy())
   np.testing.assert_array_equal(c,[1,2,3])
   assert s==4
  rec={}
  with native.rng_preserved(torch,np,False,rec):
   out=native.predict(torch,cb,pointnet2_utils,model,arm,points)
   random.random();np.random.rand();torch.rand(())
  children=16 if arm=="PCN8" else 32
  assert out["coarse"].shape==(8192//children,3) and out["dense"].shape==(8192,3)
  np.testing.assert_array_equal(out["parent_index"],np.arange(8192)//children)
  np.testing.assert_array_equal(out["child_slot"],np.arange(8192)%children)
  assert state==native.state_sha(model) and all(p.grad is None for p in model.parameters())
  assert rec["rng_before"]==rec["rng_restored"]!=rec["rng_forward_end"]
  seen.append([fold,arm])
  model_evidence[fold+"_"+arm]=dict(keys=sorted(out),state_retained=True,rng_restored=True)
print(json.dumps(dict(status="NATIVE420_SYNTHETIC_CPU_PASS",entry_sha256=native.file_pin(Path(native.__file__))["sha256"],
 tests=seen,per_arm=model_evidence,forbidden_implant_not_decoded=True,project_forwards=0,cuda_calls=0)))

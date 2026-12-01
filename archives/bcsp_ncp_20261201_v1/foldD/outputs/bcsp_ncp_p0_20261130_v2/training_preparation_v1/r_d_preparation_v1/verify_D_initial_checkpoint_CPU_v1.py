import hashlib, json, torch
from pathlib import Path
d=Path(__file__).resolve().parent
old=Path('outputs/bcsp_sbc_20261128_v2/d1_training_preparation_v1/D1_shared_initial_state_v1.json')
init=json.loads(old.read_bytes())
files=[Path('E:/ResearchBackups/AdaPoinTr/BCSP_OASG/2026-11-25_archive_v1/checkpoints/OASG_A_D_seed2026112102_epoch99_step3900.pth'),Path('E:/ResearchBackups/AdaPoinTr/BCSP_SBC/2026-11-29_key_checkpoints_v1/SBC_R_D_initial_FC_rng.pth')]
def rec(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(2**20),b''):h.update(block)
    return dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=h.hexdigest())
mother,start=map(rec,files)
assert mother['sha256']==init['mother']['sha256']
side=files[1].with_suffix('.pth.sha256')
assert side.read_text().split()==[start['sha256'],files[1].name]
ck=torch.load(files[0],map_location='cpu',weights_only=True)
saved=torch.load(files[1],map_location='cpu',weights_only=True)
ident=ck.get('scq_prime_run_identity')
assert ident==dict(variant='A',fold='D',seed=2026112102) and ck['epoch']==99 and ck['updates']==3900,(ident,ck.get('epoch'),ck.get('updates'))
assert not saved['optimizer']['state'] and saved['mother']['sha256']==mother['sha256'] and saved['fingerprint']==init['model_fingerprint_before_FC_unfreeze']
assert len(saved['torch_CUDA_RNG'])==1 and saved['torch_CUDA_RNG'][0].device.type=='cpu'
fc=saved['FC']
assert set(fc)==set(init['common_FC_tensor_sha256']) and sum(t.numel() for t in fc.values())==442976
for k,v in fc.items():
    assert torch.equal(v,ck['base_model'][k]) and hashlib.sha256(v.contiguous().numpy().tobytes()).hexdigest()==init['common_FC_tensor_sha256'][k],k
with (d/'D_initial_checkpoint_CPU_verification_v1.json').open('x',encoding='utf-8') as f:
    json.dump(dict(status='PASS_FROZEN_D_MOTHER_AND_INITIAL_FC_RNG_CPU',mother=mother,initial_rng=start,initial_contract=rec(old),checkpoint_identity=ident,weights_only=True,FC_tensors=4,FC_parameters=442976,CUDA_calls=0,training_steps=0),f,indent=2)
print('PASS actual D checkpoint identity and saved FC/RNG')

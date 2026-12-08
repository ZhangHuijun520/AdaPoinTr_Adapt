"""Verify native Fold C initialization on server CPU without writing server files."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "native_mt210_preparation_v1"))
from freeze_native210_request import frozen, remote

READINESS_SHA = "a4682404cfaae9604598f2526880ac90836b9135ac29d1b0b3c71833673aed54"


def main():
    r = frozen(ROOT / "foldc_pair_contract_v1/PV_MQ_FOLDC_way2lg_readiness_v1.json", READINESS_SHA)
    old = json.loads((ROOT / "p0_inference_preparation_v1/PV_MQ_P0_INFERENCE_request_v1.json").read_bytes())
    server = r["server"]
    proof = remote(f"""
import  hashlib,json,os,sys
from pathlib import Path
p=Path({old['p0_worker']['path']!r})
assert hashlib.sha256(p.read_bytes()).hexdigest()=={old['p0_worker']['sha256']!r}
g={{'__name__':'check_c'}}
exec(compile(p.read_bytes(),str(p),'exec'),g)
q=json.loads(g['exact']({old['p0_request']!r}).read_bytes())
n,assets=g['collect_native_assets']({{'historical_train_request':{server['historical_request']!r}}})
for row in assets+[q['payload']['attention_8k.py']]:g['exact'](row)
def guard(event,args):
 if event=='open' and not isinstance(args[0],int):
  bits=os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND
  assert not args[2]&bits or os.fsdecode(args[0])=='/dev/null'
sys.addaudithook(guard)
original=g['bind_seed']
def binder(m,r):
 if r!='oasg_entry':return original(m,r)
 assert m.TRAIN_SEED==2026112101 and m.HISTORICAL_B_STATE.startswith('5b1ed063')
 m.TRAIN_SEED=2026120801
 m.HISTORICAL_B_STATE='48d7bf2f71ec7f2b163216183e58d300cc9aebc85a54228a8a2fd1919f4fd03b'
 return m
g['bind_seed']=binder
t,np,h,m,b,a,backend=g['prepare_modules'](n,p.parent,q)
t.set_num_threads(2)
model,proof=m['oasg_entry'].construct(dict(variant='A',fold='C',seed=2026120801),b,n['initialization'],np=np,
 prime=m['prime_entry'],seeded=m['prime_seeded_parent'],lqi=m['lqi_factory'],scq=m['scq_factory'])
h.validate_model(model)
s=h.state_sha(model)
state=lambda:g['complementary'](g['state'](model,h.tensor_sha))
ledger=state()
a.attention_arm(model)
assert ledger==state() and not t.cuda.is_initialized()
print(json.dumps(dict(construction=proof,state={{'M8':s,'T8':h.state_sha(model)}},
 common=hashlib.sha256(json.dumps(ledger,sort_keys=True,separators=(',',':')).encode()).hexdigest(),cuda_initialized=False)))
""")
    pair = json.loads((ROOT / "foldd_pair_contract_v1/PV_MQ_FOLDD_pair_contract_v1.json").read_bytes())
    want = pair["initial_state"]
    if proof["construction"] != {**want["construction"], "run_identity": dict(variant="A", fold="C", seed=2026120801)}:
        raise ValueError("Fold C actual historical-shell construction")
    if proof["state"] != want["expected_per_arm_sha256"] or proof["common"] != want["common_ledger_sha256"]:
        raise ValueError("Fold C real native seed state changed")
    out = HERE / "PV_MQ_T8_C_native_CPU_initialization_readonly_v1.json"
    with out.open("x", encoding="utf8", newline="\n") as f:
        json.dump(dict(status="NATIVE_CPU_CONSTRUCTION_VERIFIED", **proof, new_forward=0, updates=0,
                       remote_writes=0, readiness_sha256=READINESS_SHA), f, sort_keys=True, allow_nan=False)
        f.write("\n")
    print(out.name)


if __name__ == "__main__":
    main()

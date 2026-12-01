
import hashlib as H,json,os,socket
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def sha(b):return H.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents));return p
def read(p):
 p=clean(p);assert p.is_file();return p.read_bytes()
def J(p):return json.loads(read(p))
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_sourceonly_o1g2ql_20261130_v3/NCP_S_C_FC780_execution_request_v1.json')
b=read(p);assert sha(b)=='1281ce87982ee1edac658a2dd28c8015a59ff8609c45d1c2cc219997ae6f59f7';q=json.loads(b);o=clean(q['output'])
def bound(k):
 r=q['bindings'][k];b=read(r['path']);assert len(b)==r['bytes'] and sha(b)==r['sha256'];return b

pair=json.loads(bound('R_C_freeze'));rr=pair['results'];h=pair['request_sha256']
assert pair['status']=='PASS_FORMAL_R_C_V6_POST_TRAINING_FREEZE' and h==q['revision']['paired_R_C_request_sha256']
prior=[r for r in q['reused_assets'] if r['sha256']==rr['order_and_counts']['events_sha256']]
assert len(prior)==1
b=read(prior[0]['path']);assert sha(b)==prior[0]['sha256'] and len(b)==prior[0]['bytes']
s=read(o/'events.jsonl')
def E(b,k):return [x for x in map(json.loads,b.splitlines()) if x['event']==k]
def rows(b):return [[x['record'][k] for k in ('step','epoch','batch_index','case_ids')] for x in E(b,'step_complete')]
assert len(rows(s))==780 and rows(s)==rows(b)
a=E(s,'initial_state');d=E(b,'initial_state');assert len(a)==len(d)==1
assert all(a[0][k]==d[0][k] for k in ('before','after_FC_unfreeze','optimizer_defaults'))
p=E(s,'R_C_pair_binding');assert len(p)==1 and p[0]['receipt_sha256']==q['bindings']['R_C_freeze']['sha256'] and p[0]['R_C_request_sha256']==h
assert p[0]['starting_rng_sha256']==rr['initial_and_rng']['starting_rng_sha256']
assert p[0]['batch_content_keys_sha256']==rr['order_and_counts']['batch_content_keys_sha256']
assert dict(rr['outputs']['counts'],autograd_grad=10)==q['counts']
print(json.dumps(dict(R_C_request_sha256=h,events_sha256=sha(s),paired_steps=780,starting_rng_sha256=p[0]['starting_rng_sha256'],batch_content_keys_sha256=p[0]['batch_content_keys_sha256'],shared_initial_state_and_optimizer_defaults=True,R_C_counts=rr['outputs']['counts'])))

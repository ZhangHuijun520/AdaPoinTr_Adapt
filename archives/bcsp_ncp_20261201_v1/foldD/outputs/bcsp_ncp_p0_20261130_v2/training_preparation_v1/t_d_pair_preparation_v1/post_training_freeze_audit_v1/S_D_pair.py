
import hashlib as H,json,os,socket
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def sha(b):return H.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents));return p
def read(p):
 p=clean(p);assert p.is_file();return p.read_bytes()
def J(p):return json.loads(read(p))
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_D_FC780_o1g2ql_20261201_v1/NCP_T_D_FC780_execution_request_v1.json')
b=read(p);assert sha(b)=='ddfa792e63f65f800904c4ec40c05002d4791c4ca048d8cb7b6375a9036135d1';q=json.loads(b);o=clean(q['output'])
def bound(k):
 r=q['bindings'][k];b=read(r['path']);assert len(b)==r['bytes'] and sha(b)==r['sha256'];return b

k='S_D';pair=json.loads(bound(k+'_freeze'));rr=pair['results'];h=pair['request_sha256']
expected={'R_D':'PASS_FORMAL_NCP_R_D_POST_TRAINING_FREEZE','S_D':'PASS_FORMAL_NCP_S_D_POST_TRAINING_FREEZE','K_D':'PASS_FORMAL_NCP_K_D_POST_TRAINING_FREEZE'}
assert pair['status']==expected[k] and h==q['revision']['paired_'+k+'_request_sha256']
prior=[r for r in q['reused_assets'] if r['sha256']==rr['order_and_counts']['events_sha256']]
assert len(prior)==1
b=read(prior[0]['path']);assert sha(b)==prior[0]['sha256'] and len(b)==prior[0]['bytes']
s=read(o/'events.jsonl')
def E(b,k):return [x for x in map(json.loads,b.splitlines()) if x['event']==k]
def rows(b):return [[x['record'][a] for a in ('step','epoch','batch_index','case_ids')] for x in E(b,'step_complete')]
assert len(rows(s))==780 and rows(s)==rows(b)
a=E(s,'initial_state');d=E(b,'initial_state');assert len(a)==len(d)==1
assert all(a[0][j]==d[0][j] for j in ('before','after_FC_unfreeze','optimizer_defaults'))
p=E(s,k+'_pair_binding');assert len(p)==1 and p[0]['receipt_sha256']==q['bindings'][k+'_freeze']['sha256'] and p[0][k+'_request_sha256']==h
assert p[0]['starting_rng_sha256']==rr['initial_and_rng']['starting_rng_sha256']
assert p[0]['batch_content_keys_sha256']==rr['order_and_counts']['batch_content_keys_sha256']
assert rr['outputs']['counts']==dict(q['counts'],autograd_grad=0 if k=='R_D' else 10)
print(json.dumps(dict(prior_request_sha256=h,events_sha256=sha(s),paired_steps=780,starting_rng_sha256=p[0]['starting_rng_sha256'],batch_content_keys_sha256=p[0]['batch_content_keys_sha256'],shared_initial_state_and_optimizer_defaults=True,prior_counts=rr['outputs']['counts'])))

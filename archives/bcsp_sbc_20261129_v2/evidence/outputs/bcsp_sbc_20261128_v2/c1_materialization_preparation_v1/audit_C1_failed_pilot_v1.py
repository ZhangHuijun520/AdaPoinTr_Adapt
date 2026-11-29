"""Freeze failed attempt with stdlib reads only; no model/NumPy/CUDA imports."""
from pathlib import Path
import hashlib,importlib.util,json
D=Path(__file__).resolve().parent;O=D/'failed_pilot_freeze_audit_v1'
spec=importlib.util.spec_from_file_location('readonly_audit_tools',D/'audit_C1_post_installation_v1.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a);a.O=O
H=a.H;q=json.loads((D/'SBC_C1_pilot15_execution_request_vtsubp_v1.json').read_bytes())
def main():
 O.mkdir(exist_ok=False)
 prefix='''import json,hashlib,stat,zipfile,ast,struct
from pathlib import Path
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
def record(p):
 p=clean(p);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size<=1073741824
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 t=p.lstat();assert (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns)
 return dict(path=str(p),bytes=s.st_size,sha256=h.hexdigest(),mtime_ns=s.st_mtime_ns)
p=clean(REQ);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==HASH;q=json.loads(b)
assert str(Path(sys.executable).resolve())==q['identity']['python_realpath']
'''.replace('REQ',repr(q['control_paths'][0])).replace('HASH',repr(H))
 snapshot=prefix+'''root=clean(q['output']);assert root.is_dir()
files=[record(p) for p in sorted(root.rglob('*')) if p.is_file()]
assert sum(x['bytes'] for x in files)<=q['resources']['output_bytes']
ep=root/'events.jsonl';assert ep.stat().st_size<=4194304
events=[json.loads(s) for s in ep.read_text().splitlines()]
headers={}
for p in sorted(root.glob('*.npz')):
 with zipfile.ZipFile(p) as z:
  assert len(z.namelist())==6 and len(set(z.namelist()))==6
  rows={}
  for n in z.namelist():
   assert n.endswith('.npy') and '/' not in n
   with z.open(n) as f:
    assert f.read(6)==b'\\x93NUMPY';v=f.read(2);width=2 if v[0]==1 else 4
    size=int.from_bytes(f.read(width),'little');assert size<=16384
    rows[n]=ast.literal_eval(f.read(size).decode('latin1').strip())
  headers[p.name]=rows
controls=[record(clean(x)) for x in q['control_paths']]
print(json.dumps(dict(files=files,events=events,cache_headers=headers,controls=controls,completion_exists=os.path.lexists(root/'completion.json'),directories=[str(p) for p in sorted(root.rglob('*')) if p.is_dir()])))
'''
 before=a.probe(snapshot,'failed_snapshot_before')
 assets=prefix+'''rows=q['reused_assets']+list(q['bindings'].values())+[c['labels'] for c in q['cases']]
refs={}
for r in rows:
 if r['path'] in refs:assert refs[r['path']]==r
 refs[r['path']]=r
for r in refs.values():
 v=record(r['path']);assert v['bytes']==r['bytes'] and v['sha256']==r['sha256']
print(json.dumps(dict(count=len(refs),all_hashes_pass=True)))
'''
 verified=a.probe(assets,'frozen_assets')
 after=a.probe(snapshot,'failed_snapshot_after');assert before==after
 auth=json.loads((D/'pilot_execution_attempt_v1'/Path(q['control_paths'][1]).name).read_bytes())
 rt=json.loads((D/'pilot_execution_attempt_v1'/Path(q['control_paths'][2]).name).read_bytes())
 for r in before['controls']:
  local=D/'SBC_C1_pilot15_execution_request_vtsubp_v1.json' if r['path']==q['control_paths'][0] else D/'pilot_execution_attempt_v1'/Path(r['path']).name
  b=local.read_bytes();assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
 assert auth['request_sha256']==rt['request_sha256']==H
 events=before['events'];starts=[e for e in events if e['event']=='call_start'];done=[e for e in events if e['event']=='case_complete'];fail=[e for e in events if e['event']=='failure']
 assert len(starts)==1 and starts[0]['case_id']==q['cases'][0]['case_id'] and starts[0]['counts']==dict(full_forward=1,cache_FC_replay=1,loss=0,backward=0,optimizer_step=0)
 assert len(done)==0 and len(fail)==1 and 'C training payload boundary' in fail[0]['traceback'] and 'cache_sha256=sha(target)' in fail[0]['traceback']
 assert not before['completion_exists'] and set(before['cache_headers'])=={q['cases'][0]['case_id']+'.npz'}
 hdr=next(iter(before['cache_headers'].values()));assert {n:tuple(v['shape']) for n,v in hdr.items()}=={'H.npy':(256,384),'Q.npy':(256,3),'P0.npy':(8192,3),'parent_id.npy':(8192,),'G_to_P.npy':(8192,),'nearest_dense.npy':(8192,)}
 receipt=dict(status='FORMAL_READONLY_FAILED_PILOT_FREEZE_AUDIT_PASS',request_sha256=H,logged_call_start_counts=starts[0]['counts'],completed_case_records=0,saved_cache_files=1,cache_headers_verified=True,frozen_assets=verified,controls_hash_verified=True,before_after_snapshot_identical=True,completion_absent=True,failure_stage='First cache saved; SHA256 readback denied by data boundary',state_RNG_conclusion='Final fingerprint comparison was not reached; state/RNG restoration is UNDETERMINED. No successful admission or reusable cache certification.',call_count_limitation='Counters record dispatch; saved cache and traceback show first capture returned. Separate low-level forward/FC counters were not persisted.',resource_record_count=sum(e['event']=='resource' for e in events),remote_writes=0,new_forward_calls=0,retry=False,cache_reuse_authorized=False)
 a.save('failed_pilot_freeze_receipt_v1.json',receipt);a.save('evidence_sha256_index_v1.json',dict(files=[a.rec(p) for p in sorted(O.iterdir()) if p.is_file()],self_included=False));print(json.dumps(receipt))
if __name__=='__main__':main()

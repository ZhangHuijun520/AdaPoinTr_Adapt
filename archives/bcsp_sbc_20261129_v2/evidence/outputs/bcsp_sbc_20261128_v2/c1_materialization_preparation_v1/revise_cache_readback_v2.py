"""Bounded local revision and real audit-hook regressions; no server mutation."""
from pathlib import Path
import ast,hashlib,json,subprocess,sys
D=Path(__file__).resolve().parent;O=D/'cache_readback_CPU_validation_v2'
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
 assert json.loads((D/'failed_pilot_freeze_audit_v1/failed_pilot_freeze_receipt_v1.json').read_bytes())['status']=='FORMAL_READONLY_FAILED_PILOT_FREEZE_AUDIT_PASS'
 old=D/'sbc_C_pilot15_entry_v1.py';assert rec(old)['sha256']=='49a51655b50f64cc07d6f8c517f56647174fc7463fb6ef23bae9bb07c3f53f85'
 src=old.read_text(encoding='utf-8');needle="    def guard(event,args):\n";assert src.count(needle)==1
 new=src.replace(needle,"    read|={out/(row['case_id']+'.npz') for row in q['cases']}\n"+needle)
 assert new.replace("    read|={out/(row['case_id']+'.npz') for row in q['cases']}\n",'')==src
 ast.parse(new);target=D/'sbc_C_pilot15_entry_v2.py'
 with target.open('x',encoding='utf-8') as f:f.write(new)
 O.mkdir(exist_ok=False)
 child='''from pathlib import Path
import hashlib,importlib.util,json,os,sys,zipfile
entry,base,mode=sys.argv[1:];root=Path(base).resolve();root.mkdir();out=root/'output';out.mkdir()
spec=importlib.util.spec_from_file_location('worker',entry);w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
point=root/'point.npz';label=root/'label.npz';weight=root/'mother.pth'
for p in (point,label,weight):p.write_bytes(b'FROZEN_FIXTURE')
q=dict(cases=[dict(case_id='fixed_0',point=dict(path=str(point)),labels=dict(path=str(label)))],checkpoint=dict(path=str(weight)))
cache=out/'fixed_0.npz';unknown=out/'unexpected.npz';foreign=root/'foreign.npz';foreign.write_bytes(b'FOREIGN')
with zipfile.ZipFile(cache,'x') as z:z.writestr('fixture.npy',b'ARTIFICIAL_CPU_PAYLOAD')
unknown.write_bytes(b'UNEXPECTED')
before=hashlib.sha256(cache.read_bytes()).hexdigest()
guard=w.data_boundary(q,out);sys.addaudithook(guard)
def rejected(path):
 try:path.read_bytes()
 except ValueError as e:assert str(e)=='C training payload boundary';return True
 raise AssertionError('Unexpected permission: '+str(path))
checks=[]
if mode=='old':
 assert rejected(cache);checks.append('old_failure_reproduced_with_real_audit_hook')
else:
 assert hashlib.sha256(cache.read_bytes()).hexdigest()==before;checks.append('exact_cache_SHA256_readback')
 with zipfile.ZipFile(cache) as z:assert z.read('fixture.npy')==b'ARTIFICIAL_CPU_PAYLOAD'
 checks.append('exact_cache_archive_readback')
 for p in (point,label,weight):assert p.read_bytes()==b'FROZEN_FIXTURE'
 checks.append('original_frozen_inputs_still_readable')
 for p in (unknown,foreign,out/'..'/'foreign.npz'):
  assert rejected(p)
 checks.append('unlisted_output_foreign_and_traversal_rejected')
 try:(root/'outside.bin').write_bytes(b'NO')
 except ValueError:pass
 else:raise AssertionError('Outside write allowed')
 checks.append('outside_output_write_rejected')
 with (out/'events.jsonl').open('a') as f:f.write('fixture event\\n')
 checks.append('existing_output_logging_write_preserved')
print(json.dumps(dict(status='PASS',mode=mode,checks=checks,model_calls=0,CUDA_calls=0)))
'''
 cp=O/'real_audit_hook_child_v1.py';cp.write_text(child,encoding='utf-8');compile(child,str(cp),'exec')
 rows=[]
 for mode,entry in [('old',old),('new',target)]:
  p=subprocess.run([sys.executable,'-I','-S','-B',str(cp),str(entry),str(O/mode),mode],capture_output=True,timeout=30)
  v=dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace'),stderr=p.stderr.decode('utf-8','replace'))
  with (O/(mode+'_return.json')).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
  assert p.returncode==0,v;rows.append(json.loads(p.stdout))
 receipt=dict(status='EXACT_CACHE_READBACK_CPU_REGRESSION_PASS',old_entry=rec(old),new_entry=rec(target),test=rec(Path(__file__)),child=rec(cp),checks=rows,production_change='Only add exact output/case_id.npz paths to the protected payload read allowlist; existing no-symlink checks and write boundary unchanged.',model_calls=0,CUDA_calls=0,server_writes=0,request_changed=False,transport_created=False,execution_authorized=False,limitations=['Artificial stdlib cache and actual Python audit hook; not a CUDA or scientific support pass.','Windows symlink creation not tested; original no-symlink expression is byte-identical.'])
 with (O/'CPU_receipt_v2.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
 print(json.dumps(receipt))
if __name__=='__main__':main()

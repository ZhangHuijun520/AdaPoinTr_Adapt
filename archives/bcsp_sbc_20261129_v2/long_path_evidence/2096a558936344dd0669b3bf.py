from pathlib import Path
import hashlib,importlib.util,json,os,sys,zipfile
entry,base,mode=sys.argv[1:];root=Path(base).resolve();root.mkdir();out=root/'output';out.mkdir()
spec=importlib.util.spec_from_file_location('worker',entry);w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
point=root/'point.npz';label=root/'label.npz';weight=root/'mother.pth'
for p in (point,label,weight):p.write_bytes(b'FROZEN_FIXTURE')
q=dict(cases=[dict(case_id='fixed_0',point=dict(path=str(point)),labels=dict(path=str(label)))],checkpoint=dict(path=str(weight)))
q['pilot']=dict(caches=[])
cache=out/'fixed_0.npz';unknown=out/'unexpected.npz';foreign=root/'foreign.npz';foreign.write_bytes(b'FOREIGN')
with zipfile.ZipFile(cache,'x') as z:z.writestr('fixture.npy',b'ARTIFICIAL_CPU_PAYLOAD')
unknown.write_bytes(b'UNEXPECTED')
before=hashlib.sha256(cache.read_bytes()).hexdigest()
pilot=root/'pilot_frozen.npz';pilot.write_bytes(b'FROZEN_PILOT');q['pilot']['caches']=[dict(path=str(pilot))]
guard=w.data_boundary(q,out);sys.addaudithook(guard)
def rejected(path):
 try:path.read_bytes()
 except ValueError as e:assert str(e)=='C training payload boundary';return True
 raise AssertionError('Unexpected permission: '+str(path))
checks=[]
if mode=='old':
 assert rejected(cache);checks.append('old_failure_reproduced_with_real_audit_hook')
else:
 assert pilot.read_bytes()==b'FROZEN_PILOT'
 try:pilot.write_bytes(b'NO')
 except ValueError:pass
 else:raise AssertionError('Frozen pilot write permitted')
 checks.append('frozen_pilot_exact_read_allowed_write_rejected')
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
 with (out/'events.jsonl').open('a') as f:f.write('fixture event\n')
 checks.append('existing_output_logging_write_preserved')
print(json.dumps(dict(status='PASS',mode=mode,checks=checks,model_calls=0,CUDA_calls=0)))

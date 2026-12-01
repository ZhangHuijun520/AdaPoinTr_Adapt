import os
os.environ['CUDA_VISIBLE_DEVICES']=''
from pathlib import Path
import copy,hashlib,json,subprocess,sys,tempfile,time
HERE=Path(__file__).resolve().parent;B=HERE.parent;V3=B/'source_only_revision_v3';V4=B/'provider_binding_revision_v4'
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
q4=json.loads((V4/'pending_request_v4/NCP_R_C_FC780_execution_request_v4.json').read_bytes())
inventory=json.loads((V4/'post_training_failure_metadata_audit_v4/distribution_metadata_receipt.json').read_bytes())['inventory']
for r in inventory:
 p=HERE/'actual_metadata_evidence_v1'/Path(r['path']).name;assert (rec(p)['bytes'],rec(p)['sha256'])==(r['bytes'],r['sha256'])
worker=V3/'ncp_R_C_training_entry_v3.py';assert rec(worker)['sha256']==q4['bindings']['worker']['sha256']
results=[];begun=time.monotonic()
for case in ('v4_missing','top_level_only','minimal_two','all_four','record_parse','hash_mismatch','unknown_distribution','missing_probe','write_denied'):
 with tempfile.TemporaryDirectory(prefix='ncp_metadata_v5_') as td:
  temp=Path(td).resolve();assert temp.parent==Path(tempfile.gettempdir()).resolve()
  root=temp/'project';provider=root/'provider';di=provider/'pointnet2_ops-3.0.0.dist-info';out=root/'output';di.mkdir(parents=True);out.mkdir()
  meta=[]
  for r in inventory:
   p=di/Path(r['path']).name;p.write_bytes((HERE/'actual_metadata_evidence_v1'/p.name).read_bytes());meta.append(rec(p))
  selected=meta
  if case=='v4_missing':selected=[]
  if case=='top_level_only':selected=[r for r in meta if Path(r['path']).name=='top_level.txt']
  if case=='minimal_two':selected=[r for r in meta if Path(r['path']).name in ('top_level.txt','METADATA')]
  if case=='hash_mismatch':(di/'top_level.txt').write_bytes(b'changed_bytes\n')
  if case=='unknown_distribution':
   rogue=provider/'unbound-1.0.dist-info';rogue.mkdir();(rogue/'top_level.txt').write_bytes(b'unbound\n')
  q=dict(parent=dict(project=str(root)),bindings=dict(worker=rec(worker)),metadata=selected,control_paths=[])
  conf=dict(q=q,case=case,out=str(out),provider=str(provider),scan_source=(HERE/'actual_metadata_evidence_v1/actual_Python310_packages_distributions.py').read_text(encoding='utf-8'))
  p=temp/'fixture.json';p.write_text(json.dumps(conf),encoding='utf-8')
  x=subprocess.run([sys.executable,'-I','-S','-B',str(HERE/'metadata_actual_guard_CPU_child_v1.py'),str(p)],capture_output=True,text=True,timeout=20)
  assert x.returncode==0,(case,x.stdout,x.stderr)
  j=json.loads(x.stdout);assert j['status']=='PASS';results.append(j);assert not list(out.iterdir())
receipt=dict(status='PASS',tests=len(results),seconds=time.monotonic()-begun,results=results,worker=rec(worker),metadata_evidence=[rec(HERE/'actual_metadata_evidence_v1'/Path(r['path']).name) for r in inventory],scan_function=rec(HERE/'actual_metadata_evidence_v1/actual_Python310_packages_distributions.py'),real_CUDA_calls=0,training_steps=0,production_source_modified=False,server_operations=0,limits='Actual frozen metadata and unchanged production file guard; exact installed remote packages_distributions function executed with local Python3.10 PathDistribution implementation and a bounded actual distribution iterator. No full Mamba/transformers import, no GPU or full startup qualification.')
with (HERE/'CPU_actual_metadata_receipt_v1.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
print(json.dumps(dict(status='PASS',tests=len(results),seconds=receipt['seconds'])))

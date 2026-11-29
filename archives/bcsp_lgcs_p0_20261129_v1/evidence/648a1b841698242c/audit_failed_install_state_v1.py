"""Bounded read-only failed installer process/target-state audit. No retry."""
from pathlib import Path
import base64
import hashlib
import importlib.util
import json
import zlib

D=Path(__file__).resolve().parent
E=D/'failed_install_readonly_audit_v1'

def main():
    E.mkdir(exist_ok=False)
    mapping=D/'transport_iu955s_v1/LGCS_P0_first2_native6_iu955s_install_mapping_v1.json'
    assert hashlib.sha256(mapping.read_bytes()).hexdigest()=='48a24ffb077cec0001ad13d6f931db0eab4ea800bf43faa2be98bb7f9bae84ed'
    m=json.loads(mapping.read_bytes())
    spec=importlib.util.spec_from_file_location('lgcs_bounded_read',D/'read_server_v1.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);mod.D=E
    old=(D/'authorized_installation_v1/remote_install_source_v1.py').read_bytes()
    blob=base64.b85encode(zlib.compress(old,9)).decode()
    expression='exec(__import__("zlib").decompress(__import__("base64").b85decode("'+blob+'")))'
    expression_sha=hashlib.sha256(expression.encode()).hexdigest()
    code='''import hashlib,stat,time
root=ROOT
paths=TARGETS
rows=[]
for name in paths:
 p=Path(name.replace('<R>',root));exists=os.path.lexists(p)
 row=dict(path=str(p),exists=exists)
 if exists:
  a=p.lstat();row.update(mode=a.st_mode,bytes=a.st_size,is_dir=stat.S_ISDIR(a.st_mode),is_regular=stat.S_ISREG(a.st_mode),symlink=stat.S_ISLNK(a.st_mode))
 rows.append(row)
entries=sorted((p for p in Path('/proc').iterdir() if p.name.isdigit()),key=lambda p:int(p.name))
assert len(entries)<=8192
matches=[];unreadable=[]
for p in entries:
 pid=int(p.name)
 if pid==os.getpid():continue
 try:
  with (p/'cmdline').open('rb') as f:b=f.read(16385)
  assert len(b)<=16384
  args=b.split(b'\\0');exact=any(hashlib.sha256(x).hexdigest()==EXPR for x in args)
  worker=any(b'lgcs_pilot2_entry_v1.py' in x or b'lgcs_pilot2_launcher_v1.py' in x for x in args)
  if exact or worker:matches.append(dict(pid=pid,failed_installer_exact=exact,LGCS_worker_or_launcher=worker))
 except FileNotFoundError:pass
 except PermissionError:unreadable.append(pid)
print(json.dumps(dict(hostname=socket.gethostname(),uid=os.getuid(),targets=rows,matching_processes=matches,unreadable_process_pids=unreadable,processes_seen=len(entries),server_unix_time=time.time(),server_writes=0)))
'''
    paths=m['directories_to_create']+[r['target'] for r in m['files']]+[m['output'],m['launcher_evidence_root']]+[m['controls'][k] for k in ('authorization','runtime')]
    import re
    values=dict(ROOT=repr(m['new_install_root']),TARGETS=repr([x.replace(m['new_install_root'],'<R>') for x in paths]),EXPR=repr(expression_sha))
    code=re.sub(r'\b(ROOT|TARGETS|EXPR)\b',lambda x:values[x.group()],code)
    result=mod.probe('failed_process_and_targets',code)
    assert result['uid']==1000
    assert not any(x['exists'] for x in result['targets'])
    assert not result['matching_processes']
    receipt=dict(status='READONLY_FAILED_INSTALL_STATE_NO_TARGETS_NO_MATCHING_PROCESS',target_paths_checked=len(paths),installation_directories_absent=2,file_targets_absent=11,output_and_launch_evidence_absent=True,authorization_and_runtime_absent=True,processes_seen=result['processes_seen'],unreadable_process_pids=result['unreadable_process_pids'],process_scope='Exact failed installer expression and LGCS worker/launcher argv markers; no general claim about unrelated processes',failure_before_first_mkdir_consistent_with_actual_state=True,remote_operations='READ_ONLY',server_writes=0,reinstallation=False,model_calls=0,new_install_attempt_authorized=False)
    mod.put(E/'failed_state_audit_receipt_v1.json',receipt)
    print(json.dumps(receipt))

if __name__=='__main__':main()

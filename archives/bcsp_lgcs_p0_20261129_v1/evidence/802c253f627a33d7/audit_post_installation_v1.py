"""Independent post-install freeze audit: fresh reads only, never execute payload."""
from pathlib import Path
import hashlib
import importlib.util
import json

D=Path(__file__).resolve().parent
E=D/'post_installation_freeze_audit_v1'

def main():
    E.mkdir(exist_ok=False)
    mp=D/'transport_iu955s_v1/LGCS_P0_first2_native6_iu955s_install_mapping_v1.json'
    mh=hashlib.sha256(mp.read_bytes()).hexdigest()
    assert mh=='48a24ffb077cec0001ad13d6f931db0eab4ea800bf43faa2be98bb7f9bae84ed'
    m=json.loads(mp.read_bytes());qh=m['request_sha256'];qp=m['controls']['request']
    spec=importlib.util.spec_from_file_location('lgcs_postinstall_read',D/'read_server_v1.py')
    probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe);probe.D=E
    prefix="import hashlib,stat\np=Path("+repr(qp)+");b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=="+repr(qh)+"\nq=json.loads(b)\nassert os.getuid()==q['identity']['uid'] and str(Path(sys.executable).resolve())==q['identity']['python_realpath']\n"
    inventory=probe.probe('installed_root_members',prefix+'''root=Path(q['install_root']);assert root.resolve(strict=True)==root and not any(x.is_symlink() for x in (root,*root.parents))
todo=[root];rows=[];dirs=[]
while todo:
 d=todo.pop();dirs.append(str(d));children=list(d.iterdir());assert len(children)<=32
 for p in children:
  a=p.lstat();assert not stat.S_ISLNK(a.st_mode)
  if stat.S_ISDIR(a.st_mode):todo.append(p)
  else:
   assert stat.S_ISREG(a.st_mode);h=hashlib.sha256()
   with p.open('rb') as f:
    for block in iter(lambda:f.read(1048576),b''):h.update(block)
   z=p.stat();assert (a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns)
   rows.append(dict(path=str(p),bytes=z.st_size,sha256=h.hexdigest()))
 assert len(rows)+len(dirs)+len(todo)<=32
print(json.dumps(dict(files=sorted(rows,key=lambda x:x['path']),directories=sorted(dirs),request_sha256=hashlib.sha256(b).hexdigest(),request_pending=q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and q['execution_authorized'] is False,case_ids=[r['case_id'] for r in q['cases']],counts=q['counts'],identity=q['identity'])))
''')
    expected=sorted([dict(path=x['target'],bytes=x['bytes'],sha256=x['sha256']) for x in m['files']],key=lambda x:x['path'])
    assert inventory['files']==expected and inventory['directories']==sorted(m['directories_to_create'])
    assert inventory['request_pending'] and inventory['counts']==m['counts']
    assert inventory['case_ids']==['train__031__bilateral','train__025__frontoorbital'] and inventory['identity']==m['identity']
    assets=[]
    for start in range(0,57,8):
        code=prefix+'''rows=q['reused_assets'][START:STOP]
for r in rows:
 p=Path(r['path']);assert p.is_file() and p.resolve(strict=True)==p and not any(x.is_symlink() for x in (p,*p.parents))
 a=p.stat();h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 z=p.stat();assert (a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns)
 assert z.st_size==r['bytes'] and h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=rows)))
'''
        code=code.replace('START',str(start)).replace('STOP',str(start+8))
        assets+=probe.probe('reused_assets_'+str(start//8+1).zfill(2),code)['verified']
    assert assets==m['reused_assets'] and len(assets)==57
    boundary=probe.probe('execution_boundary_processes',prefix+'''import subprocess,time
paths=[q['output'],q['launcher_evidence_root'],q['controls']['authorization'],q['controls']['runtime']]
absent=[dict(path=s,absent=not os.path.lexists(s)) for s in paths]
entries=[p for p in Path('/proc').iterdir() if p.name.isdigit()];assert len(entries)<=8192
matching=[];unreadable=[]
for p in entries:
 if int(p.name)==os.getpid():continue
 try:
  with (p/'cmdline').open('rb') as f:args=f.read(16385)
  assert len(args)<=16384
  if any(x in args for x in (b'lgcs_pilot2_entry_v1.py',b'lgcs_pilot2_launcher_v1.py')):matching.append(int(p.name))
 except FileNotFoundError:pass
 except PermissionError:unreadable.append(int(p.name))
i=q['identity'];gpu=subprocess.check_output(['/usr/bin/nvidia-smi','--id='+i['gpu_uuid'],'--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free','--format=csv,noheader,nounits'],text=True,timeout=8).strip()
v=os.statvfs(q['install_root'])
print(json.dumps(dict(paths=absent,LGCS_worker_launcher_pids=matching,unreadable_process_pids=unreadable,processes_seen=len(entries),GPU=gpu,disk_free_bytes=v.f_bavail*v.f_frsize,server_unix_time=time.time(),payloads_executed=False)))
''')
    assert all(x['absent'] for x in boundary['paths']) and not boundary['LGCS_worker_launcher_pids'] and not boundary['unreadable_process_pids']
    fields=[x.strip() for x in boundary['GPU'].split(',')]
    assert fields[:4]==[m['identity'][k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')]
    receipt=dict(status='FORMAL_READONLY_POST_INSTALLATION_FREEZE_AUDIT_PASS',request_sha256=qh,mapping_sha256=mh,installed_files_rehashed=11,exact_directories=2,no_extra_files_or_directories=True,reused_assets_rehashed=57,pending_request_and_case_counts_match=True,execution_boundary=boundary,server_writes=0,model_calls=0,installation_instant_readback_not_reused_as_audit=True,execution_authorized=False,scientific_gate_passed=False,P0A_READY=False,next='Separate exact-request-hash single execution authorization; recheck launch conditions first. No automatic execution.')
    probe.put(E/'formal_post_installation_freeze_receipt_v1.json',receipt)
    probe.put(E/'evidence_hash_index_v1.json',dict(files=[dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(E.iterdir()) if p.is_file()],includes_self=False))
    print(json.dumps(dict(status=receipt['status'],installed_files=11,directories=2,reused_assets=57,model_calls=0,server_writes=0)))

if __name__=='__main__':main()

"""Post-diagnostic fresh inventory/hash/state summary. Standard library, read-only."""
from pathlib import Path
import importlib.util
import json
import hashlib
D=Path(__file__).resolve().parent
E=D/'post_diagnostic_freeze_audit_v1'

def main():
    E.mkdir(exist_ok=False)
    s=importlib.util.spec_from_file_location('lgcs_freeze_read',D/'read_server_v1.py');mod=importlib.util.module_from_spec(s);s.loader.exec_module(mod);mod.D=E
    qpath=D/'final_freeze_v1/LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json'
    H=hashlib.sha256(qpath.read_bytes()).hexdigest();q=json.loads(qpath.read_bytes())
    prefix="import hashlib,stat\np=Path("+repr(q['controls']['request'])+");b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=="+repr(H)+"\nq=json.loads(b)\n"
    inventory=mod.probe('fresh_output_and_launch_inventory',prefix+'''roots=[Path(q['output']),Path(q['launcher_evidence_root'])]
rows=[];dirs=[]
for root in roots:
 assert root.resolve(strict=True)==root and not any(p.is_symlink() for p in (root,*root.parents))
 todo=[root]
 while todo:
  p=todo.pop();dirs.append(str(p));children=list(p.iterdir());assert len(children)<=64
  for p in children:
   a=p.lstat();assert not stat.S_ISLNK(a.st_mode)
   if stat.S_ISDIR(a.st_mode):todo.append(p);continue
   assert stat.S_ISREG(a.st_mode);h=hashlib.sha256()
   with p.open('rb') as f:
    for b in iter(lambda:f.read(1048576),b''):h.update(b)
   z=p.stat();assert (a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns)
   rows.append(dict(path=str(p),bytes=z.st_size,sha256=h.hexdigest()))
  assert len(rows)+len(dirs)+len(todo)<=64
print(json.dumps(dict(files=rows,directories=dirs,server_writes=0)))
''')
    # Fresh exact rehash of all installed and reused assets, including final donor.
    bindings=q['reused_assets']+q['payload_assets']+[dict(path=q['controls']['request'],bytes=qpath.stat().st_size,sha256=H)]
    verified=[]
    for start in range(0,len(bindings),8):
        code=prefix+'''rows=(q['reused_assets']+q['payload_assets']+[dict(path=str(p),bytes=len(b),sha256=HASH)])[START:STOP]
for r in rows:
 p=Path(r['path']);assert p.is_file() and p.resolve()==p and not any(x.is_symlink() for x in (p,*p.parents));a=p.stat();h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 z=p.stat();assert (a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns) and z.st_size==r['bytes'] and h.hexdigest()==r['sha256']
print(json.dumps(dict(verified=len(rows))))
'''.replace('HASH',repr(H)).replace('START',str(start)).replace('STOP',str(start+8))
        got=mod.probe('frozen_assets_'+str(start//8+1).zfill(2),code);assert got['verified']==len(bindings[start:start+8]);verified+=bindings[start:start+8]
    controls=mod.probe('controls_and_processes',prefix+'''paths=[q['controls'][k] for k in ('authorization','runtime')]
rows=[]
for name in paths:
 p=Path(name);assert p.resolve()==p and not any(x.is_symlink() for x in (p,*p.parents));b=p.read_bytes();assert len(b)<262144
 rows.append(dict(path=name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
entries=[p for p in Path('/proc').iterdir() if p.name.isdigit()];assert len(entries)<=8192
matches=[];unreadable=[]
for p in entries:
 if int(p.name)==os.getpid():continue
 try:
  with (p/'cmdline').open('rb') as f:b=f.read(16385)
  assert len(b)<=16384
  if any(x in b for x in (b'lgcs_pilot2_entry_v1.py',b'lgcs_pilot2_launcher_v1.py')):matches.append(int(p.name))
 except FileNotFoundError:pass
 except PermissionError:unreadable.append(int(p.name))
print(json.dumps(dict(controls=rows,matching_processes=matches,unreadable_pids=unreadable,processes_seen=len(entries))))
''')
    assert not controls['matching_processes'] and not controls['unreadable_pids']
    # Download exact existing files; no server archive creation or payload execution.
    downloads=[]
    for r in inventory['files']+controls['controls']:
        remote=Path(r['path']); category='output' if remote.parent.as_posix()==q['output'] else 'launch' if remote.parent.as_posix()==q['launcher_evidence_root'] else 'controls'
        target=E/'evidence'/category/remote.name;downloads.append(dict(remote=r,local=str(target.resolve())))
    mod.put(E/'download_plan_v1.json',dict(files=downloads,remote_assets_rehashed=len(verified),server_writes=0))
    print(json.dumps(dict(status='REMOTE_FRESH_READONLY_INVENTORY_PASS',files=len(inventory['files']),download_files=len(downloads),frozen_assets=len(verified),server_writes=0)))

if __name__=='__main__':main()

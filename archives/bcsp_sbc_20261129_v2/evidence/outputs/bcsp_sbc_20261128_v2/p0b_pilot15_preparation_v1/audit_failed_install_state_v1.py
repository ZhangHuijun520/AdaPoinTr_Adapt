"""One bounded read-only state audit after timeout. No remote mutation or retry."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib
HERE=Path(__file__).resolve().parent
OUT=HERE/'failed_install_state_readonly_v1'
def save(name,obj):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(obj,f,indent=2,ensure_ascii=False)
def probe(code,name):
    prefix="import socket,os\nassert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)\n"
    code=prefix+code;compile(code,'<readonly-state>','exec')
    payload=base64.b64encode(zlib.compress(code.encode(),9)).decode()
    cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+payload+'\')))"'
    assert len(cmd.encode())<=2048
    (OUT/(name+'_probe.py')).open('x',encoding='utf-8').write(code)
    r=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','20','--',cmd],capture_output=True,timeout=30)
    if r.returncode:
        save(name+'_failure.json',dict(returncode=r.returncode,stdout=r.stdout.decode('utf-8','replace')[-2000:],stderr=r.stderr.decode('utf-8','replace')[-2000:]))
        raise RuntimeError('read-only call failed; no retry')
    observed=json.loads(r.stdout);save(name+'.json',observed)
    return observed
def main():
    mapping_path=HERE/'transport_mt93wz_v1/SBC_P0b_pilot15_mt93wz_install_mapping_v1.json'
    assert hashlib.sha256(mapping_path.read_bytes()).hexdigest()=='3f7451cec988f9bcae933ea522ba3c8d0b24f8fb693f6004b47a429e2f2c71c2'
    m=json.loads(mapping_path.read_bytes());OUT.mkdir(exist_ok=False)
    old=(HERE/'installation_attempt_v1/remote_install_once_v1.py').read_bytes()
    marker=base64.b64encode(zlib.compress(old,9)).decode()[:128]
    code='''import json,time
from pathlib import Path
start=time.monotonic();hits=[];denied=0;raced=0;scanned=0;total=0
paths=list(Path('/proc').iterdir());assert len(paths)<8192
for p in paths:
 if not p.name.isdigit() or int(p.name)==os.getpid():continue
 assert time.monotonic()-start<10
 scanned+=1
 try:
  with (p/'cmdline').open('rb') as f:b=f.read(65537)
  assert len(b)<=65536;total+=len(b);assert total<8388608
  if MARKER.encode() in b:
   status=(p/'status').read_text()
   hits.append(dict(pid=int(p.name),status_lines=[l for l in status.splitlines() if l.startswith(('Name:','State:','Uid:','PPid:'))]))
 except PermissionError:denied+=1
 except (FileNotFoundError,ProcessLookupError):raced+=1
print(json.dumps(dict(hostname=socket.gethostname(),scope='current container visible procfs only',exact_install_payload_matches=hits,scanned=scanned,denied=denied,raced=raced,cmdline_bytes=total,seconds=time.monotonic()-start)))
'''.replace('MARKER',repr(marker))
    processes=probe(code,'process_before')
    def inventory(name):
        code='''import json,stat
from pathlib import Path
paths=PATHS
def info(s):
 p=Path(s);r=dict(path=s)
 try:
  t=p.lstat();r.update(exists=True,mode=stat.S_IFMT(t.st_mode),symlink=stat.S_ISLNK(t.st_mode),directory=stat.S_ISDIR(t.st_mode),bytes=t.st_size)
  linked=any(x.is_symlink() for x in (p,*p.parents));r['linked_component']=linked
  if r['directory'] and not linked:
   entries=list(p.iterdir());assert len(entries)<=64
   r['entries']=sorted(x.name for x in entries)
 except FileNotFoundError:r['exists']=False
 return r
print(json.dumps([info(s) for s in paths]))
'''.replace('PATHS',repr(m['directories_to_create']+[m['output_must_be_absent']]+m['runtime_controls_must_be_absent']))
        return probe(code,name)
    before=inventory('roots_controls_before')
    targets=[]
    for i in range(0,21,5):
        rows=m['files'][i:i+5]
        code='''import json,hashlib,stat
from pathlib import Path
rows=ROWS;out=[]
for r in rows:
 p=Path(r['target']);v=dict(target=r['target'],member=r['member'])
 try:
  t=p.lstat();linked=any(x.is_symlink() for x in (p,*p.parents))
  v.update(exists=True,regular=stat.S_ISREG(t.st_mode),linked_component=linked,bytes=t.st_size)
  if v['regular'] and not linked:
   assert t.st_size<=131072
   with p.open('rb') as f:b=f.read(131073)
   assert len(b)==t.st_size;v['sha256']=hashlib.sha256(b).hexdigest()
   v['matches_frozen']=len(b)==r['bytes'] and v['sha256']==r['sha256']
 except FileNotFoundError:v.update(exists=False,matches_frozen=False)
 out.append(v)
print(json.dumps(out))
'''.replace('ROWS',repr(rows))
        targets.extend(probe(code,'targets_%02d'%(i//5)))
    after=inventory('roots_controls_after')
    processes_after=probe((OUT/'process_before_probe.py').read_text().split('\n',2)[2],'process_after')
    present=[r for r in targets if r['exists']];matched=[r for r in present if r.get('matches_frozen')]
    active=processes['exact_install_payload_matches']+processes_after['exact_install_payload_matches']
    root_present=[r for r in after[:2] if r['exists']]
    stable=before==after
    if not active and not present and not root_present and stable:
        status='VISIBLE_INSTALL_PROCESS_ABSENT_ALL21_TARGETS_AND2_DIRECTORIES_ABSENT'
    elif not active and len(matched)==21 and len(root_present)==2 and stable:
        status='VISIBLE_INSTALL_PROCESS_ABSENT21_TARGETS_MATCH_REQUIRE_FORMAL_INSTALL_AUDIT'
    else:status='PARTIAL_OR_UNRESOLVED_STATE_NO_RETRY'
    receipt=dict(status=status,request_sha256=m['request_sha256'],exact_payload_process_matches=len(active),
        process_scope='current container visible procfs; no host-global process claim',
        targets_checked=len(targets),targets_present=len(present),targets_matching_frozen=len(matched),
        targets_absent=21-len(present),directories_present=len(root_present),directory_snapshots_stable=stable,
        remote_writes=0,reinstall_attempted=False,overwrite_or_delete=False,model_calls=0,
        limitation='Current state does not establish the historical cause of the transport timeout.',
        next='If all absent, revise only local transport call to bounded short entry; new installation attempt requires separate authorization.')
    save('failed_install_state_receipt_v1.json',receipt)
    save('evidence_hash_index_v1.json',dict(files=[dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(OUT.iterdir()) if p.is_file()],self_included=False))
    print(json.dumps(receipt))
if __name__=='__main__':main()

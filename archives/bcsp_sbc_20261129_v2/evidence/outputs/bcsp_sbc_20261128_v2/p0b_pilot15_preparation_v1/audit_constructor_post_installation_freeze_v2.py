"""Independent fresh read-back of SBC install and reused assets, no model imports."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib
HERE=Path(__file__).resolve().parent
OUT=HERE/'constructor_request_v2/post_installation_freeze_audit_v2'
def sha(b):return hashlib.sha256(b).hexdigest()
def save(name,v):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False)
def probe(code,name):
    code="import os,socket\nassert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)\n"+code
    compile(code,'<formal-install-audit-readonly>','exec')
    encoded=base64.b64encode(zlib.compress(code.encode(),9)).decode()
    cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+encoded+'\')))"'
    assert len(cmd.encode())<=2048
    (OUT/(name+'_probe.py')).open('x',encoding='utf-8').write(code)
    p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
    if p.returncode:
        save(name+'_failure.json',dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace')[-2500:],stderr=p.stderr.decode('utf-8','replace')[-2500:]))
        raise RuntimeError('formal read-only audit failed; no retry')
    v=json.loads(p.stdout);save(name+'.json',v);return v
def main():
    t=HERE/'constructor_request_v2/transport_mt93wz_v2'
    for r in json.loads((t/'local_artifact_sha256_index_v2.json').read_bytes())['files']:
        b=Path(r['path']).read_bytes();assert len(b)==r['bytes'] and sha(b)==r['sha256']
    mp=t/'SBC_P0b_constructor_request_mt93wz_install_mapping_v2.json';m=json.loads(mp.read_bytes())
    assert sha(mp.read_bytes())=='1185624b738fbd9c0ed28023c4c34cc6575f79649b6bbec4ece08c316a116cc8'
    qpath=HERE/'constructor_request_v2/SBC_P0b_pilot15_execution_request_mt93wz_v2.json';q=json.loads(qpath.read_bytes())
    assert sha(qpath.read_bytes())==m['request_sha256']
    prior=json.loads((HERE/'constructor_request_v2/installation_attempt_v1/installation_receipt_v1.json').read_bytes())
    assert prior['status']=='V2_TWO_FILE_NO_OVERWRITE_INSTALLATION_COMPLETE'
    OUT.mkdir(exist_ok=False)
    def inventory(name):
        code='''import json,stat
from pathlib import Path
root=Path(ROOT);dirs=DIRS;expected=EXPECTED
def clean(p):
 assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 return p
allfiles=[];alldirs=[];metadata=[]
for s in dirs:
 p=clean(Path(s));t=p.lstat();assert stat.S_ISDIR(t.st_mode) and t.st_uid==1000
 alldirs.append(str(p));entries=list(p.iterdir());assert len(entries)<=32
 metadata.append(dict(path=str(p),mode=stat.S_IMODE(t.st_mode),uid=t.st_uid,mtime_ns=t.st_mtime_ns,entries=sorted(x.name for x in entries)))
 for p2 in entries:
  t2=p2.lstat();assert not stat.S_ISLNK(t2.st_mode)
  if stat.S_ISREG(t2.st_mode):allfiles.append(str(p2))
  else:assert stat.S_ISDIR(t2.st_mode) and str(p2) in dirs
assert sorted(allfiles)==sorted(expected) and sorted(alldirs)==sorted(dirs)
absent=ABSENT
for s in absent:assert not os.path.lexists(clean(Path(s))),s
print(json.dumps(dict(hostname=socket.gethostname(),uid=os.getuid(),directories=metadata,files=sorted(allfiles),absent=absent)))
'''
        replace={'ROOT':repr(m['new_install_root']),'DIRS':repr(m['directories_to_create']),
                 'EXPECTED':repr([r['target'] for r in m['files']]),
                 'ABSENT':repr([m['output_must_be_absent']]+m['runtime_controls_must_be_absent'])}
        for k,v in replace.items():code=code.replace(k,v)
        return probe(code,name)
    before=inventory('inventory_before')
    rows=[dict(path=r['target'],bytes=r['bytes'],sha256=r['sha256'],kind='installed') for r in m['files']]
    rows += [dict(path=p,**r,kind='reused') for p,r in m['reused_assets'].items()]
    rows += [dict(m['upload'],kind='upload')]
    for suffix in ('.sha256','.size'):
        p=t/(Path(m['upload']['path']).name+suffix);b=p.read_bytes()
        rows.append(dict(path='/home/jovyan/'+p.name,bytes=len(b),sha256=sha(b),kind='checksum'))
    oldqpath=HERE/'SBC_P0b_pilot15_execution_request_mt93wz_v1.json';oldq=json.loads(oldqpath.read_bytes())
    assert sha(oldqpath.read_bytes())=='69174bf793e0cd6ef1891233c0b18cdbf430eff9de6b799d1bd0601afc9f613f'
    old_snapshot=json.loads((HERE/'failed_pilot_freeze_audit_v1/failure_artifacts_after.json').read_bytes())
    for r in old_snapshot['files']:
        rows.append(dict(path=oldq['output']+'/'+r['relative_path'],bytes=r['bytes'],sha256=r['sha256'],kind='preserved_failure'))
    rows.append(dict(path=oldq['control_paths'][0],bytes=oldqpath.stat().st_size,sha256=sha(oldqpath.read_bytes()),kind='preserved_failure'))
    for index,name in enumerate(('authorization_v1.json','runtime_v1.json'),1):
        b=(HERE/'pilot_execution_attempt_v1'/name).read_bytes()
        rows.append(dict(path=oldq['control_paths'][index],bytes=len(b),sha256=sha(b),kind='preserved_failure'))
    results=[]
    for i in range(0,len(rows),5):
        code='''import json,hashlib,stat
from pathlib import Path
rows=ROWS;out=[]
for r in rows:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 digest=h.hexdigest();assert digest==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=digest,uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
'''.replace('ROWS',repr(rows[i:i+5]))
        results.extend(probe(code,'hash_batch_%02d'%(i//5)))
    after=inventory('inventory_after');assert before==after
    installed=[r for r in results if r['kind']=='installed'];reused=[r for r in results if r['kind']=='reused']
    preserved=[r for r in results if r['kind']=='preserved_failure'];assert len(preserved)==4
    assert len(installed)==2 and len(reused)==88
    assert q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and q['execution_authorized'] is False
    assert q['counts']==dict(full_forward=15,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0)
    receipt=dict(status='FORMAL_READONLY_POST_INSTALLATION_FREEZE_AUDIT_PASS',
        identity=dict(hostname=before['hostname'],uid=before['uid']),
        installed_files_hash_verified=2,directories_verified=1,exact_file_directory_inventory=True,
        installed_files_single_link_and_owner_verified=True,reused_assets_fresh_hash_verified=88,
        upload_archive_fresh_hash_verified=True,checksum_files_byte_verified=2,
        before_after_inventory_identical=True,output_and_authorization_runtime_absent=True,
        request_sha256=m['request_sha256'],request_status=q['status'],execution_authorized=False,
        future_execution_counts=q['counts'],mapping_sha256=sha(mp.read_bytes()),
        old_failure_records_fresh_hash_verified=4,old_failure_artifacts_unchanged=True,
        remote_writes=0,model_calls=0,installed_modules_imported=False,
        scope_note='Independent fresh reads after installation; no reuse of installation instant-read hashes as audit evidence.',
        limitation='Absent controls/output establish current state only. GPU startup resources must be revalidated upon separately authorized execution.')
    save('post_installation_freeze_receipt_v2.json',receipt)
    save('evidence_sha256_index_v2.json',dict(files=[dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in sorted(OUT.iterdir()) if p.is_file()],self_included=False))
    print(json.dumps(dict(status=receipt['status'],files=2,directories=1,reused=88,remote_writes=0,model_calls=0)))
if __name__=='__main__':main()

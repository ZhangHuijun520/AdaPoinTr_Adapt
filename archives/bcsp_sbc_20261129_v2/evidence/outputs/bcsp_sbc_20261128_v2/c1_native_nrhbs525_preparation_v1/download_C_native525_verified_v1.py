"""Four-file download with independent local archive verification; no scoring."""
from pathlib import Path, PurePosixPath
import base64, datetime, hashlib, json, shutil, subprocess, tarfile, zlib

HERE=Path(__file__).resolve().parent
E=HERE/'local_download_verification_v1'
DEST=Path('E:/ResearchBackups/AdaPoinTr/BCSP_SBC/2026-11-29_foldC_native_development_eval')
sha=lambda b:hashlib.sha256(b).hexdigest()
auditpath=HERE/'post_prediction_freeze_audit_v1/formal_post_prediction_freeze_receipt_v1.json'
audit=json.loads(auditpath.read_bytes())
assert audit['status']=='FORMAL_READONLY_SBC_NATIVE525_POST_PREDICTION_FREEZE_AUDIT_PASS'
assert audit['request_sha256']=='a5ab68cf24717d981ccd411273f31ee47ada448632cbf4c9774398088d8a67c4'
assert audit['archive_members']==530 and audit['predictions']==525
q=json.loads((HERE/'SBC_NRHBS_C_native525_execution_request_vtsubp_v1.json').read_bytes())
scope=json.loads((HERE/'SBC_NRHBS_C_native525_scope_v2.json').read_bytes())
remote=str(PurePosixPath(audit['archive']['path']).parent)
files=['SBC_NRHBS_C_native525.tar.gz','SBC_NRHBS_C_native525.tar.gz.sha256','archive_members.json','archive_members.json.sha256']
E.mkdir(exist_ok=False)
# Recheck identity and the audited four-file fingerprints immediately before transfer.
code=f'''import hashlib,json,socket,os
from pathlib import Path
assert (socket.gethostname(),os.getuid())==({q['identity']['hostname']!r},1000)
p=Path({remote!r});rows=[]
for n in {files!r}:
 f=p/n;a=f.lstat();assert f.resolve(strict=True)==f and f.is_file() and a.st_nlink==1
 h=hashlib.sha256()
 with f.open('rb') as s:
  for b in iter(lambda:s.read(4194304),b''):h.update(b)
 z=f.lstat();assert (a.st_size,a.st_mtime_ns)==(z.st_size,z.st_mtime_ns)
 rows.append(dict(name=n,bytes=a.st_size,sha256=h.hexdigest()))
print(json.dumps(rows))
'''
compile(code,'<download-readonly-check>','exec')
blob=base64.b64encode(zlib.compress(code.encode(),9)).decode()
cmd=q['identity']['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+blob+'\')))"'
assert len(cmd.encode())<=2048
wsl=['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000']
def record(name,p):
    r=dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace'),stderr=p.stderr.decode('utf-8','replace'))
    with (E/(name+'.json')).open('x',encoding='utf-8') as f:json.dump(r,f,indent=2)
    assert p.returncode==0,(name,p.returncode,r['stdout'][:800])
    return r
v=record('remote_four_file_revalidation',subprocess.run(wsl+['exec','--timeout','25','--',cmd],capture_output=True,timeout=35))
remote_rows=json.loads(v['stdout'])
assert remote_rows[0]['bytes']==audit['archive']['bytes'] and remote_rows[0]['sha256']==audit['archive']['sha256']
assert remote_rows[2]['sha256']==audit['listing_sha256']
DEST.mkdir(parents=True,exist_ok=False)
for n in files:
    target=DEST/n;assert not target.exists()
    target_wsl='/mnt/e/'+target.relative_to('E:/').as_posix()
    record(n+'.download',subprocess.run(wsl+['get','--timeout','50',remote+'/'+n,target_wsl],capture_output=True,timeout=60))
    assert target.is_file()
    print('Downloaded '+n,flush=True)
local_rows=[dict(name=n,bytes=(DEST/n).stat().st_size,sha256=sha((DEST/n).read_bytes())) for n in files]
assert local_rows==remote_rows
for n in (files[0],files[2]):assert (DEST/(n+'.sha256')).read_text().split()==[sha((DEST/n).read_bytes()),n]
listing=json.loads((DEST/files[2]).read_bytes());assert len(listing)==530
rows=[];metadata={}
with tarfile.open(DEST/files[0],'r:gz') as t:
    for a in t:
        p=PurePosixPath(a.name)
        assert a.isfile() and not p.is_absolute() and '..' not in p.parts and len(rows)<530 and 0<a.size<=2097152
        raw=t.extractfile(a).read();assert len(raw)==a.size
        rows.append(dict(name=a.name,bytes=len(raw),sha256=sha(raw)))
        if not a.name.startswith('predictions/'):metadata[a.name]=raw
assert rows==listing and len({r['name'] for r in rows})==530
expected=[f'predictions/{arm}_C__{c}.npz' for arm in q['arms'] for c in scope['case_ids']]
assert [r['name'] for r in rows]==expected+['started.json','events.jsonl','manifest.jsonl','inference_complete.json','resources.jsonl']
manifest=[json.loads(l) for l in metadata['manifest.jsonl'].splitlines()]
assert len(manifest)==525
for j,(r,c) in enumerate(zip(manifest,expected),1):assert r['index']==j and r['member']==c and [r['bytes'],r['sha256']]==[rows[j-1]['bytes'],rows[j-1]['sha256']]
receipt=dict(status='SBC_NATIVE525_LOCAL_DOWNLOAD_AND_ALL_MEMBERS_VERIFIED',timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),request_sha256=audit['request_sha256'],backup_directory=str(DEST),files=local_rows,archive_members=530,predictions=525,paired_cases=105,sources=21,arms=q['arms'],formal_remote_audit_sha256=sha(auditpath.read_bytes()),all_local_member_hashes_match=True,cross_device_limitation_retained=True,scoring_started=False,archive_extracted=False)
with (E/'local_download_verification_receipt_v1.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,ensure_ascii=False,indent=2)
for src,n in [(auditpath,'formal_remote_post_prediction_freeze_audit_v1.json'),(E/'local_download_verification_receipt_v1.json','local_download_verification_receipt_v1.json')]:
    assert not (DEST/n).exists();shutil.copyfile(src,DEST/n)
print(json.dumps(receipt,ensure_ascii=True))

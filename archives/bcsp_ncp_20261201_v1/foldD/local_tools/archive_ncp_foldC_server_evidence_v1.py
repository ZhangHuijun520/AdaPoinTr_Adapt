"""Download audited C-fold training evidence and derive a candidate-only cleanup list."""
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import zlib

ROOT=Path(__file__).resolve().parents[1]
NATIVE=ROOT/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/c_native525_preparation_v1'
DEST=Path('E:/ResearchBackups/AdaPoinTr/BCSP_NCP/2026-12-01_foldC_archive_v1')
W=['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000']
HOST='shu-common-25721452-notebook-o1g2ql-0'
COMMON=f'''
import hashlib as h,json,os,socket,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid())==({HOST!r},1000)
def rec(p):
 p=Path(p);s=p.lstat()
 assert p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1
 m=h.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(2**20),b''):m.update(b)
 t=p.lstat();assert (s.st_size,s.st_mtime_ns,s.st_ino)==(t.st_size,t.st_mtime_ns,t.st_ino)
 return dict(path=str(p),bytes=s.st_size,sha256=m.hexdigest())
'''


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def load(p):
    return json.loads(p.read_bytes())


def write(p,obj):
    with p.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2)
        f.write('\n')


def remote(code,python='/opt/conda/envs/e-pointr/bin/python3.10'):
    body=COMMON+code
    compile(body,'<read-only-remote>','exec')
    blob=base64.b64encode(zlib.compress(body.encode(),9)).decode()
    cmd=python+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+blob+'\')))"'
    if len(cmd.encode())>2048:
        raise ValueError('Bounded remote command exceeded 2048 bytes')
    p=subprocess.run(W+['exec','--timeout','55','--',cmd],capture_output=True,timeout=65)
    if p.returncode:
        raise RuntimeError(p.stderr.decode('utf-8','replace').strip())
    return json.loads(p.stdout)


def matches(path, record):
    return path.is_file() and not path.is_symlink() and path.stat().st_size==record['bytes'] and sha(path)==record['sha256']


def main():
    local=load(DEST/'local_code_results_archive_receipt_v1.json')
    assert matches(Path(local['archive']['path']),local['archive'])
    assert matches(Path(local['member_manifest']['path']),local['member_manifest'])
    assert matches(Path(local['native_mother_already_local']['path']),local['native_mother_already_local'])
    q=load(NATIVE/'pending_request_v1/NCP_NRSKT_C_native525_execution_request_v1.json')
    assert q['identity']['hostname']==HOST
    python=q['identity']['python_realpath']
    freeze=load(NATIVE/'NCP_C_four_arm_freeze_v1.json')
    pred=load(NATIVE/'post_prediction_freeze_audit_v1/formal_post_prediction_freeze_receipt_v1.json')
    pred_local=DEST.parent/'2026-12-01_foldC_native_development_eval'
    index=load(pred_local/'archive_members.json')
    cleanup=[]
    arm_files=[]
    for arm in 'RSKT':
        arm_binding=freeze['arms'][arm]
        audit_path=Path(arm_binding['audit']['path'])
        assert matches(audit_path,arm_binding['audit'])
        audit=load(audit_path)
        assert audit['request_sha256']==arm_binding['request_sha256']
        evidence=audit['results']['outputs']
        root=str(PurePosixPath(arm_binding['checkpoint']['path']).parent)
        expected=[dict(path=root+'/'+n,bytes=v['bytes'],sha256=v['sha256']) for n,v in evidence['files'].items()]
        assert len(expected)==4
        observed=remote(f'\nprint(json.dumps([rec(p) for p in {[r["path"] for r in expected]!r}]))\n',python)
        assert observed==expected,arm
        arm_files.extend((arm, r) for r in observed)
    files=pred['results']['archive']['download_files']
    for r in files:
        assert matches(pred_local/r['name'],r)
    assert len(index)==530 and len({r['name'] for r in index})==530
    assert all(PurePosixPath(r['name']).parts[0]=='predictions' for r in index if '/' in r['name'])
    export_root=pred['output']
    assert export_root.startswith('/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/NCP_NRSKT_C_native525_')
    code=f'''
p=Path({export_root!r});a=rec(p/'archive_members.json');assert a['sha256']=={files[2]['sha256']!r}
members=json.loads((p/'archive_members.json').read_bytes())
for v in members:
 n=Path(v['name']);assert not n.is_absolute() and '..' not in n.parts and len(n.parts)<=2
 actual=rec(p/n);assert (actual['bytes'],actual['sha256'])==(v['bytes'],v['sha256'])
c=rec(p/'completion.json');assert c['sha256']=={pred['results']['archive']['completion_sha256']!r}
print(json.dumps(dict(archive_files=[rec(p/n) for n in {[r['name'] for r in files]!r}],members=len(members),completion=c,free_bytes=os.statvfs(p).f_bavail*os.statvfs(p).f_frsize)))
'''
    pred_now=remote(code,python)
    assert pred_now['members']==530
    normalized=[dict(path=export_root+'/'+v['name'],bytes=v['bytes'],sha256=v['sha256']) for v in files]
    assert pred_now['archive_files']==normalized
    output=DEST/'verified_server_training_files'
    output.mkdir(exist_ok=True)
    for arm,r in arm_files+[(None,pred_now['completion'])]:
        name=PurePosixPath(r['path']).name
        target=output/(f'{arm}_C__{name}' if arm else 'Native525__completion.json')
        if not target.exists():
            pending=target.with_name(target.name+'.partial')
            if pending.exists():
                raise FileExistsError(f'Partial transfer requires review: {pending}')
            wslpath='/mnt/e/'+pending.relative_to('E:/').as_posix()
            get=subprocess.run(W+['get','--timeout','240',r['path'],wslpath],capture_output=True,timeout=250)
            if get.returncode:
                raise RuntimeError(get.stderr.decode('utf-8','replace').strip())
            assert matches(pending,r),target
            pending.rename(target)
        assert matches(target,r),target
        cleanup.append(dict(remote=r,local=str(target),backup_kind='whole_file'))
        print(f'Verified {target.name}',flush=True)
    for r in normalized:
        cleanup.append(dict(remote=r,local=str(pred_local/PurePosixPath(r['path']).name),backup_kind='whole_file'))
    container=next(r for r in normalized if r['path'].endswith('.tar.gz'))
    for r in index:
        cleanup.append(dict(remote=dict(path=export_root+'/'+r['name'],bytes=r['bytes'],sha256=r['sha256']),
                            local=str(pred_local/PurePosixPath(container['path']).name),
                            backup_kind='verified_tar_member',member=r['name'],archive_sha256=container['sha256']))
    assert len(cleanup)==len({r['remote']['path'] for r in cleanup})==551
    cleanup_path=DEST/'candidate_cleanup_scope_C_v1.json'
    write(cleanup_path,dict(status='EXACT_BACKED_UP_C_FOLD_CANDIDATES_AWAITING_SEPARATE_APPROVAL',
                            hostname=HOST,remote_writes=0,regular_files=len(cleanup),
                            bytes=sum(r['remote']['bytes'] for r in cleanup),free_bytes_observed=pred_now['free_bytes'],
                            retained=['C and D donor weights','two-fold reference and label assets',
                                      'cache and shared dependencies','request/control files',
                                      'R_C failed attempts','all unlisted directories and files'],files=cleanup))
    write(DEST/'server_training_backup_receipt_v1.json',
          dict(status='FOLD_C_REMOTE_TRAINING_EVIDENCE_BACKED_UP_AND_VERIFIED',
               final_checkpoints=[row for row in cleanup if row['remote']['path'].endswith('ckpt-last.pth')],
               training_files=16,native_completion_files=1,candidate_scope=str(cleanup_path),
               candidate_scope_sha256=sha(cleanup_path),remote_writes=0))
    print(f'{len(cleanup)} exact candidates frozen; no server deletion',flush=True)


if __name__=='__main__':
    main()

"""Bounded read-only uploaded archive verification; no extraction/import/install."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib
HERE=Path(__file__).resolve().parent
TRANSPORT=HERE/'transport_vtsubp_v1'
OUT=HERE/'upload_readonly_verification_v1'
def h(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(name,obj):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(obj,f,indent=2,ensure_ascii=False)
def main():
    index=load(TRANSPORT/'local_artifact_sha256_index_v1.json')
    for rec in index['files']:
        b=Path(rec['path']).read_bytes();assert len(b)==rec['bytes'] and h(b)==rec['sha256']
    mapping=load(TRANSPORT/'SBC_R_C_FC780_vtsubp_install_mapping_v1.json')
    assert h((TRANSPORT/'SBC_R_C_FC780_vtsubp_install_mapping_v1.json').read_bytes())=='75548f1754dc263af039a0f19cfd55aaab0691f015183886415fa16895c6f346'
    q=load(HERE/'SBC_R_C_FC780_execution_request_vtsubp_v1.json')
    assert h((HERE/'SBC_R_C_FC780_execution_request_vtsubp_v1.json').read_bytes())==mapping['request_sha256']=='81a33d64b94d9315adb3c15673e853d8a15b187a74d35a50778f17049c0a0369'
    assert mapping['identity']==q['identity'] and q['identity']['hostname']=='shu-common-25721452-notebook-vtsubp-0'
    assert len(mapping['files'])==11 and mapping['reused_asset_count']==1009
    OUT.mkdir(exist_ok=False)
    upload=mapping['upload'];cap=sum(r['bytes'] for r in mapping['files'])
    code='''import hashlib,json,os,socket,tarfile
from pathlib import Path,PurePosixPath
assert (socket.gethostname(),os.getuid())==IDENTITY
p=Path(UPLOAD)
assert p.resolve(strict=True)==p and p.is_file() and not p.is_symlink()
assert p.stat().st_size==SIZE
raw=p.read_bytes()
assert len(raw)==SIZE and hashlib.sha256(raw).hexdigest()==DIGEST
checks=[]
for suffix in ('.sha256','.size'):
 c=Path(str(p)+suffix);assert c.resolve(strict=True)==c and c.is_file() and not c.is_symlink() and c.stat().st_size<512
 b=c.read_bytes();checks.append(dict(suffix=suffix,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
members=[];total=0;seen=set()
with tarfile.open(p,'r:gz') as tar:
 for m in tar:
  n=PurePosixPath(m.name)
  assert m.isfile() and not m.issym() and not m.islnk() and not n.is_absolute() and '..' not in n.parts
  assert n.as_posix()==m.name and m.name not in seen and len(seen)<11 and 0<=m.size<=2097152
  seen.add(m.name);total+=m.size;assert total<=CAP
  f=tar.extractfile(m);b=f.read(m.size+1);assert len(b)==m.size
  members.append(dict(member=m.name,bytes=m.size,sha256=hashlib.sha256(b).hexdigest()))
assert len(members)==11 and total==CAP
print(json.dumps(dict(hostname=socket.gethostname(),uid=os.getuid(),upload_bytes=len(raw),upload_sha256=hashlib.sha256(raw).hexdigest(),checksums=checks,members=members,payload_bytes=total)))
'''
    substitutions={'IDENTITY':repr((mapping['identity']['hostname'],mapping['identity']['uid'])),
       'UPLOAD':repr(upload['path']),'SIZE':str(upload['bytes']),'DIGEST':repr(upload['sha256']),'CAP':str(cap)}
    for k,v in substitutions.items():code=code.replace(k,v)
    compile(code,'<upload-readonly>','exec')
    (OUT/'remote_readonly_probe_v1.py').open('x',encoding='utf-8').write(code)
    encoded=base64.b64encode(zlib.compress(code.encode(),9)).decode()
    cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+encoded+'\')))"'
    assert len(cmd.encode())<=2048
    p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','40','--',cmd],capture_output=True,timeout=50)
    if p.returncode:
        save('failure_receipt_v1.json',dict(status='UPLOAD_READONLY_FAILED_STOP',returncode=p.returncode,
            stdout=p.stdout.decode('utf-8','replace')[-3000:],stderr=p.stderr.decode('utf-8','replace')[-3000:],
            remote_writes=0,model_calls=0))
        raise RuntimeError('upload read-only probe failed; no retry')
    result=json.loads(p.stdout);save('observed_upload_members_v1.json',result)
    actual={r['member']:{k:r[k] for k in ('bytes','sha256')} for r in result['members']}
    expected={r['member']:{k:r[k] for k in ('bytes','sha256')} for r in mapping['files']}
    assert actual==expected and len(actual)==11
    for observed in result['checksums']:
        local=TRANSPORT/(Path(upload['path']).name+observed['suffix']);b=local.read_bytes()
        assert observed['bytes']==len(b) and observed['sha256']==h(b)
    assert actual['SBC_R_C_FC780_execution_request_vtsubp_v1.json']['sha256']==mapping['request_sha256']
    receipt=dict(status='R_C_FC780_UPLOADED_ALL11_MEMBERS_READONLY_PASS',
        hostname=result['hostname'],uid=result['uid'],upload=upload,checksum_files_byte_match=2,
        members_verified=11,request_sha256=mapping['request_sha256'],
        install_mapping_sha256=h((TRANSPORT/'SBC_R_C_FC780_vtsubp_install_mapping_v1.json').read_bytes()),
        remote_command_bytes=len(cmd.encode()),remote_writes=0,archive_extracted=False,
        installation_performed=False,model_calls=0,execution_authorized=False,accepted_cross_device_protocol=True,original_training_to_inference_same_GPU_criterion_met=False,
        boundary='Upload verification only; all targets, parents, resources and1009 reused assets must be revalidated before separately authorized installation.')
    save('upload_readonly_receipt_v1.json',receipt)
    save('evidence_hash_index_v1.json',dict(files=[dict(path=str(f.resolve()),bytes=f.stat().st_size,sha256=h(f.read_bytes())) for f in sorted(OUT.iterdir()) if f.is_file()],self_included=False))
    print(json.dumps(dict(status=receipt['status'],members=11,checksum_files=2,remote_writes=0)))
if __name__=='__main__':main()


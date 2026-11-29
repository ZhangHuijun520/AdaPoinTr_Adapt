"""Independent read-only P1 installed inventory and fresh file hashing."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib
HERE=Path(__file__).resolve().parent;OUT=HERE/'post_installation_freeze_audit_v1'
MAP_SHA='3e818819ade9621d9ec121d48f40c102a8d3a1d9ee2cfdd1fbe7060a9722d005'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def save(n,v):
    with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False)
def probe(code,name):
    code="import os,socket\nassert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)\n"+code
    compile(code,'<P1-formal-readonly-install-audit>','exec');e=base64.b64encode(zlib.compress(code.encode(),9)).decode()
    cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"'
    assert len(cmd.encode())<=2048
    (OUT/(name+'_probe.py')).write_text(code,encoding='utf-8')
    p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
    if p.returncode:
        save(name+'_failure.json',dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace')[-2500:],stderr=p.stderr.decode('utf-8','replace')[-2500:]));raise RuntimeError('read-only audit failed; no retry')
    v=json.loads(p.stdout);save(name+'.json',v);return v
def main():
    t=HERE/'transport_mt93wz_v1'
    for r in load(t/'local_artifact_sha256_index_v1.json')['files']:
        b=Path(r['path']).read_bytes();assert len(b)==r['bytes'] and sha(b)==r['sha256']
    mp=t/'SBC_R_D_FC780_mt93wz_install_mapping_v1.json';assert sha(mp.read_bytes())==MAP_SHA;m=load(mp)
    qp=HERE/'SBC_R_D_FC780_execution_request_mt93wz_v1.json';assert sha(qp.read_bytes())==m['request_sha256'];q=load(qp)
    prior=load(HERE/'installation_attempt_v1/installation_receipt_v1.json');assert prior['status']=='R_D_FC780_NO_OVERWRITE_INSTALLATION_COMPLETE' and prior['request_sha256']==m['request_sha256']
    OUT.mkdir()
    def inventory(name):
        code='''import json,hashlib,stat
from pathlib import Path
root=Path(ROOT)
def clean(p):
 assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 return p
clean(root);st=root.lstat();assert stat.S_ISDIR(st.st_mode) and st.st_uid==1000
qp=clean(root/'SBC_R_D_FC780_execution_request_mt93wz_v1.json')
assert qp.stat().st_size<=2097152
b=qp.read_bytes();assert hashlib.sha256(b).hexdigest()==REQUEST_SHA
q=json.loads(b)
expected=[q['bindings'][k]['path'] for k in ('worker','core','adapter','contract','order','initial','assets','lambdas','group_budget')]+[q['control_paths'][0]]
assert len(expected)==len(set(expected))==10
entries=list(root.iterdir());assert len(entries)==10
files=[]
for p in entries:
 s=clean(p).lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==1000 and s.st_nlink==1
 files.append(str(p))
assert sorted(files)==sorted(expected)
absent=ABSENT
for s in absent:assert not os.path.lexists(clean(Path(s)))
print(json.dumps(dict(hostname=socket.gethostname(),uid=os.getuid(),root=str(root),root_uid=st.st_uid,root_mode=stat.S_IMODE(st.st_mode),root_mtime_ns=st.st_mtime_ns,files=sorted(files),subdirectories=[],absent=absent)))
'''
        for k,v in dict(ROOT=repr(m['new_install_root']),REQUEST_SHA=repr(m['request_sha256']),ABSENT=repr([m['output_must_be_absent']]+m['runtime_controls_must_be_absent'])).items():code=code.replace(k,v)
        return probe(code,name)
    before=inventory('inventory_before');assert before['files']==sorted(r['target'] for r in m['files'])
    rows=[dict(path=r['target'],bytes=r['bytes'],sha256=r['sha256'],kind='installed') for r in m['files']]
    rows += [dict(path=p,**r,kind='reused') for p,r in m['reused_assets'].items()]
    rows += [dict(m['upload'],kind='upload')]
    for suffix in ('.sha256','.size'):
        p=t/(Path(m['upload']['path']).name+suffix);b=p.read_bytes();rows.append(dict(path='/home/jovyan/'+p.name,bytes=len(b),sha256=sha(b),kind='checksum'))
    results=[]
    for i in range(0,len(rows),8):
        code='''import json,hashlib,stat
from pathlib import Path
out=[]
for r in ROWS:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
'''.replace('ROWS',repr(rows[i:i+8]))
        results.extend(probe(code,'hash_batch_%02d'%(i//8)));print('AUDITED_HASHES',len(results),'/',len(rows),flush=True)
    after=inventory('inventory_after');assert before==after
    assert len([r for r in results if r['kind']=='installed'])==10 and len([r for r in results if r['kind']=='reused'])==1025
    assert q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized'] and not q.get('training_authorized',False)
    assert q['counts']==dict(full_forward=0,FC_forward=780,loss=780,backward=780,optimizer_step=780,autograd_grad=0,exposures=6240,dropped_positions=60)
    receipt=dict(status='FORMAL_READONLY_POST_INSTALLATION_FREEZE_AUDIT_PASS',identity=dict(hostname=before['hostname'],uid=before['uid']),
        installed_files_hash_verified=10,directories_verified=1,exact_file_directory_inventory=True,installed_files_single_link_owner_verified=True,
        reused_assets_fresh_hash_verified=1025,upload_archive_fresh_hash_verified=True,checksum_files_byte_verified=2,before_after_inventory_identical=True,
        output_authorization_runtime_absent=True,request_sha256=m['request_sha256'],mapping_sha256=MAP_SHA,request_status=q['status'],
        future_execution_counts=q['counts'],execution_authorized=False,training_authorized=False,remote_writes=0,model_imports=0,CUDA_calls=0,
        scope_note='Independent fresh reads; installation instant-read hashes are not substituted for this audit.',
        limitation='Snapshot only; resources, identity and assets must be revalidated before separately authorized R_D training.')
    save('post_installation_freeze_receipt_v1.json',receipt)
    save('evidence_sha256_index_v1.json',dict(files=[dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in sorted(OUT.iterdir()) if p.is_file()],self_included=False))
    print(json.dumps(dict(status=receipt['status'],installed=10,directories=1,reused=1025,total_hashes=len(results),CUDA_calls=0)))
if __name__=='__main__':main()

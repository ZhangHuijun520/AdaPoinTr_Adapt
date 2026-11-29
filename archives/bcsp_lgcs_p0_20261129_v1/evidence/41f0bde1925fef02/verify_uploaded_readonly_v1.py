"""Read uploaded archive in memory, never extract or mutate remote files."""
from pathlib import Path
import importlib.util
import json
import hashlib
D=Path(__file__).resolve().parent
T=D/'transport_iu955s_v1'
E=D/'uploaded_readonly_v3'
load=lambda p:json.loads(p.read_bytes())
def main():
    E.mkdir(exist_ok=False)
    mapping_path=T/'LGCS_P0_first2_native6_iu955s_install_mapping_v1.json'
    assert hashlib.sha256(mapping_path.read_bytes()).hexdigest()=='48a24ffb077cec0001ad13d6f931db0eab4ea800bf43faa2be98bb7f9bae84ed'
    m=load(mapping_path)
    spec=importlib.util.spec_from_file_location('lgcs_readonly',D/'read_server_v1.py')
    probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe);probe.D=E
    def run(name,code):return probe.probe(name,code)
    identity=run('identity_resources',"""import subprocess,time
i=IDENTITY
assert os.getuid()==i['uid'] and str(Path(sys.executable).resolve())==i['python_realpath'] and sys.version.split()[0]==i['python_version']
base=['/usr/bin/nvidia-smi','--id='+i['gpu_uuid'],'--format=csv,noheader,nounits']
gpu=subprocess.check_output(base+['--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free'],text=True,timeout=8).strip()
fields=[x.strip() for x in gpu.split(',')]
assert fields[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')]
apps=subprocess.check_output(base+['--query-compute-apps=pid'],text=True,timeout=8).strip()
v=os.statvfs('/home/jovyan')
print(json.dumps(dict(hostname=socket.gethostname(),GPU=gpu,compute_pids=apps,disk_free_bytes=v.f_bavail*v.f_frsize,server_unix_time=time.time())))
""".replace('IDENTITY',repr(m['identity'])))
    upload=run('uploaded_archive',"""import hashlib,tarfile
p=Path(UPLOAD);a=p.stat();assert p.resolve()==p and not any(x.is_symlink() for x in (p,*p.parents))
h=hashlib.sha256(p.read_bytes()).hexdigest()
checksum=Path(str(p)+'.sha256').read_text(encoding='ascii');sp=Path(str(p)+'.size');size=sp.read_text(encoding='ascii') if sp.is_file() else None
files=[]
with tarfile.open(p,'r:gz') as t:
 members=t.getmembers();assert len(members)==11 and len({x.name for x in members})==11
 for x in members:
  assert x.isfile() and not x.issym() and not x.islnk() and not x.name.startswith('/') and '..' not in Path(x.name).parts
  assert x.size<=2000000
  b=t.extractfile(x).read();files.append(dict(member=x.name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
b=p.stat();assert (a.st_ino,a.st_size,a.st_mtime_ns)==(b.st_ino,b.st_size,b.st_mtime_ns)
print(json.dumps(dict(path=str(p),bytes=b.st_size,sha256=h,checksum_text=checksum,size_text=size,files=files,extracted=False)))
""".replace('UPLOAD',repr(m['upload']['path'])))
    assert [upload[k] for k in ('path','bytes','sha256')]==[m['upload'][k] for k in ('path','bytes','sha256')]
    assert upload['checksum_text'].strip()==m['upload']['sha256']+'  '+Path(m['upload']['path']).name
    if upload['size_text'] is not None: assert upload['size_text'].strip()==str(m['upload']['bytes'])
    assert sorted(upload['files'],key=lambda x:x['member'])==sorted([{k:r[k] for k in ('member','bytes','sha256')} for r in m['files']],key=lambda x:x['member'])
    refs=m['reused_assets']; verified=[]
    for start in range(0,len(refs),4):
        result=run('assets_'+str(start//4+1).zfill(2),"""import hashlib
rows=ROWS
for r in rows:
 p=Path(r['path']);assert p.resolve()==p and not any(x.is_symlink() for x in (p,*p.parents)) and p.is_file()
 a=p.stat();h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 b=p.stat();assert (a.st_ino,a.st_size,a.st_mtime_ns)==(b.st_ino,b.st_size,b.st_mtime_ns)
 assert b.st_size==r['bytes'] and h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=rows)))
""".replace('ROWS',repr(refs[start:start+4])))
        verified+=result['verified']
    targets=m['directories_to_create']+[r['target'] for r in m['files']]+[m['output'],m['launcher_evidence_root']]+[m['controls'][k] for k in ('authorization','runtime')]
    # Shared prefix compression keeps rendered command below the fixed2048-byte cap.
    root=m['new_install_root']
    compact=[x.replace(root,'<ROOT>') for x in targets]
    result=run('target_absence',"""root=ROOT_VALUE
targets=[x.replace('<ROOT>',root) for x in TARGETS]
for s in targets:
 p=Path(s);assert not os.path.lexists(p) and not any(x.is_symlink() for x in p.parents),s
parents=[str(Path(root).parent),str(Path(OUTPUT).parent)]
for s in parents:
 p=Path(s);assert p.is_dir() and p.resolve()==p and os.access(p,os.W_OK|os.X_OK)
print(json.dumps(dict(absent_targets=targets,canonical_writable_parents=parents)))
""".replace('ROOT_VALUE',repr(root)).replace('TARGETS',repr(compact)).replace('OUTPUT',repr(m['output'])))
    fields=[x.strip() for x in identity['GPU'].split(',')]
    assert int(fields[4])<=m['resources']['idle_used_MiB'] and int(fields[5])>=m['resources']['minimum_start_free_MiB'] and not identity['compute_pids']
    assert identity['disk_free_bytes']>=m['resources']['minimum_disk_bytes']+m['upload']['bytes']
    status='UPLOADED_ARCHIVE_11_MEMBERS_57_ASSETS_TARGETS_READONLY_PASS' if upload['size_text'] is not None else 'UPLOAD_HOLD_MISSING_SIZE_SIDECAR_ALL_OTHER_CHECKS_PASS'
    receipt=dict(status=status,missing_uploads=[m['upload_size_path']] if upload['size_text'] is None else [],request_sha256=m['request_sha256'],mapping_sha256=hashlib.sha256(mapping_path.read_bytes()).hexdigest(),upload=m['upload'],archive_members=11,reused_assets_rehashed=len(verified),identity_resources=identity,targets=result,server_writes=0,archive_extracted=False,installation_authorized=False,execution_authorized=False,model_calls=0)
    probe.put(E/'readonly_upload_verification_receipt_v1.json',receipt)
    probe.put(E/'evidence_hash_index_v1.json',dict(files=[dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(E.iterdir()) if p.is_file()]))
    print(json.dumps(dict(status=receipt['status'],archive_members=11,reused_assets=len(verified),server_writes=0)))

if __name__=='__main__':main()

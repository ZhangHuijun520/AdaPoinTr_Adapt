"""Independent stdlib-only post-prediction audit; remote reads only, no model calls."""
from pathlib import Path
import base64, datetime, hashlib, json, subprocess, zlib, traceback

HERE=Path(__file__).resolve().parent
E=HERE/'post_prediction_freeze_audit_v1'
H='a5ab68cf24717d981ccd411273f31ee47ada448632cbf4c9774398088d8a67c4'
sha=lambda b:hashlib.sha256(b).hexdigest()
qpath=HERE/'SBC_NRHBS_C_native525_execution_request_vtsubp_v1.json'
assert sha(qpath.read_bytes())==H
q=json.loads(qpath.read_bytes());i=q['identity'];root=q['output']
s=json.loads((HERE/'SBC_NRHBS_C_native525_scope_v2.json').read_bytes())
mp=HERE/'transport_vtsubp_v1/SBC_NRHBS_C_native525_vtsubp_install_mapping_v1.json'
assert sha(mp.read_bytes())=='3c4912af3f9b30d0e81a4ae1e31e8a029fb01aff5eba6425977f16276ee74a96'
m=json.loads(mp.read_bytes());arms=['N','R','H','B','S']
COMMON=f'''import os,socket,stat,json,hashlib,sys
from pathlib import Path
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])=={(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])!r}
def read(name):
 p=Path(name);a=p.lstat();assert p.resolve(strict=True)==p and stat.S_ISREG(a.st_mode) and a.st_size<=536870912 and a.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 z=p.lstat();assert (a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns)
 return [a.st_size,h.hexdigest()]
'''

def run(code,name):
    source=COMMON+code;compile(source,'<Native525-readonly-audit>','exec')
    blob=base64.b64encode(zlib.compress(source.encode(),9)).decode()
    cmd=i['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+blob+'\')))"'
    assert len(cmd.encode())<=2048,(name,len(cmd.encode()))
    p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','50','--',cmd],capture_output=True,timeout=60)
    v=dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace'),stderr=p.stderr.decode('utf-8','replace'),command_bytes=len(cmd.encode()),source_sha256=sha(source.encode()))
    with (E/(name+'.json')).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
    assert p.returncode==0,(name,p.returncode,v['stdout'][:1500])
    return json.loads(v['stdout'])

def fetch(name,path):
    r=run(f"p=Path({path!r});assert p.stat().st_size<=2097152\nprint(json.dumps(dict(raw=p.read_text(),fingerprint=read(str(p)))))",name)
    b=r['raw'].encode();assert [len(b),sha(b)]==r['fingerprint']
    with (E/(name+'_bytes.txt')).open('xb') as f:f.write(b)
    return r['raw']

INVENTORY=f'''out=Path({root!r});installed=Path({q['install_root']!r})
live=[]
for x in Path('/proc').iterdir():
 if x.name.isdecimal() and int(x.name)!=os.getpid():
  try:c=(x/'cmdline').read_bytes().split(b'\\0')
  except (FileNotFoundError,PermissionError,ProcessLookupError):continue
  if any(v in c for v in {[q['bindings']['worker']['path'].encode(),q['bindings']['launcher']['path'].encode()]!r}):live.append(x.name)
assert not live
files={{}};dirs=[]
for p in sorted(out.rglob('*')):
 assert not p.is_symlink() and p.resolve()==p
 if p.is_dir():dirs.append(p.relative_to(out).as_posix())
 else:files[p.relative_to(out).as_posix()]=read(str(p))
assert len(files)<=540
print(json.dumps(dict(files=files,dirs=dirs,installed={{p.name:read(str(p)) for p in sorted(installed.iterdir())}},worker_launcher_absent=True)))
'''

PAYLOAD='''import array,ast,io,math,struct,zipfile
assert sys.byteorder=='little'
def validate(name):
 with zipfile.ZipFile(name) as z:
  keys=('coarse','prediction','S','delta','parent_index','token_index')
  assert len(z.namelist())==6 and set(z.namelist())=={k+'.npy' for k in keys}
  values={};hashes={}
  for k,shape,typ in [('coarse',(256,3),'<f4'),('prediction',(8192,3),'<f4'),('S',(256,3),'<f4'),('delta',(256,3),'<f4'),('parent_index',(8192,),'<i8'),('token_index',(256,),'<i8')]:
   info=z.getinfo(k+'.npy');assert info.file_size<=262144
   f=io.BytesIO(z.read(k+'.npy'));assert f.read(6)==b'\\x93NUMPY';v=f.read(2);assert v in (b'\\x01\\x00',b'\\x02\\x00')
   n=struct.unpack('<H' if v[0]==1 else '<I',f.read(2 if v[0]==1 else 4))[0];header=ast.literal_eval(f.read(n).decode('latin1'))
   assert header==dict(descr=typ,fortran_order=False,shape=shape)
   raw=f.read();a=array.array('f' if typ=='<f4' else 'q');a.frombytes(raw);assert len(a)==math.prod(shape)
   assert all(math.isfinite(x) for x in a);values[k]=a;hashes[k]=hashlib.sha256(raw).hexdigest()
  assert list(values['token_index'])==list(range(256)) and list(values['parent_index'])==[j//32 for j in range(8192)]
  assert values['coarse'].tobytes()==b''.join(struct.pack('<f',a+b) for a,b in zip(values['S'],values['delta']))
 return hashes
'''

def main():
    E.mkdir(exist_ok=False)
    receipt_path=HERE/'prediction_execution_attempt_v1/execution_call_receipt_v1.json'
    execution=json.loads(receipt_path.read_bytes())
    assert execution['status']=='UNIQUE_NATIVE525_CALL_EXIT_ZERO_AWAITING_FORMAL_PREDICTION_FREEZE_AUDIT' and execution['request_sha256']==H
    assert not (HERE/'prediction_execution_attempt_v1/failure_receipt_v1.json').exists()
    first=run(INVENTORY,'inventory_before');files=first['files']
    prednames=[f'predictions/{a}_C__{c}.npz' for a in arms for c in s['case_ids']]
    meta=['started.json','events.jsonl','manifest.jsonl','inference_complete.json','resources.jsonl','completion.json','SBC_NRHBS_C_native525.tar.gz','SBC_NRHBS_C_native525.tar.gz.sha256','archive_members.json','archive_members.json.sha256']
    assert len(prednames)==len(set(prednames))==525 and set(files)==set(prednames+meta) and len(files)==535
    assert set(first['dirs'])=={'predictions','TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'}
    installed={r['member']:[r['bytes'],r['sha256']] for r in m['files']}
    assert set(first['installed'])==set(installed)|{Path(p).name for p in q['control_paths'][1:]}
    assert all(first['installed'][k]==v for k,v in installed.items())
    print('Exact output inventory and installed payload PASS',flush=True)
    d={n:fetch(n.replace('.','_'),root+'/'+n) for n in meta[:6]}
    done=json.loads(d['inference_complete.json']);completion=json.loads(d['completion.json'])
    for r in (done,completion,json.loads(d['started.json'])):assert r['request_sha256']==H and r['counts']==q['counts']
    assert done['status']=='SBC_NATIVE525_COMPLETE' and completion['status']=='PREDICTIONS_ARCHIVED_AWAITING_FREEZE_AUDIT'
    assert done['paired_cases']==105 and [r['arm'] for r in done['states']]==arms
    for r in done['states']:
        assert r['forwards']==105 and r['before']==r['after']
        fp=r['before'];assert set(fp)=={'state','buffers','modes','requires_grad','rng'}
        assert fp['state'] and not any(fp['modes'].values()) and not any(fp['requires_grad'].values())
        assert sha(json.dumps(fp['state'],sort_keys=True,separators=(',',':')).encode())==s['full_state_map_sha256'][r['arm']]
        assert len(fp['rng'])==64 and all(len(h)==64 for h in list(fp['state'].values())+list(fp['buffers'].values()))
    # Four FC tensors may differ; all non-FC state and all buffers remain identical.
    states=[r['before'] for r in done['states']];base=states[0]
    for fp in states[1:]:
        assert fp['buffers']==base['buffers']
        assert {k:v for k,v in fp['state'].items() if not k.startswith('decode_head.')}=={k:v for k,v in base['state'].items() if not k.startswith('decode_head.')}
    ev=[json.loads(l) for l in d['events.jsonl'].splitlines()];manifest=[json.loads(l) for l in d['manifest.jsonl'].splitlines()]
    assert len(ev)==len(manifest)==len(s['schedule'])==525
    assert len(s['case_ids'])==len(set(s['case_ids']))==105 and len({r['source_id'] for r in s['inputs']})==21
    for j,(a,r,sched) in enumerate(zip(ev,manifest,s['schedule']),1):
        arm=sched['arm'];cid=sched['case_id'];inp=s['inputs'][(j-1)%105]
        assert a==dict(event='forward_claim',index=j,arm=arm,case_id=cid,counts=dict(forward=j))
        assert (r['index'],r['arm'],r['fold'],r['case_id'],r['source_id'])==(j,arm,'C',cid,inp['source_id'])
        assert r['donor_seed']==s['donor_seed'] and r['refinement_seed']==(None if arm=='N' else s['refinement_seed'])
        assert r['normalization']==inp['normalization'] and r['input_sha256']==inp['input']['sha256'] and r['partial_array_sha256']==inp['partial_array_sha256']
        assert r['checkpoint_sha256']==s['checkpoints'][arm]['sha256']
        assert (r['FC_calls'],r['SSM_calls'],r['MultiheadAttention_calls'],r['FC_input_shape'])==(1,36,0,[1,256,384])
        assert len(r['FC_input_sha256'])==64 and r['member']==prednames[j-1] and [r['bytes'],r['sha256']]==files[r['member']]
    common_H=all(manifest[k*105+j]['FC_input_sha256']==manifest[j]['FC_input_sha256'] for k in range(1,5) for j in range(105))
    resource=[json.loads(l) for l in d['resources.jsonl'].splitlines()];limits=q['resources']
    assert len(resource)>=525
    for r in resource:
        assert 0<=r['seconds']<=limits['wall_seconds'] and r['used_MiB']<=limits['device_used_MiB'] and r['rss_bytes']<=limits['rss_bytes']
        assert r['disk_free_bytes']>=limits['minimum_disk_bytes'] and r['output_bytes']<=limits['output_bytes']
        if r['torch_peak_allocated_bytes'] is not None:assert r['torch_peak_allocated_bytes']<=limits['torch_peak_bytes']
    assert sum(r['torch_peak_allocated_bytes'] is not None for r in resource)==525
    assert 0<completion['seconds']<=limits['wall_seconds']
    authraw=fetch('authorization',q['control_paths'][1]);rt=json.loads(fetch('runtime',q['control_paths'][2]));auth=json.loads(authraw)
    assert auth['request_sha256']==H and auth['explicit_user_authorization'] is True and H in auth['user_authorization_text']
    assert rt==dict(schema='bcsp-development-runtime-v1',request_sha256=H,authorization_sha256=sha(authraw.encode()))
    print('525 calls, pairing, frozen states/RNG and resources PASS',flush=True)
    archivecode=f'''import tarfile
out=Path({root!r});rows=[];seen=set()
with tarfile.open(out/'SBC_NRHBS_C_native525.tar.gz','r:gz') as t:
 for a in t:
  assert a.isfile() and a.name not in seen and len(rows)<530 and a.size<=2097152
  p=out/a.name;assert out in p.resolve(strict=True).parents
  seen.add(a.name);b=t.extractfile(a).read();fp=[len(b),hashlib.sha256(b).hexdigest()]
  assert fp==read(str(p));rows.append(dict(name=a.name,bytes=fp[0],sha256=fp[1]))
assert len(rows)==530 and rows==json.loads((out/'archive_members.json').read_bytes())
for n in ('SBC_NRHBS_C_native525.tar.gz','archive_members.json'):
 assert (out/(n+'.sha256')).read_text().split()==[read(str(out/n))[1],n]
print(json.dumps(dict(rows=rows,archive=read(str(out/'SBC_NRHBS_C_native525.tar.gz')),listing=read(str(out/'archive_members.json')))))
'''
    packed=run(archivecode,'archive_independent_rehash')
    assert [r['name'] for r in packed['rows']]==prednames+meta[:5]
    assert packed['archive']==[completion['archive']['bytes'],completion['archive']['sha256']] and completion['archive']['members']==530
    assert packed['listing'][1]==completion['archive']['member_listing_sha256']
    hashes=[]
    for j in range(0,525,35):
        names=[root+'/'+n for n in prednames[j:j+35]]
        hashes.extend(run(PAYLOAD+'print(json.dumps([validate(n) for n in '+repr(names)+']))','payload_'+str(j//35+1).zfill(2)))
        print('Independent payload validation '+str(min(j+35,525))+'/525',flush=True)
    common_Q=all(all(hashes[k*105+j][v]==hashes[j][v] for v in ('coarse','S','delta','parent_index','token_index')) for k in range(1,5) for j in range(105))
    # Record common-prefix identity rather than silently relaxing a mismatch.
    assert common_H and common_Q,'five-arm frozen prefix/FC input identity mismatch'
    reused=run(f"q=json.loads(Path({q['control_paths'][0]!r}).read_bytes());assert read(q['control_paths'][0])[1]=={H!r}\nr=q['reused_assets'];assert len(r)==168\nprint(json.dumps([dict(path=a['path'],fingerprint=read(a['path'])) for a in r]))",'all168_reused_assets_rehash')
    assert reused==[dict(path=r['path'],fingerprint=[r['bytes'],r['sha256']]) for r in q['reused_assets']]
    gpu=run("import subprocess\nr=subprocess.run(['nvidia-smi','--query-gpu=uuid,name,driver_version,memory.total','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=8);assert r.returncode==0\nprint(json.dumps(r.stdout.strip().splitlines()))",'current_gpu_identity')
    assert [v.strip() for line in gpu for v in line.split(',')]==[i['gpu_uuid'],i['gpu_name'],i['driver_version'],str(i['total_MiB'])]
    last=run(INVENTORY,'inventory_after');assert first==last
    out=dict(status='FORMAL_READONLY_SBC_NATIVE525_POST_PREDICTION_FREEZE_AUDIT_PASS',timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),request_sha256=H,identity=i,counts=q['counts'],predictions=525,paired_cases=105,sources=21,arms=arms,output_files=535,archive_members=530,archive=dict(path=root+'/SBC_NRHBS_C_native525.tar.gz',bytes=packed['archive'][0],sha256=packed['archive'][1]),listing_sha256=packed['listing'][1],all_member_hashes_independently_recomputed=True,all_prediction_payloads_validated=True,all_case_pairing_verified=True,all_state_buffers_modes_requires_grad_and_combined_RNG_unchanged=True,all_full_state_maps_match_training_evidence=True,common_five_arm_coarse_and_FC_input_byte_identity=True,reused_file_hashes_verified=168,resource_records=len(resource),all_recorded_resources_pass=True,execution_exit_code=0,worker_launcher_absent=True,stable_inventory_before_after=True,historical_mother_device_difference_disclosed=True,current_four_FC_arms_same_device_evidence_bound=True,original_training_to_inference_same_GPU_criterion_met=False,new_device_CUDA_preflight_claimed=False,historical_N_prediction_numerical_comparability='NOT_ASSESSED_IN_THIS_FREEZE_AUDIT; fixed-tolerance comparison remains for subsequent local verification/scoring preparation',remote_mutations=False,model_imports=0,new_forward_calls=0,scoring_started=False,download_of_prediction_archive=False)
    with (E/'formal_post_prediction_freeze_receipt_v1.json').open('x',encoding='utf-8') as f:json.dump(out,f,ensure_ascii=False,indent=2)
    index={p.name:dict(bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in sorted(E.iterdir()) if p.is_file()}
    index['../'+Path(__file__).name]=dict(bytes=Path(__file__).stat().st_size,sha256=sha(Path(__file__).read_bytes()))
    with (E/'evidence_sha256_index_v1.json').open('x',encoding='utf-8') as f:json.dump(index,f,indent=2)
    print(json.dumps(out,ensure_ascii=True))

if __name__=='__main__':
    try:main()
    except BaseException:
        if E.is_dir():
            p=E/'audit_failure_v1.json'
            if not p.exists():
                with p.open('x',encoding='utf-8') as f:json.dump(dict(status='READONLY_AUDIT_FAILED_STOP',traceback=traceback.format_exc(),remote_mutations=False,new_forward_calls=0),f,indent=2)
        raise

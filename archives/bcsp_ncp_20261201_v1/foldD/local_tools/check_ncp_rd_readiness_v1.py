import base64,hashlib,json,shlex,subprocess,zlib,sys
from pathlib import Path
b=Path('outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_d_preparation_v1')
old=Path('local_tools/execute_ncp_rc_checkpoint_once_v6.py').read_text(encoding='utf-8-sig')
prefix=old.split("common='''",1)[1].split("'''",1)[0]
body=old.split("assets=common+'''",1)[1].split("'''",1)[0]
body=body.replace('t=time.monotonic();total=0',"""d='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/OASG_A_D_seed2026112102_a7jkrj_v1/ckpt-last.pth'
if not any(r['path']==d for r in rr):rr.append(dict(path=d,bytes=478859115,sha256='90de5ef5b9a20bd141b098ce95f6aafc88f9ab62e4285cef21682c60141c4048'))
t=time.monotonic();total=0""")
body=body[:body.index('old=[r')] + """print(json.dumps(dict(status='PASS_C_WORKER_REUSE_AND_D_MOTHER',source_request_sha256=qh,verified_files=len(rr),verified_paths_digest=hashlib.sha256(json.dumps(sorted((x['path'],x['bytes'],x['sha256']) for x in rr),separators=(',',':')).encode()).hexdigest(),D_mother=d,hashed_bytes=total,seconds=time.monotonic()-t)))"""
resource=prefix+"""
i=q['identity'];x='/home/jovyan/adapointr_work/PoinTr';p=Path(x)
g=[z.strip() for z in subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free','--format=csv,noheader,nounits'],timeout=8).decode().strip().split(',')]
assert g[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')] and int(g[4])<=256 and int(g[5])>=20480,g
assert not subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-compute-apps=pid','--format=csv,noheader,nounits'],timeout=8).decode().strip()
free=shutil.disk_usage(p).free;now=time.time();assert free>=20132659200 and now+72000<1796227140
mem=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024;assert mem>=8589934592
assert subprocess.check_output([i['python_realpath'],'--version'],timeout=5).decode().strip()=='Python '+i['python_version']
targets=[p/'third_party/bcsp_ncp_R_D_FC780_o1g2ql_20261201_v1',p/'logs/cranial_bcsp_fullmamba/NCP_R_D_FC780_o1g2ql_20261201_v1']
assert all(not os.path.lexists(clean(str(t))) and t.parent.is_dir() and os.access(t.parent,os.W_OK) for t in targets)
assert not os.environ.get('LD_PRELOAD') and shutil.which('tmux') and subprocess.run(['tmux','has-session','-t','=ncp_R_D_FC780_o1g2ql_v1'],capture_output=True).returncode!=0
print(json.dumps(dict(status='PASS_D_TARGETS_SAME_GPU_RESOURCES',gpu=g,free_bytes=free,sys_mem_available_bytes=mem,epoch=now,deadline_epoch=1796227140,missing_targets=list(map(str,targets)),remote_writes=0)))
"""
mode=sys.argv[1]
code={'reuse':prefix+body,'resource':resource}[mode]
compile(code,'<readonly>','exec')
(b/(mode+'_readonly_source_v1.py')).write_text(code,encoding='utf-8')
pack=base64.b85encode(zlib.compress(code.encode(),9)).decode()
cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c',f'import base64,zlib;exec(zlib.decompress(base64.b85decode({pack!r})))'])
assert len(cmd.encode())<=2048,len(cmd.encode())
p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','55','--',cmd],capture_output=True,timeout=65)
(b/(mode+'_readonly_stdout.bin')).write_bytes(p.stdout);(b/(mode+'_readonly_stderr.bin')).write_bytes(p.stderr)
if p.returncode:raise RuntimeError(p.stdout.decode(errors='replace')+p.stderr.decode(errors='replace'))
v=json.loads(p.stdout)
with (b/(mode+'_readonly_receipt_v1.json')).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
print(v)

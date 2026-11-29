"""Local SBC full archive and text-only publication payload; no experiment execution."""
from pathlib import Path
import hashlib,json,os,re,tarfile
R=Path(__file__).resolve().parents[1];B=R/'outputs/bcsp_sbc_20261128_v2';D=Path('E:/ResearchBackups/AdaPoinTr/BCSP_SBC/2026-11-29_code_results_archive_v2');PUB=R/'outputs/p1pub/archives/bcsp_sbc_20261129_v2'
def sha(b):return hashlib.sha256(b).hexdigest()
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def put(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
def write(p,v):put(p,(json.dumps(v,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode())
def main():
 D.mkdir(exist_ok=True);PUB.mkdir(exist_ok=True);assert not any(D.iterdir()) and not any(PUB.iterdir());selected={p.relative_to(R).as_posix():p for p in B.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
 for pat in ['*SBC*报告*.md','BCSP-SBC*正式实验计划*.md']:
  for p in (R/'outputs').glob(pat):selected[p.relative_to(R).as_posix()]=p
 for p in [Path(__file__).resolve(),R/'local_tools/backup_SBC_key_checkpoints_20261129_v1.py']:selected[p.relative_to(R).as_posix()]=p
 # Find exact reused sources/configs by remote record hashes, not approximate names.
 wanted={}
 for folder in ['c1_native_nrhbs525_preparation_v1','native_nrhbs525_preparation_v1/identity_rebinding_vtsubp_v1']:
  for p in (B/folder).glob('*execution_request*.json'):
   q=json.loads(p.read_bytes())
   for r in q['reused_assets']:
    if Path(r['path']).suffix in ('.py','.json','.yaml','.yml') and '/site-packages/' not in r['path']:wanted[r['path']]=r
 sizes={r['bytes'] for r in wanted.values()};candidates={}
 for base,dirs,names in os.walk(R):
  dirs[:]=[d for d in dirs if d not in ('.git','p1pub','__pycache__','.agents','.codex','deliverables')]
  for n in names:
   p=Path(base)/n
   if p.suffix not in ('.py','.json','.yaml','.yml'):continue
   try:z=p.stat().st_size
   except OSError:continue
   if z in sizes:candidates.setdefault(z,[]).append(p)
 resolved=[];missing=[]
 for remote,r in wanted.items():
  matches=[p for p in candidates.get(r['bytes'],[]) if sha(p.read_bytes())==r['sha256']]
  if not matches:missing.append(r);continue
  p=min(matches,key=lambda p:(len(str(p)),str(p)));name=p.relative_to(R).as_posix();selected[name]=p;resolved.append(dict(remote=remote,archived=name,bytes=r['bytes'],sha256=r['sha256']))
 assert not missing,missing
 ext={'.py','.json','.jsonl','.md','.txt','.log','.sha256','.size','.bytes','.yaml','.yml','.csv','.tsv','.ps1','.sh'}
 patterns=[rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',rb'gh[pousr]_[A-Za-z0-9]{25,}',rb'github_pat_[A-Za-z0-9_]{30,}',rb'Bearer\s+[A-Za-z0-9_.-]{30,}',rb'eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}',rb'https?://[^\s/\x22\x27]+:[^\s/@\x22\x27]+@']
 rows=[];public=[];excluded=[]
 for name,p in sorted(selected.items()):
  assert not p.is_symlink();raw=p.read_bytes();stored=name if len(str(D/'payload'/name))<=235 else 'long_path_payload/'+sha(name.encode())+p.suffix;put(D/'payload'/stored,raw);row=dict(name=name,stored_name=stored,bytes=len(raw),sha256=sha(raw));rows.append(row)
  if p.suffix.lower() in ext:
   raw.decode('utf-8-sig')
   assert len(raw)<50*1024**2
   for pat in patterns:assert not re.search(pat,raw),('CREDENTIAL_PATTERN_STOP',name)
   dest='evidence/'+name
   if len(str(PUB/dest))>235:dest='long_path_evidence/'+sha(name.encode())[:24]+p.suffix
   put(PUB/dest,raw);public.append(dict(name=dest,original_relative_path=name,bytes=len(raw),sha256=sha(raw)))
  else:excluded.append(dict(**row,reason='Binary/runtime/fixture saved locally;not published'))
 write(D/'local_manifest_v1.json',rows);write(PUB/'public_manifest_v1.json',public);write(PUB/'dependency_source_mapping_v1.json',resolved);write(PUB/'public_binary_exclusions_v1.json',excluded)
 readme="""# Cranial-BCSP-FullMamba · BCSP-SBC

Frozen code/results archive, 2026-11-29. **D1 passed under accepted calibration/device amendments; C1 failed the original gates; cross-fold replication was not confirmed. SBC is closed.**

C1 S-N J Cover@2 +0.318854pp (minimum +2pp),13/21 improved sources (minimum14),CI lower -1.222231pp;J P95 +0.647669mm (maximum+0.25),J Cover@3 -1.358570pp (minimum-0.50). S-R/H/B pass;these do not replace the S-N utility requirement. No SBC D2,SkullFix or C1 deployment rescue was run.

Contains protocol and complete Chinese report,isolated loss/FC boundary,tests,calibration failure and explicit one-time amendment,eight FC780 training freezes,two five-arm Native525 evaluations,CPU scores/source bootstrap,independent audits,D deployment measurements and C/D decisions. Historical execution authorization files are evidence only and authorize no rerun. Exact inherited sources are mapped by SHA256;environment dependencies remain separately bound in requests.

No checkpoint,raw segmentation or binary point/prediction arrays are published. Full runtime/fixture payload is in a verified local archive;real predictions and key weights have separate local backup receipts. Public path shortening is reversible using public_manifest_v1.json. Full-precision evidence paths are historical and environment-specific.

Main report: evidence/outputs/Cranial_BCSP_FullMamba_BCSP_SBC_完整实验报告_zh_2026-11-29_v1.md

D/C are historically exposed development conditions with overlapping training sources,not independent held-out tests or a factorial seed study. Clinical implantability is not established. Do not relabel the post-failure calibration amendment as an unmodified-protocol pass.
"""
 put(D/'README.md',readme.encode());put(PUB/'README.md',readme.encode())
 a=D/'BCSP_SBC_code_results_full_v1.tar.gz'
 with tarfile.open(a,'x:gz',compresslevel=6) as t:
  for r in rows:t.add(D/'payload'/r['stored_name'],arcname=r['name'],recursive=False)
 with tarfile.open(a,'r:gz') as t:
  members=t.getmembers();assert len(members)==len(rows)
  for m,r in zip(members,rows):
   raw=t.extractfile(m).read();assert m.isfile() and m.name==r['name'] and len(raw)==r['bytes'] and sha(raw)==r['sha256']
 ar=rec(a);put(Path(str(a)+'.sha256'),(ar['sha256']+'  '+a.name+'\n').encode())
 receipt=dict(status='SBC_LOCAL_ARCHIVE_AND_PUBLIC_PAYLOAD_VERIFIED',archive=dict(**ar,members=len(rows)),local_payload=str(D/'payload'),public_payload=str(PUB),public_text_files=len(public),local_only_binary_files=len(excluded),inherited_sources_resolved=len(resolved),secret_pattern_scan_pass=True,GitHub_pushed=False,server_writes=0,new_experiment_calls=0)
 write(D/'archive_receipt_v1.json',receipt);write(B/'SBC_local_archive_receipt_v1.json',receipt);print(json.dumps(receipt),flush=True)
if __name__=='__main__':main()

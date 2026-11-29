"""Freeze pre-distance pilot list and read server assets only. No model imports."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def load(p):return json.loads(p.read_bytes())
def save(name,value):
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def probe(rows,name):
    code='''import json,hashlib,socket,os
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-mt93wz-0' and os.getuid()==1000
rows=ROWS
out=[]
for r in rows:
 p=Path(r['path']);o=dict(r,exists=p.exists(),symlink=p.is_symlink())
 if p.is_file() and not p.is_symlink():
  h=hashlib.sha256()
  with p.open('rb') as f:
   for b in iter(lambda:f.read(1048576),b''):h.update(b)
  o.update(actual_bytes=p.stat().st_size,actual_sha256=h.hexdigest())
  o['match']=o['actual_bytes']==r['bytes'] and o['actual_sha256']==r['sha256']
 else:o['match']=False
 out.append(o)
print(json.dumps(out))
'''.replace('ROWS',repr(rows))
    compile(code,'<pilot-readonly>','exec')
    payload=base64.b64encode(zlib.compress(code.encode(),9)).decode()
    cmd='/opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+payload+'\')))"'
    assert len(cmd.encode())<=2048
    p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','45','--',cmd],capture_output=True,timeout=55)
    if p.returncode:
        save(name+'_failure.json',{'returncode':p.returncode,'stdout':p.stdout.decode('utf-8','replace')[-2000:]})
        raise RuntimeError('read-only asset probe failed; no retry')
    value=json.loads(p.stdout);save(name+'.json',value);return value

def main():
    p0=ROOT/'outputs/bcsp_sbc_20261128_v2/p0a_readonly_v1'
    allrows=load(p0/'D315_label_point_identity_readonly_v1.json')['files']
    types=('bilateral','frontoorbital','parietotemporal','random_1','random_2')
    used=set();selected=[]
    for typ in types:
        chosen=[]
        for r in sorted(allrows,key=lambda r:r['case_id']):
            if r['case_id'].split('__')[2]==typ and r['source_id'] not in used:
                chosen.append(r);used.add(r['source_id'])
                if len(chosen)==3:break
        assert len(chosen)==3
        selected.extend(chosen)
    historical=load(ROOT/'outputs/bcsp_ejtc_20261127_v2/p0b_pilot15_v1/pilot_scope.json')
    assert [r['case_id'] for r in selected]==historical['case_ids']
    for r in selected:
        for k in ('labels','record','point'):
            p=Path(r[k]['path']);assert p.stat().st_size==r[k]['bytes'] and sha(p)==r[k]['sha256']
    scope={'status':'PILOT_LIST_LOCKED_BEFORE_NEW_DISTANCES','case_ids':[r['case_id'] for r in selected],
           'cases':selected,'donor_sha256':'90de5ef5b9a20bd141b098ce95f6aafc88f9ab62e4285cef21682c60141c4048',
           'selection':'ordered five defect types, lexical canonical ID, first three unused sources each',
           'full_forward_limit':15,'cache_FC_replay_limit':15,'loss_backward_optimizer_steps':[0,0,0],
           'band_mm':[1,3],'per_region_minimum':{'active_rows':32,'active_fraction':.1,'distinct_parent_groups':16},
           'pilot_support_pass_cases_minimum':12,'TV':'record only for pilot; no TV gate at 15-case stage',
           'no_development_inputs':True,'retry':False,'extra_cases':False,'training_authorized':False}
    save('pilot15_scope_v1.json',scope)
    contract=load(p0/'FC_and_actual_L0_static_contract_v1.json')
    rows=[{'kind':'dependency','name':r['key'],'path':r['remote_path'],'bytes':r['bytes'],'sha256':r['sha256']} for r in contract['source_bindings']]
    rows += [{'kind':'input','path':'/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/'+Path(r['point']['path']).name,'bytes':r['point']['bytes'],'sha256':r['point']['sha256']} for r in selected]
    rows += [{'kind':'donor','path':'/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/OASG_A_D_seed2026112102_a7jkrj_v1/ckpt-last.pth','bytes':478859115,'sha256':scope['donor_sha256']}]
    result=[]
    for i in range(0,len(rows),3):result.extend(probe(rows[i:i+3],f'asset_batch_{i//3:02d}'))
    missing=[r for r in result if not r['match']]
    save('pilot_asset_readiness_v1.json',{'status':'ASSET_HOLD_NO_FORWARD' if missing else 'HISTORICAL_ASSETS_MATCH_PILOT_ENTRY_STILL_REQUIRED',
         'hostname':'shu-common-25721452-notebook-mt93wz-0','gpu_uuid':'GPU-34a1b996-2bd7-88e6-9dca-164b718caea6',
         'checked':len(result),'matched':len(result)-len(missing),'unmatched':missing,'full_forward_calls':0,
         'remote_writes':0,'labels':'15 verified local packages; former EJTC remote targets deleted',
         'execution_request_created':False,'remaining':'Dedicated pilot entry, support statistics CPU regression and exact transport mapping required before a final hash-bound execution request.'})
    print(json.dumps({'checked':len(result),'unmatched':len(missing),'forward_calls':0}))
if __name__=='__main__':main()

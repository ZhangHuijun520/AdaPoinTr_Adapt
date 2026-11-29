"""Local-only freeze after confirmed-device read-only readiness and CPU contracts."""
from datetime import datetime,timezone
from pathlib import Path,PurePosixPath
import ast
import hashlib
import json
import shutil

D=Path(__file__).resolve().parent; B=D.parent; ROOT=B.parents[1]
load=lambda p:json.loads(p.read_bytes())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()
def record(p): return dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=sha(p))
def put(p,v):
    with p.open('x',encoding='utf-8') as f: json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False)

def main():
    out=D/'final_freeze_v1'; out.mkdir(exist_ok=False)
    current=load(D/'identity_resources_v1.json'); final=load(D/'final_targets_resources_v1.json')
    inventory=load(D/'asset_readiness_inventory_v1.json'); support=load(D/'support_binding_v1.json')
    software=load(D/'software_metadata_v1.json'); cuda=load(D/'torch_version_metadata_v2.json')['values']['cuda']
    assert current['hostname']=='shu-common-25721452-notebook-iu955s-0' and current['uid']==1000
    assert inventory['total']==inventory['matched']==56 and not inventory['missing'] and not inventory['mismatches'] and support['match']
    assert current['GPU_returncode']==current['apps_returncode']==0 and not current['compute_pids']
    fields=[x.strip() for x in final['GPU'].split(',')]
    assert fields[:4]==['GPU-8d14c403-a24c-d914-a68d-9eb0f8544fff','NVIDIA GeForce RTX 4090 D','550.107.02','24564']
    assert int(fields[4])<=256 and int(fields[5])>=20480 and final['disk_free_bytes']>=4*1024**3
    assert all(x['absent'] and x['parent_canonical'] and x['parent_is_dir'] and x['parent_writable'] and not x['symlinks'] for x in final['targets'])
    assert software['versions']['torch']=='2.4.1+cu118' and software['versions']['numpy']=='2.2.6' and software['versions']['timm']=='1.0.27' and cuda=='11.8'
    cpu_path=D/'cpu_entry_validation_v4/CPU_short_entry_receipt_v1.json'; cpu=load(cpu_path)
    assert cpu['status']=='PASS' and len(cpu['checks'])==10
    implementation_receipt=B/'implementation_freeze_v1/P3_implementation_review_receipt_v1.json'
    p3=load(implementation_receipt); assert p3['checks_passed']==33
    pilot=load(B/'implementation_freeze_v1/A_first2_real_pilot_scope_DRAFT_v1.json')
    parent=load(ROOT/'outputs/bcsp_oasg_20261124_v1/seed2_training_v1/OASG_seed2_A_D_training_execution_request_v1.json')
    identity=dict(hostname=current['hostname'],uid=1000,python_realpath=current['python_realpath'],python_version=current['python_version'],gpu_uuid=fields[0],gpu_name=fields[1],driver_version=fields[2],total_MiB=fields[3],torch_version=software['versions']['torch'],numpy_version=software['versions']['numpy'],timm_version=software['versions']['timm'],torch_cuda_version=cuda)
    root=PurePosixPath(final['targets'][0]['path']); output=final['targets'][1]['path']; launch_output=final['targets'][2]['path']
    payload=[]; bindings={}
    for key,name in [('observer','lgcs_native_observer_v1.py'),('replay','lgcs_d_replay_v1.py'),('reference','lgcs_reference_v1.py'),('kernels','lgcs_point_kernels_v1.py')]:
        p=B/'implementation_freeze_v1/source_snapshot'/name
        old=next(x for x in p3['source_snapshot'] if Path(x['snapshot']['path'])==p)
        assert record(p)==old['snapshot']
        r=record(p); remote=dict(path=str(root/name),bytes=r['bytes'],sha256=r['sha256'])
        bindings[key]=remote; payload.append(dict(local=r,remote=remote))
    for key,name in [('worker','lgcs_pilot2_entry_v1.py'),('launcher','lgcs_pilot2_launcher_v1.py')]:
        p=D/name; ast.parse(p.read_bytes()); r=record(p)
        bindings[key]=dict(path=str(root/name),bytes=r['bytes'],sha256=r['sha256']); payload.append(dict(local=r,remote=bindings[key]))
    cases=[]
    for row in pilot['cases']:
        cid=row['case_id']; raw={}
        for local_key,remote_key,suffix in [('D_raw','D','D'),('G_reference_CPU_only','G_reference','G')]:
            original=row[local_key]; p=Path(original['path']); r=record(p)
            assert r['bytes']==original['bytes'] and r['sha256']==original['frozen_sha256']
            remote=dict(path=str(root/'raw'/f'{cid}_{suffix}.nrrd'),bytes=r['bytes'],sha256=r['sha256'])
            raw[remote_key]=remote; payload.append(dict(local=r,remote=remote))
        point_path=parent['data_root']+'/points/'+cid+'_8192.npz'
        point=next(x['expected'] for x in inventory['files'] if x['expected']['path']==point_path)
        cases.append(dict(case_id=cid,source_id='train:'+cid.split('__')[1],point=point,center=row['normalization']['center'],scale=row['normalization']['scale'],**raw))
    reused=[x['expected'] for x in inventory['files']]+[support['binding']]
    checkpoint=next(x for x in reused if x['sha256']==pilot['checkpoint']['sha256'])
    parent={k:parent[k] for k in ('project','model_root','data_root','site_packages','dependencies','provider','implementation','module_names','parent_scope','static_config','fold','point_manifest','p2_support')}
    parent['identity']=identity
    request_name='LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json'
    controls=dict(request=str(root/request_name),authorization=str(root/'authorization.json'),runtime=str(root/'runtime.json'))
    environment=dict(CUDA_VISIBLE_DEVICES=identity['gpu_uuid'],CUBLAS_WORKSPACE_CONFIG=':4096:8',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',PYTHONDONTWRITEBYTECODE='1',CUDA_CACHE_DISABLE='1',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',MPLBACKEND='Agg')
    resources=dict(wall_seconds=3600,monitor_interval_seconds=2,smi_timeout_seconds=8,rss_bytes=12*1024**3,minimum_disk_bytes=4*1024**3,output_bytes=1024**3,torch_peak_bytes=20*1024**3,device_used_MiB=22528,idle_used_MiB=256,minimum_start_free_MiB=20480)
    deadline='2026-11-30T23:59:00+08:00'
    assert final['server_unix_time']+resources['wall_seconds']<=datetime.fromisoformat(deadline).timestamp()
    q=dict(schema='LGCS-P0-first2-native6-v1',status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False,date_Asia_Shanghai='2026-11-29',fold='D',mother_seed=2026112102,head_seed=2026112402,identity=identity,install_root=str(root),output=output,launcher_evidence_root=launch_output,controls=controls,parent=parent,checkpoint=checkpoint,cases=cases,bindings=bindings,payload_assets=[x['remote'] for x in payload],reused_assets=reused,counts=dict(complete_forward=6,loss=0,backward=0,optimizer_step=0),call_order=[dict(case_id=c['case_id'],mode=mode) for c in cases for mode in ('baseline','observed1','observed2')],environment=environment,resources=resources,reference_wall_seconds=600,deadline=deadline,zero_update=True,automatic_retry=False,automatic_resume=False,B_group_authorized=False,total_plan_forward_ceiling=34,first2_calls_count_toward_plan=True,raw_volume_policy='Four exact local D/G originals materialized only under separately authorized non-overwrite installation; no broad server raw search.',native_input_policy='partial only; no G array enters model or point-only direction',equivalence_policy='Q/P ordered byte equality; actual KNN/FPS repeats exact; no tolerance relaxation',point_weights_scope='CPU reference C/L/C0/U only; no direction-null science decision or candidate GPU validation in this pilot',scientific_decision_authorized=False,after_success='Independent formal post-diagnostic freeze audit; P0A_READY still requires all remaining plan prerequisites',cross_device_limit='Frozen checkpoint trained on a different GPU/driver; baseline vs observed compare only within this same current device. No historical prediction byte equivalence assumed.',CPU_evidence=dict(implementation=record(implementation_receipt),short_entry=record(cpu_path)),execution_boundary='Freeze only. Upload, non-overwrite installation, and exact-hash single execution separately authorized.')
    qp=out/request_name; put(qp,q); qr=record(qp)
    (out/(request_name+'.sha256')).write_text(qr['sha256']+'  '+request_name+'\n',encoding='ascii')
    payload.append(dict(local=qr,remote=dict(path=controls['request'],bytes=qr['bytes'],sha256=qr['sha256'])))
    put(out/'pending_payload_sources_v1.json',dict(status='LOCAL_PAYLOAD_INDEX_ONLY_NOT_A_TRANSPORT_OR_INSTALL_MAPPING',files=payload,count=len(payload),bytes=sum(x['local']['bytes'] for x in payload)))
    for p in (D/'lgcs_pilot2_entry_v1.py',D/'lgcs_pilot2_launcher_v1.py',D/'verify_short_entry_cpu_v1.py'):
        shutil.copyfile(p,out/p.name)
    put(out/'P3_and_request_freeze_receipt_v1.json',dict(status='READY_FOR_SEPARATE_TRANSPORT_AND_AUTHORIZATION',request=qr,identity=identity,remote_assets_exact_hash_verified=57,local_raw_volumes_hash_verified=4,short_entry_CPU_checks=10,prior_CPU_checks=33,new_payload_files=len(payload),new_payload_bytes=sum(x['local']['bytes'] for x in payload),resource_snapshot=record(D/'final_targets_resources_v1.json'),remote_assets_inventory=record(D/'asset_readiness_inventory_v1.json'),current_container_explicitly_confirmed=True,raw_input_numeric_replay_done=False,full_Mamba_or_CUDA_test_done=False,server_writes=0,installations=0,real_forward=0,scientific_gate_passed=False,P0A_READY=False,installation_authorized=False,execution_authorized=False,notes=['No server assets changed','Original deadline and scientific thresholds retained','Local CPU fixture failure retained and corrected without changing production for that failure','CUDA build version parsed from annotated assignment; no Torch import during readiness']))
    put(out/'freeze_hash_index_v1.json',dict(files=[record(p) for p in sorted(out.iterdir()) if p.is_file()],includes_self=False))
    print(json.dumps(dict(status='FROZEN_PENDING_AUTHORIZATION',request_sha256=qr['sha256'],remote_verified=57,payload_files=len(payload),payload_bytes=sum(x['local']['bytes'] for x in payload),server_writes=0)))

if __name__=='__main__': main()

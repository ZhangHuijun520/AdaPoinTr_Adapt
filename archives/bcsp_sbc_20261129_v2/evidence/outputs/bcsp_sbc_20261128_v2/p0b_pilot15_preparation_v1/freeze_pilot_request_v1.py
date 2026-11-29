"""Local-only freeze; creates no authorization material or server writes."""
from pathlib import Path,PurePosixPath
import ast,hashlib,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def load(p):return json.loads(p.read_bytes())
def ref(p,remote=None):
    b=p.read_bytes();return dict(path=str(p.resolve()) if remote is None else remote,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(name,obj):
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(obj,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def main():
    scope=load(HERE/'pilot15_scope_v1.json')
    ready=load(HERE/'pilot_preparation_receipt_v1.json')
    cpu=load(HERE/'pilot_cpu_validation_v2/receipt.json')
    need=lambda v:None if v else (_ for _ in ()).throw(ValueError('frozen prerequisite mismatch'))
    need(cpu['status']=='ARTIFICIAL_CPU_PASS_NOT_REAL_CUDA_ADMISSION' and len(cpu['checks'])==8)
    need(all(c['status']=='PASS' for c in cpu['checks']) and not cpu['CUDA_initialized'])
    parent=load(ROOT/'outputs/bcsp_oasg_20261124_v1/seed2_training_v1/OASG_seed2_A_D_training_execution_request_v1.json')
    install='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1'
    output='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v1'
    sources={
      'worker':HERE/'sbc_pilot15_entry_v1.py','stats':HERE/'sbc_pilot_support_v1.py',
      'fc':HERE.parent/'p1_isolated_cpu_v1/bcsp_sbc_fc_v2.py',
      'native':ROOT/'outputs/bcsp_oasg_20261124_v1/skullfix_prediction_v2/oasg_sf_native_v2.py',
      'prefix':ROOT/'outputs/bcsp_rbss_20261126_v2/p0b_prefix16_v1/rbss_prefix16_v1.py'}
    for p in sources.values():ast.parse(p.read_bytes(),filename=str(p))
    bindings={k:ref(p,str(PurePosixPath(install)/p.name)) for k,p in sources.items()}
    cases=[]
    for r in scope['cases']:
        proof=load(Path(r['record']['path']))
        need(ref(Path(r['record']['path']))['sha256']==r['record']['sha256'])
        point=dict(r['point']);point['path']=parent['data_root']+'/points/'+Path(point['path']).name
        labels=dict(r['labels']);labels['path']=install+'/labels/'+Path(labels['path']).name
        cases.append(dict(case_id=r['case_id'],source_id=r['source_id'],point=point,labels=labels,
            target_sha256=r['target_sha256'],partial_sha256=proof.get('partial_sha256',''),
            labels_array_sha256=proof['labels_sha256'],**proof['normalization']))
    # Partial array hashes are from the original point manifest, not inferred from GT.
    rows={r['case_id']:r for r in map(json.loads,(ROOT/'outputs/cranial_bcsp_geov1_20261024/real_data_qc_v1/manifest_8192.jsonl').read_bytes().splitlines())}
    import numpy as np
    for row,source in zip(cases,scope['cases']):
        with np.load(source['point']['path'],allow_pickle=False) as z:
            partial=z['partial'];target=z['implant']
        need(hashlib.sha256(target.tobytes()).hexdigest()==row['target_sha256'])
        row['partial_sha256']=hashlib.sha256(partial.tobytes()).hexdigest()
        need(rows[row['case_id']]['normalization']==dict(center=row['center'],scale=row['scale']))
    identity=dict(parent['identity']);identity.update(hostname=ready['hostname'],gpu_uuid=ready['GPU']['uuid'],
        gpu_name=ready['GPU']['name'],driver_version=ready['GPU']['driver'],total_MiB=str(ready['GPU']['total_MiB']))
    resources=dict(parent['resources']);resources.update(wall_seconds=1800,device_used_MiB=22000)
    need(resources['device_used_MiB']<=.9*int(identity['total_MiB']))
    name='SBC_P0b_pilot15_execution_request_mt93wz_v1.json'
    controls=[install+'/'+n for n in (name,'authorization_v1.json','runtime_v1.json')]
    q=dict(schema='bcsp-sbc-p0b-pilot15-v1',status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False,
        identity=identity,resources=resources,output=output,install_root=install,control_paths=controls,
        bindings=bindings,parent=parent,cases=cases,
        checkpoint=dict(path=parent['output']+'/ckpt-last.pth',bytes=478859115,sha256=scope['donor_sha256']),
        counts=dict(full_forward=15,cache_FC_replay=15,loss=0,backward=0,optimizer_step=0),
        support_gate=dict(per_region_active_rows_min=32,per_region_active_fraction_min=.1,
            per_region_distinct_parent_groups_min=16,pilot_pass_cases_min=12,TV_gate=False),
        evidence=dict(pilot_scope=ref(HERE/'pilot15_scope_v1.json'),CPU=ref(HERE/'pilot_cpu_validation_v2/receipt.json'),
            readiness=ref(HERE/'pilot_preparation_receipt_v1.json')),
        boundary=dict(training=False,development=False,BNCal=False,retry=False,resume=False,extra_cases=False,
            changed_band=False,changed_donor=False),
        qualification='Artificial CPU implementation verified; actual Mamba/CUDA and band support unmeasured.')
    save(name,q)
    save('pilot_local_payload_sources_v1.json',dict(implementation={k:ref(p) for k,p in sources.items()},
        labels=[ref(Path(r['labels']['path'])) for r in scope['cases']]))
    review=dict(status='LOCAL_SHORT_ENTRY_AND_SUPPORT_REVIEW_PASS_AWAITING_FINAL_HASH_AUTHORIZATION',
        independent_review=False,CPU_checks='8/8',entry=ref(sources['worker']),request=ref(HERE/name),
        limits=q['counts'],resource_changes_from_historical_training=dict(wall_seconds=1800,device_used_MiB=22000,
           reason='bounded15-case zero-update pilot; retain other historical resource guards; GPU cap below90percent'),
        actual_GPU_run=False,remote_writes=False,transport_frozen=False,
        notes=['Native loader and constructor bytes restored under new isolated install paths; model scientific sources unchanged.',
          'Capture uses exact native replay equality; mismatch stops, no runtime widening.',
          'Statistics compute one original full pairwise matrix per case; no backward and no second native forward.',
          'Proposed file targets and complete dependency list must be rechecked before installation/execution.',
          'CPU fixture does not establish actual CUDA interface compatibility or scientific support.'])
    save('pilot_final_request_freeze_receipt_v1.json',review)
    print(json.dumps(dict(request_sha256=ref(HERE/name)['sha256'],counts=q['counts'])))
if __name__=='__main__':main()

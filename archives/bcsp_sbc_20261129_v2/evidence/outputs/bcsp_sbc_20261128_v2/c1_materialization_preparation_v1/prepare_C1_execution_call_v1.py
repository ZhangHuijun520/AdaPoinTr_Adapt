"""Local rendering only; frozen request and production sources remain unchanged."""
from pathlib import Path
import hashlib
D=Path(__file__).resolve().parent
s=(D.parent/'deployment_ns128_preparation_v1/execute_deployment128_once_v1.py').read_text(encoding='utf-8')
pairs=[('measurement_execution_attempt_v1','pilot_execution_attempt_v1'),('418eeb006b144d9fa25b1fd6d860f056982428c49c0304be3fe4d118491b7de7','08c5d8cb1cea0b9dd12050572f5be11a57511e18ceb91c94a583768b887f9375'),('SBC_NS_deployment128_execution_request_vtsubp_v1.json','SBC_C1_pilot15_execution_request_vtsubp_v1.json'),('SBC_NS_deployment128_vtsubp_install_mapping_v1.json','SBC_C1_pilot15_vtsubp_install_mapping_v1.json'),('4377a6f2e80086e0565843111f583e17aa0cfbca70ee4f56cedd24e9c4a28855','0df063c1c3830d91f718dfa35c29190668d5e7eeddd033fd4ad5ebeb04baff7e'),('d835cb5dbe084ca0b688fee96f676e1e01fe0b717c91835ebd206f7c8eeffda2','f42251b3f5d209b99948114fe59bd39fc4362dec59fa6d6b3945d85747633a42'),('A_reused71','A_reused75'),('all71_assets_verified','all75_assets_verified'),("('core','worker','scope')","('worker','prefix','scope')"),("]+[dict(path=REQ", "]+[c['labels'] for c in q['cases']]+[dict(path=REQ"),('files_verified=4','files_verified=19'),("['files_verified']==4","['files_verified']==19")]
for a,b in pairs:
 assert a in s,a
 s=s.replace(a,b)
s=s.replace("root=s.clean(q['install_root']);entries=list(root.iterdir())\nassert len(entries)==4 and sorted(str(p) for p in entries if p.is_file())==sorted(r['path'] for r in files)","root=s.clean(q['install_root']);entries=list(root.rglob('*'))\nassert {str(p) for p in entries}=={r['path'] for r in files}|{str(root/'labels')}\nassert all(not p.is_symlink() for p in entries)")
s=s.replace("    code=code.replace(\"print(json.dumps(dict(files_verified=19\",\"assert not q['original_training_to_inference_same_GPU_criterion_met']\\nprint(json.dumps(dict(files_verified=19\")", "    code=code.replace(\"print(json.dumps(dict(files_verified=19\",\"from datetime import datetime\\nimport time\\nassert time.time()+q['resources']['wall_seconds']<=datetime.fromisoformat(q['deadline_UTC']).timestamp()\\nprint(json.dumps(dict(files_verified=19\")")
s=s.replace("        group_source=json.loads(p.read_bytes())[1]['source'].replace('assert not os.path.lexists(root)','assert root.is_dir()')\n        stage='B2_group_budget';assert json.loads(call(encoded(group_source),stage))['original_deadline_full_budget_pass']\n",'')
s=s.replace('唯一一次N/S部署测量：128次forward含8次预热，零更新','唯一一次C1试点：15次完整forward及15次缓存FC回放，零更新').replace('不额外forward或FC回放','不额外forward或FC回放').replace('下一步单独授权请求完整SHA256，执行唯一一次128次部署测量、零更新','下一步单独授权该请求，执行15次完整forward＋15次缓存FC回放、零更新试点')
s=s.replace('STARTING_UNIQUE_DEPLOYMENT128_ZERO_UPDATE_MEASUREMENT','STARTING_UNIQUE_C1_PILOT15_ZERO_UPDATE').replace('D_unique_foreground_Deployment128','D_unique_foreground_C1_PILOT15').replace('UNIQUE_DEPLOYMENT128_CALL_EXIT_ZERO_AWAITING_FORMAL_MEASUREMENT_FREEZE_AUDIT','UNIQUE_C1_PILOT15_CALL_EXIT_ZERO_AWAITING_FORMAL_FREEZE_AUDIT').replace('forward_calls_expected=128,warmup_forward_calls_expected=8,measured_forward_calls_expected=120','full_forward_calls_expected=15,FC_replay_calls_expected=15').replace('formal_post_measurement_audit','formal_post_diagnostic_audit').replace('UNIQUE_DEPLOYMENT128_CALL_EXIT_ZERO','UNIQUE_C1_PILOT15_CALL_EXIT_ZERO')
assert 'original_training_to_inference_same_GPU_criterion_met' not in s
assert 'group_source' not in s and 'entries=list(root.rglob' in s and 'deadline_UTC' in s
compile(s,'execute_C1_pilot15_once_v1.py','exec')
with (D/'execute_C1_pilot15_once_v1.py').open('x',encoding='utf-8') as f:f.write(s)
print(hashlib.sha256(s.encode()).hexdigest())

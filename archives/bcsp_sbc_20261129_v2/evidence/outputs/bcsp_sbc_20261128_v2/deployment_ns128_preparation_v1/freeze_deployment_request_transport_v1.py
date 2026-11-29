"""Limited P3, final pending request and four-file transport; local writes only."""
from pathlib import Path,PurePosixPath
import ast,hashlib,importlib.util,json,tarfile,datetime
D=Path(__file__).resolve().parent
def load(p):return json.loads(Path(p).read_bytes())
def rec(p):
 p=Path(p);b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
q=load(D/'deployment128_local_candidate_v2.json');sources=load(D/'deployment128_payload_sources_v2.json');cpu=load(D/'CPU_validation_v2/CPU_validation_receipt_v1.json');ready=load(D/'server_readiness_v2/readiness_receipt_v1.json');pathcheck=load(D/'CPU_exact_training_path_binding_regression_v1.json')
assert cpu['passed']==9 and all(r['status']=='PASS' for r in cpu['checks']) and cpu['real_model_forward_calls']==cpu['CUDA_initializations']==0 and not cpu['torch_imported']
for n,r in cpu['sources'].items():assert rec(D/n)==r
for r in sources.values():assert rec(r['path'])==r
assert pathcheck['status']=='EXACT_TEN_TRAINING_PATHS_SAME_BYTES_REGRESSION_PASS'
assert ready['status']=='DEPLOYMENT128_READONLY_CURRENT_DEVICE_ASSETS_TARGETS_PASS' and ready['identity']==q['identity'] and ready['assets_hashed']==len(q['reused_assets'])==71
assert ready['install_and_output_absent'] and ready['server_writes']==ready['forward_calls']==0
tree=ast.parse(Path(sources['worker']['path']).read_bytes());ctree=ast.parse(Path(sources['core']['path']).read_bytes())
compile(tree,'deployment-worker','exec');compile(ctree,'deployment-core','exec')
calls=[n.func.attr for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)]
assert not set(calls)&{'backward','step','observe_once','register_forward_hook','register_forward_pre_hook','train'}
measure=next(n for n in ctree.body if isinstance(n,ast.FunctionDef) and n.name=='measure');assert sum(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='model' for n in ast.walk(measure))==1
assert 'torch.inference_mode' in ast.unparse(measure) and 'clock_ns' in ast.unparse(measure)
cpu_path=D/'CPU_validation_v2/CPU_validation_receipt_v1.json';ready_path=D/'server_readiness_v2/readiness_receipt_v1.json'
review=dict(status='DEPLOYMENT128_LIMITED_P3_PASS_PENDING_REAL_MEASUREMENT',review_type='Local bounded source/CPU/readiness review; not an independent external peer review',sources=sources,CPU=rec(cpu_path),path_regression=rec(D/'CPU_exact_training_path_binding_regression_v1.json'),readiness=rec(ready_path),
 checks=['Ten fixed training cases derived canonically from prior15-case pilot, two of each defect type; no developer-result selection','Exact128 full-forward schedule:8 warmups,120 measured,12 fixed alternating blocks; no loss/backward/update/FC replay','Original N/S models/weights/constructor/native dependencies unchanged; full model parameter/state-map checks inherited and re-enforced','Uninstrumented actual model(x) call with sync/perf_counter_ns; no observer hooks or output copy/hash/check inside timed boundary','Cold includes CPU-toGPU input transfer; hot input transfer excluded; both exclude model loading/switches and validation, each recorded separately','Two CPU models but only one onGPU; model switches fixed, untimed and disclosed;30 unfiltered samples per arm/path','Per-call allocated/reserved peaks captured before validation; original1.10/1.15/16MiB thresholds unchanged','State/buffer/mode/grad-flag/combinedRNG before-after equality, frozen output shape/finiteness and repeat bound; no random augmentation','Nine CPU checks exercise actual measure boundaries and worker loop using fakeCUDA/toy outputs; no actual CUDA/model latency proof','Original deadline preserved with full900-second run reservation; other resource guards inherited unchanged','Current vtsubp/GPU/driver,71 frozen dependencies/weights/inputs freshly hashed; both target roots absent','Original path readiness found missing training inputs in development directory; exact same-byte inputs independently verified in historical FoldD directory; initial record retained'],
 counts=q['counts'],resources=q['resources'],limitations=cpu['limitations']+['Original training-through-prediction sameGPU condition remains unmet; accepted cross-device deviation retained','Current GPU native path already executed and froze525 predictions; no extra GPU preflight is performed or claimed','Sampled SMI maximum is not a guaranteed instantaneous hardware peak','CPU tests do not exercise real CUDA numerical repeat behavior or actual performance gates'],real_model_calls=0,installation_authorized=False,execution_authorized=False)
p3=D/'deployment128_P3_review_v1.json';save(p3,review)
q.update(status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False)
q['evidence'].update(CPU=rec(cpu_path),P3=rec(p3),current_readiness=rec(ready_path),exact_training_path_regression=rec(D/'CPU_exact_training_path_binding_regression_v1.json'))
final=D/'SBC_NS_deployment128_execution_request_vtsubp_v1.json';save(final,q);r=rec(final)
spec=importlib.util.spec_from_file_location('deployment_final_auth',sources['worker']['path']);w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
a=dict(schema='bcsp-development-authorization-v1',request_sha256=r['sha256'],explicit_user_authorization=True,user_authorization_text='Artificial final serialized request validation only '+r['sha256'])
w.authorize(load(final),r['sha256'],a,'a'*64,dict(schema='bcsp-development-runtime-v1',request_sha256=r['sha256'],authorization_sha256='a'*64))
with Path(str(final)+'.sha256').open('x',encoding='ascii') as f:f.write(r['sha256']+'  '+final.name+'\n')
T=D/'transport_vtsubp_v1';T.mkdir(exist_ok=False)
payload=[Path(sources[k]['path']) for k in ('core','worker','scope')]+[final]
archive=T/'SBC_NS_deployment128_vtsubp_transport_v1.tar.gz'
with archive.open('xb') as f,tarfile.open(fileobj=f,mode='w:gz') as t:
 for p in payload:t.add(p,arcname=p.name,recursive=False)
with tarfile.open(archive,'r:gz') as t:
 assert t.getnames()==[p.name for p in payload]
 for p in payload:assert t.extractfile(p.name).read()==p.read_bytes()
ar=rec(archive)
with Path(str(archive)+'.sha256').open('x',encoding='ascii') as f:f.write(ar['sha256']+'  '+archive.name+'\n')
with Path(str(archive)+'.size').open('x',encoding='ascii') as f:f.write(str(ar['bytes'])+'\n')
remote_archive='/home/jovyan/'+archive.name
mapping=dict(schema='bcsp-sbc-deployment128-no-overwrite-install-v1',status='FROZEN_LOCAL_MAPPING_UPLOAD_INSTALL_AND_EXECUTION_SEPARATELY_AUTHORIZED',request_sha256=r['sha256'],identity=q['identity'],resources=q['resources'],upload=dict(path=remote_archive,bytes=ar['bytes'],sha256=ar['sha256']),upload_checksum_path=remote_archive+'.sha256',upload_size_path=remote_archive+'.size',new_install_root=q['install_root'],directories_to_create=[q['install_root']],files=[dict(member=p.name,target=str(PurePosixPath(q['install_root'])/p.name),bytes=p.stat().st_size,sha256=rec(p)['sha256']) for p in payload],reused_assets=q['reused_assets'],reused_asset_count=71,parents_to_revalidate=[str(PurePosixPath(q['install_root']).parent),str(PurePosixPath(q['output']).parent)],runtime_controls_must_be_absent=q['control_paths'][1:],output_must_be_absent=q['output'],install_policy=dict(no_overwrite=True,no_symlinks=True,exclusive_create=True,no_model_import=True,no_test_or_forward=True,fail_stop=True),execution_authorized=False,original_training_to_inference_same_GPU_criterion_met=False)
mappingpath=T/'SBC_NS_deployment128_vtsubp_install_mapping_v1.json';save(mappingpath,mapping)
receipt=dict(status='DEPLOYMENT128_FINAL_PENDING_REQUEST_AND_FOUR_FILE_TRANSPORT_FROZEN',timestamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),request=r,CPU=rec(cpu_path),P3=rec(p3),readiness=rec(ready_path),transport=ar,installation_mapping=rec(mappingpath),new_files=4,new_directories=1,reused_assets=71,counts=q['counts'],identity=q['identity'],server_writes=0,real_model_calls=0,upload_performed=False,installation_authorized=False,execution_authorized=False)
save(D/'final_request_transport_freeze_receipt_v1.json',receipt)
lines=['# SBC N／S 部署测量待授权包','',f'请求完整SHA256：`{r["sha256"]}`。','',
 '本轮仅完成本机实施、9项人工CPU合同验证、限定P3与服务器只读就绪核验；没有安装或调用GPU模型。','',
 '固定10个训练病例来自此前15例清单，每种缺损按ID取前两例；两种完整Native路径、每臂每例3次测量。8次预热＋120次测量＝128次forward；loss/backward/optimizer step均为0。模型装载及切换在计时外，GPU仅驻留一个模型；冷路径包括输入CPU→GPU传输，热路径在计时前传输输入。结果校验、SMI查询和状态指纹在计时外。','',
 '原门槛：各路径S/N P50≤1.10、P95≤1.15，peak allocated增量≤16 MiB。全部30个样本参与分位数计算，不筛最快子集。SMI记录为采样最大占用，不宣称捕获瞬时峰值。原跨设备限制保留，CPU通过不代表CUDA测量或时延门通过。','',
 '```mermaid','flowchart LR','    A[CPU与只读就绪核验通过] --> B[上传包核验]','    B --> C[单独授权四文件不覆盖安装]','    C --> D[正式安装后冻结审计]','    D --> E[按完整哈希单独授权128次执行]','    E --> F[正式测量后冻结审计]','```','',
 '上传本目录transport_vtsubp_v1中的压缩包及同名.sha256、.size文件到服务器/home/jovyan/。随后只读核验，四文件不覆盖安装与128次单次执行各自授权。失败即停，不自动重试。','',
 f'包：`{archive.name}`；{ar["bytes"]}字节；SHA256 `{ar["sha256"]}`。','',
 '四个载荷：'+', '.join('`'+p.name+'`' for p in payload)+'。','',
 '输入路径修订仅将10个训练输入绑定到已独立核验的历史FoldD目录；病例、逐行字节、归一化、权重、公式及128次预算均不变，首次缺路径记录保留。']
with (D/'部署测量准备与上传说明_zh_v1.md').open('x',encoding='utf-8') as f:f.write('\n'.join(lines)+'\n')
save(D/'preparation_evidence_sha256_index_v1.json',{p.name:rec(p) for p in sorted(D.iterdir()) if p.is_file()})
print(json.dumps(receipt,ensure_ascii=True))

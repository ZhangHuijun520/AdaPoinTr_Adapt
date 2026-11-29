"""Isolated H-entry adaptation only; preserve the frozen R sources and shared core."""
from pathlib import Path
import hashlib,json
BASE=Path(__file__).resolve().parent;R=BASE/'d1_training_preparation_v1';OUT=BASE/'d1_h_d_preparation_v1'
def main():
 OUT.mkdir();source=R/'sbc_R_D_training_entry_v1.py';assert hashlib.sha256(source.read_bytes()).hexdigest()=='979c853ac4ffed1722d48cd27010816419af0311e6040cb171f6fa9fef2acb4e'
 s=source.read_text(encoding='utf-8').replace('SBC R_D only:','SBC H_D only:').replace('bcsp-sbc-R-D-FC780-training-v1','bcsp-sbc-H-D-FC780-training-v1').replace('new pending R training request','new pending H training request')
 s=s.replace("q['arm']=='R'","q['arm']=='H'").replace('optimizer_step=780,autograd_grad=0','optimizer_step=780,autograd_grad=10').replace('R only780 contract','H only780 contract').replace('sbc_RD','sbc_HD')
 helpers='''def validate_pair(q,credential,initial):
 need(credential['status']=='R_D_FROZEN_CREDENTIAL_FOR_NEXT_PAIRED_ARM_PREPARATION' and credential['next_arm']=='H','frozen R pairing credential')
 need(q['checkpoint']==credential['mother'] and q['checkpoint']!=credential['final_checkpoint'],'restart common mother, not trained R')
 for k in ('initial','order','lambdas'):need(q['bindings'][k]==credential[k],'same paired '+k)
 need(q['paired_R_request_sha256']==credential['request_sha256'] and q['paired_R_checkpoint']==credential['final_checkpoint'],'exact frozen R evidence')
 need(initial['starting_RNG_sha256']==q['common_start']['initial']['starting_RNG_sha256'],'paired starting RNG')
def load_training_rows(cases,support,np):
 arrays={}
 for r in cases:
  need(r['case_id'] not in arrays,'unique training cases')
  with np.load(support.exact(r['cache']),allow_pickle=False) as z:row={k:z[k].copy() for k in ('H','Q')}
  with np.load(support.exact(r['point']),allow_pickle=False) as z:row['G']=z['implant'].copy()
  with np.load(support.exact(r['labels']),allow_pickle=False) as z:row['labels']=z['labels_G'].copy()
  need(row['H'].shape==(256,384) and row['Q'].shape==(256,3) and row['G'].shape==(8192,3),'cached shape')
  need(all(row[k].dtype==np.float32 and np.isfinite(row[k]).all() for k in ('H','Q','G')),'finite FP32 cached training data')
  need(row['labels'].dtype==np.uint8 and row['labels'].shape==(8192,) and set(np.unique(row['labels']))=={0,1},'uint8 E0/J1 labels')
  for k in ('H','Q'):need(hashlib.sha256(row[k].tobytes()).hexdigest()==r['array_hashes'][k],'actual cached input rows')
  need(hashlib.sha256(row['G'].tobytes()).hexdigest()==r['target_sha256'],'ordered training GT')
  need(hashlib.sha256(row['labels'].tobytes()).hexdigest()==r['labels_array_sha256'],'ordered region labels')
  arrays[r['case_id']]=row
 return arrays
def batch_from_rows(torch,np,arrays,records,ids,device):
 need(len(ids)==len(set(ids))==8 and all(c in arrays and c in records for c in ids),'exact batch8 identities')
 b={k:torch.from_numpy(np.stack([arrays[c][k] for c in ids])).to(device) for k in ('H','Q','G','labels')}
 b['region_records']=[dict(case_id=c,target_sha256=records[c]['target_sha256'],labels_sha256=records[c]['labels_array_sha256']) for c in ids]
 return b
'''
 s=s.replace('def run(q,support,out,emit,sample):',helpers+'\ndef run(q,support,out,emit,sample):')
 marker="initial=json.loads(support.exact(q['bindings']['initial']).read_bytes());lambdas=json.loads(support.exact(q['bindings']['lambdas']).read_bytes());validate(q,contract,order,assets)"
 assert s.count(marker)==1;s=s.replace(marker,marker+"\n credential=json.loads(support.exact(q['bindings']['R_credential']).read_bytes());validate_pair(q,credential,initial)")
 begin=s.index(' arrays={}\n',s.index('def run('));end=s.index(' def checked_sample():',begin)
 s=s[:begin]+" arrays=load_training_rows(assets['cases'],support,np);records={r['case_id']:r for r in assets['cases']}\n class Ops:\n  def batch(self,ids):return batch_from_rows(torch,np,arrays,records,ids,'cuda:0')\n"+s[end:]
 s=s.replace("step=780,epoch=19,arm='R'","step=780,epoch=19,arm='H'").replace("adapter.FCOnlyAdapter,'R',order","adapter.FCOnlyAdapter,'H',order")
 compile(s,str(OUT/'sbc_H_D_training_entry_v1.py'),'exec');(OUT/'sbc_H_D_training_entry_v1.py').write_text(s,encoding='utf-8',newline='\n')
 credential=R/'post_training_freeze_audit_v1/R_D_pairing_freeze_credential_v1.json';b=credential.read_bytes();(OUT/credential.name).write_bytes(b)
 with (OUT/'entry_adaptation_scope_v1.json').open('x',encoding='utf-8') as f:json.dump(dict(status='ISOLATED_H_ENTRY_PREPARED_PENDING_CPU',R_source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),H_source_sha256=hashlib.sha256(s.encode()).hexdigest(),
  shared_core_modified=False,scientific_settings_changed=False,new_GPU_preflight=False,new_labels_created=False,new_data_sampled=False,training_started=False),f,indent=2)
 print('H_ENTRY_MINIMAL_ADAPTATION_CREATED_NO_TRAINING')
if __name__=='__main__':main()

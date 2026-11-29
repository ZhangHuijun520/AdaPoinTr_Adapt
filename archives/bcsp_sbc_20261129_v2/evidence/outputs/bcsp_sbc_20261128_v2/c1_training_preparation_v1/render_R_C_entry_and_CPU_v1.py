"""Minimal C fold entry/batch identity binding and targeted CPU test rendering."""
from pathlib import Path
import ast
D=Path(__file__).resolve().parent;B=D.parent;OLD=B/'d1_training_preparation_v1'
s=(OLD/'sbc_R_D_training_entry_v1.py').read_text(encoding='utf-8')
s=s.replace('SBC R_D only','SBC R_C only').replace('bcsp-sbc-R-D-FC780-training-v1','bcsp-sbc-R-C-FC780-training-v1').replace('2026112102,2026112402','2026112101,2026112402')
s=s.replace("    UNREACHABLE","    UNREACHABLE")
needle=" need(q['arm']=='R' and q['counts']=="
assert needle in s
extra=""" need(q['fold']==contract['fold']==order['fold']==assets['fold']=='C' and q['mother_seed']==contract['mother_seed']==2026112101,'C fold/seed binding')
 need(q['checkpoint']['sha256']=='d75ea771d69b05484917f2464c1e3785f79efefdafe80f9b4cf56c008f8a6022','C mother binding')
 refs={r['case_id']:r for r in assets['cases']};keys=[]
 for row in order['steps']:
  values=[dict(case_id=cid,source_id=refs[cid]['source_id'],cache=refs[cid]['cache']['sha256'],H=refs[cid]['array_hashes']['H'],Q=refs[cid]['array_hashes']['Q'],G=refs[cid]['target_sha256'],labels=refs[cid]['labels_array_sha256']) for cid in row['case_ids']]
  keys.append(hashlib.sha256(json.dumps(values,sort_keys=True,separators=(',',':')).encode()).hexdigest())
 need(len(keys)==780 and keys==order['batch_content_sha256_by_step'],'C per-batch frozen content keys')
"""
s=s.replace(needle,extra+needle,1)
s=s.replace("ck=torch.load(support.exact(q['checkpoint']),map_location='cpu',weights_only=True);model.load_state_dict(ck['base_model'],strict=True);del ck", "ck=torch.load(support.exact(q['checkpoint']),map_location='cpu',weights_only=True)\n need(ck.get('scq_prime_run_identity')==dict(variant='A',fold='C',seed=2026112101) and ck.get('epoch')==99 and ck.get('updates')==3900,'C mother checkpoint metadata')\n model.load_state_dict(ck['base_model'],strict=True);del ck")
s=s.replace("step=780,epoch=19,arm='R'", "step=780,epoch=19,arm='R',fold='C'")
s=s.replace("  with (out/'completion.json').open('x',encoding='utf-8')", "  stop.set();thread.join(20);need(not thread.is_alive(),'monitor ended before completion')\n  with (out/'completion.json').open('x',encoding='utf-8')")
ast.parse(s)
with (D/'sbc_R_C_training_entry_v1.py').open('x',encoding='utf-8') as f:f.write(s)
for src in [OLD/'sbc_fc_training_core_v1.py',B/'p1_isolated_cpu_v1/bcsp_sbc_train_adapter_v1.py',B/'p1_calibration_amendment_v1/bcsp_sbc_loss_pcap_v2.py']:
 with (D/src.name).open('xb') as f:f.write(src.read_bytes())
s=(OLD/'verify_R_D_training_cpu_v2.py').read_text(encoding='utf-8').replace("OUT=HERE/'CPU_validation_v2'","OUT=HERE/'CPU_validation_v1'")
s=s.replace('sbc_R_D_training_entry_v1.py','sbc_R_C_training_entry_v1.py').replace('D1_','C1_').replace('bcsp-sbc-R-D-FC780-training-v1','bcsp-sbc-R-C-FC780-training-v1')
s=s.replace("q=dict(arm='R',counts=", "q=dict(arm='R',fold='C',mother_seed=2026112101,checkpoint=dict(sha256='d75ea771d69b05484917f2464c1e3785f79efefdafe80f9b4cf56c008f8a6022'),counts=")
s=s.replace("  entry.validate(q,contract,order,assets)\n", "  entry.validate(q,contract,order,assets)\n  for field,value in [('fold','D'),('mother_seed',2026112102)]:\n   bad=copy.deepcopy(q);bad[field]=value;rejected(lambda:entry.validate(bad,contract,order,assets),'C fold')\n  bad=copy.deepcopy(order);bad['batch_content_sha256_by_step'][0]='0'*64;rejected(lambda:entry.validate(q,contract,bad,assets),'content keys')\n",1)
compile(s,'verify_R_C_training_cpu_v1.py','exec')
with (D/'verify_R_C_training_cpu_v1.py').open('x',encoding='utf-8') as f:f.write(s)
print('R_C_ENTRY_AND_CPU_TESTS_RENDERED_NO_REMOTE_CALLS')

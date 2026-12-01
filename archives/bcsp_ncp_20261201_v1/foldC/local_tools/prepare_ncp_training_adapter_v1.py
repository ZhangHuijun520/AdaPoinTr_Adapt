"""Isolated minimal training-loop adaptation; no model or optimizer execution."""
from pathlib import Path
import ast,hashlib
R=Path(__file__).resolve().parent.parent;P=R/'outputs/bcsp_sbc_20261128_v2/c1_training_preparation_v1/sbc_fc_training_core_v1.py';O=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1';O.mkdir(exist_ok=True)
s=P.read_text(encoding='utf-8');changes={
 "arm in ('R','H','B','S')":"arm in ('R','S','K','T')",
 "coefficient=0. if arm=='R' else lambdas['coefficients']['lambda_H' if arm=='H' else 'lambda_band']['value']":"coefficient=0. if arm=='R' else 1.\n need(lambdas==dict(lambda_band=.00398726344172444,lambda_NCP=.09999999403953552),'frozen common coefficients')",
 "regions=None if arm in ('R','B') else":"loss.bind_batch(b,row['case_ids'])\n    regions=None if arm=='R' else"
}
for a,b in changes.items():assert a in s,a;s=s.replace(a,b)
ast.parse(s)
with (O/'ncp_training_core_v1.py').open('x',encoding='utf-8',newline='\n') as f:f.write(s)
print(hashlib.sha256(P.read_bytes()).hexdigest())

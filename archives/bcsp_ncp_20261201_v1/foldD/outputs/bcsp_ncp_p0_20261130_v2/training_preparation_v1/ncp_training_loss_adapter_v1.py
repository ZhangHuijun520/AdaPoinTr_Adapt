"""Four-arm facade for frozen SBC FC780 loop; requires exact external batch binding."""
import torch
from ncp_loss_v1 import objective as ncp_objective,LAMBDA_BAND
LAMBDA_KEEP=.09999999403953552
def need(v,s):
    if not v:raise ValueError(s)
class BoundTrainingLoss:
    def __init__(self,legacy,fold,training_ids):
        need(fold in ('C','D') and len(training_ids)==len(set(training_ids))==315,'fold315 training roster')
        self.legacy,self.fold,self.ids=legacy,fold,set(training_ids);self.batch=None;self.case_ids=None
    def bind_batch(self,b,ids):
        need(len(ids)==len(set(ids))==8 and set(ids)<=self.ids,'exact8 training batch')
        self.batch=b;self.case_ids=tuple(ids)
    def bind_regions(self,*args):return self.legacy.bind_regions(*args)
    def objective(self,bridge,Q,P,G,arm,coefficient,scale=None,regions=None):
        need(arm in ('R','S','K','T') and coefficient==(0. if arm=='R' else 1.),'fixed arm/diagnostic facade coefficient')
        need(self.batch is not None and G is self.batch['G'] and Q is self.batch['Q'],'actual batch object binding')
        if arm in ('R','S'):
            # Preserve exact pre-existing R/S loss and evaluation order.
            t=self.legacy.objective(bridge,Q,P,G,arm,0. if arm=='R' else LAMBDA_BAND,scale,regions)
            aux=None if arm=='R' else LAMBDA_BAND*t['auxiliary']
        else:
            need('native_reference' in self.batch,'formal fixed native reference required')
            ref=self.batch['native_reference'];need(ref.fold==self.fold and ref.case_ids==self.case_ids,'native reference fold/order')
            need(self.batch.get('all315_reference_freeze_pass') is True,'full315 reference audit before training')
            t=ncp_objective(self.legacy,bridge,Q,P,G,arm,self.case_ids,self.fold,ref,regions,scale,LAMBDA_KEEP)
            aux=LAMBDA_KEEP*t['keep']
            if arm=='T':aux=LAMBDA_BAND*t['band']+aux
        need(bool(torch.isfinite(t['loss'])),'finite training loss')
        return dict(t,auxiliary=aux,band_value=t.get('band',None if arm=='R' else t.get('auxiliary') if arm=='S' else None),lambda_band=LAMBDA_BAND,lambda_NCP=LAMBDA_KEEP)

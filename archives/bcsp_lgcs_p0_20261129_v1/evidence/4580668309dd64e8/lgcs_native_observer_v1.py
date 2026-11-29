"""Bounded single-thread observation of the frozen DGCNN grouper; no new forward."""
import ctypes
import hashlib
import random
from pathlib import Path
from types import MethodType
import numpy as np
import torch

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def tensor_sha(x):
    x=x.detach().cpu().contiguous()
    return hashlib.sha256(ctypes.string_at(x.data_ptr(),x.numel()*x.element_size())).hexdigest()

def state_hashes(model):
    return {k:tensor_sha(v) for k,v in model.state_dict().items()}

def rng_hashes():
    name,keys,pos,has_gauss,gauss=np.random.get_state()
    return dict(python=hashlib.sha256(repr(random.getstate()).encode()).hexdigest(),numpy=hashlib.sha256(repr((name,pos,has_gauss,gauss)).encode()+keys.tobytes()).hexdigest(),torch_cpu=tensor_sha(torch.random.get_rng_state()),torch_cuda=[tensor_sha(x) for x in torch.cuda.get_rng_state_all()] if torch.cuda.is_initialized() else None)

def max_summary(z):
    require(z.ndim==4 and z.shape[-1]==16 and bool(torch.isfinite(z).all()), 'finite B,C,M,K16 prepool')
    z=z.detach().cpu()
    top1, first=z.max(-1)
    ties=z==top1.unsqueeze(-1)
    mask=(ties.to(torch.int32)*(1 << torch.arange(16,dtype=torch.int32))).sum(-1).to(torch.int32)
    ordered=z.topk(2,dim=-1).values
    strict=torch.where(ties,torch.full_like(z,-torch.inf),z).max(-1).values
    valid=torch.isfinite(strict)
    # Keep undefined strict-second separate; no Infinity/NaN in serialized arrays.
    strict_saved=torch.where(valid,strict,top1)
    return dict(z_shape=list(z.shape),z_sha256=tensor_sha(z),top1=top1,top2=ordered[...,1],margin=top1-ordered[...,1],strict_top2=strict_saved,strict_margin=top1-strict_saved,strict_top2_valid=valid,winner_tie_mask=mask,tie_count=ties.sum(-1),native_first_argmax=first,pooled_sha256=tensor_sha(top1),pool_axes=[-1],norm_axes='channel_group,center,neighbor; within sample',norm_groups=4)

class NativeGrouperObserver:
    """Use only around one eval/no_grad Native call. Reject reentry/concurrency.

    Temporarily wraps the exact grouper call and its actual KNN/FPS providers;
    restores every binding on exceptions. No RNG sampling, output replacements,
    extra model forward, or parameter changes. Runtime pilot still required.
    """
    def __init__(self,grouper,case_id,expected_n=8192,centers=(512,256)):
        self.g=grouper; self.case_id=case_id; self.expected_n=expected_n
        self.centers=tuple(centers); self.calls=[]; self.fps=[]; self.pool=None
        self.handles=[]; self._active=False; self._graph_busy=False

    def __enter__(self):
        require(not self._active and not hasattr(self.g,'_lgcs_observer_active'), 'observer exclusive lifecycle')
        require(not self.calls and not self.fps and self.pool is None,'single-use observer instance')
        require(not self.g.training and self.g.k==16,'eval K16 grouper')
        self._had_graph='get_graph_feature' in self.g.__dict__
        self._had_fps='fps_downsample' in self.g.__dict__
        self._saved_graph=self.g.__dict__.get('get_graph_feature')
        self._saved_fps=self.g.__dict__.get('fps_downsample')
        self.original_graph=self.g.get_graph_feature
        self.original_fps=self.g.fps_downsample
        require(type(self.g).__name__=='DGCNN_Grouper' and self.original_graph.__func__.__qualname__=='DGCNN_Grouper.get_graph_feature','exact original grouper method')
        require(hashlib.sha256(Path(self.original_graph.__func__.__code__.co_filename).read_bytes()).hexdigest()=='1f3eb07ad0c3e2f78756682dcb273d745939dc7efda5563c6528915d6d89a1d4','frozen grouper source bytes')
        self.before=state_hashes(self.g)
        self.cpu_rng=torch.random.get_rng_state().clone()
        self.g._lgcs_observer_active=True; self._active=True
        try:
            def graph(_g,coor_q,x_q,coor_k,x_k):
                require(not self._graph_busy and len(self.calls)<4, 'bounded four graph calls')
                require(not torch.is_grad_enabled(),'observer no_grad only')
                self._graph_busy=True
                env=self.original_graph.__func__.__globals__
                native=env['knn_point']; captured=[]
                def knn(*args,**kwargs):
                    idx=native(*args,**kwargs)
                    captured.append(idx.detach().clone())
                    return idx
                env['knn_point']=knn
                try:
                    result=self.original_graph(coor_q,x_q,coor_k,x_k)
                finally:
                    env['knn_point']=native; self._graph_busy=False
                require(len(captured)==1,'one actual KNN per graph call')
                idx=captured[0]; n=len(self.calls)
                expected=[(self.expected_n,self.expected_n),(self.centers[0],self.expected_n),(self.centers[0],self.centers[0]),(self.centers[1],self.centers[0])][n]
                require(coor_q.shape[0]==1 and (coor_q.shape[-1],coor_k.shape[-1])==expected and idx.shape==(1,expected[0],16),'native call shape/order')
                require(idx.dtype==torch.int64 and bool(((idx>=0)&(idx<expected[1])).all()),'actual donor indices')
                if n==0:
                    require(torch.equal(coor_q,coor_k),'first graph self coordinates')
                    qrows=torch.arange(self.expected_n,device=idx.device)
                    krows=qrows
                elif n==1:
                    require(len(self.fps)==1,'first FPS before second graph')
                    qrows=self.fps[0]['original_rows']; krows=torch.arange(self.expected_n,device=idx.device)
                elif n==2:
                    qrows=krows=self.fps[0]['original_rows']
                else:
                    require(len(self.fps)==2,'second FPS before fourth graph')
                    qrows=self.fps[1]['original_rows']; krows=self.fps[0]['original_rows']
                record=dict(call=n+1,center_input_rows=qrows.detach().cpu(),donor_input_rows=krows[idx[0]].detach().cpu(),indices=idx.detach().cpu(),center_xyz_sha256=tensor_sha(coor_q),donor_xyz_sha256=tensor_sha(coor_k),edge_features_sha256=tensor_sha(result))
                if n==0:
                    record.update(center_xyz=coor_q.detach().cpu().clone(),donor_xyz=coor_k.detach().cpu().clone())
                self.calls.append(record)
                return result
            def fps(_g,coor,x,num_group):
                require(len(self.fps)<2,'bounded two FPS calls')
                env=self.original_fps.__globals__; provider=env['pointnet2_utils']
                native=provider.furthest_point_sample; captured=[]
                def capture(*args,**kwargs):
                    idx=native(*args,**kwargs); captured.append(idx.detach().clone()); return idx
                provider.furthest_point_sample=capture
                try:
                    result=self.original_fps(coor,x,num_group)
                finally:
                    provider.furthest_point_sample=native
                require(len(captured)==1,'one actual FPS call')
                idx=captured[0]
                require(idx.shape==(1,num_group) and num_group==self.centers[len(self.fps)],'FPS shape/order')
                require(bool(((idx>=0)&(idx<coor.shape[-1])).all()),'FPS bounds')
                parent=torch.arange(self.expected_n,device=idx.device) if not self.fps else self.fps[0]['original_rows']
                original=parent[idx[0].long()]
                require(torch.equal(result[0],coor.gather(2,idx.long()[:,None,:].expand(-1,3,-1))),'actual FPS coordinate gather')
                if not self.fps:
                    require(self.pool is not None and tensor_sha(x)==self.pool['pooled_sha256'],'actual first max consumer identity')
                self.fps.append(dict(indices=idx.detach().cpu(),original_rows=original.detach().clone()))
                return result
            self.g.get_graph_feature=MethodType(graph,self.g)
            self.g.fps_downsample=MethodType(fps,self.g)
            self.normalization={}
            def record_norm(name):
                def hook(module,args,output):
                    require(name not in self.normalization,'single first-layer normalization call')
                    self.normalization[name]=dict(input_shape=list(args[0].shape),output_shape=list(output.shape),input_sha256=tensor_sha(args[0]),output_sha256=tensor_sha(output))
                    if name=='groupnorm':
                        require(module.num_groups==4 and module.num_channels==32,'frozen GroupNorm contract')
                return hook
            self.handles.append(self.g.layer1[0].register_forward_hook(record_norm('conv')))
            self.handles.append(self.g.layer1[1].register_forward_hook(record_norm('groupnorm')))
            def prepool(_module,args,output):
                require(self.pool is None and len(self.calls)==1,'one first prepool hook')
                self.pool=max_summary(output)
                chosen=sorted(range(self.expected_n),key=lambda row:(hashlib.sha256((self.case_id+'|'+str(row)).encode()).hexdigest(),row))[:128]
                self.pool['sample_center_rows']=torch.tensor(chosen,dtype=torch.int64)
                self.pool['sample_z']=output.detach().cpu()[:,:,chosen,:].clone()
            self.handles.append(self.g.layer1.register_forward_hook(prepool))
            return self
        except BaseException:
            self.close()
            raise

    def close(self):
        for handle in self.handles: handle.remove()
        self.handles=[]
        if self._active:
            for name,had,saved in [('get_graph_feature',self._had_graph,self._saved_graph),('fps_downsample',self._had_fps,self._saved_fps)]:
                if had: setattr(self.g,name,saved)
                else: delattr(self.g,name)
            delattr(self.g,'_lgcs_observer_active')
            self._active=False

    def __exit__(self,exc_type,exc,tb):
        self.close()
        require(self.before==state_hashes(self.g),'observer state unchanged')
        require(torch.equal(self.cpu_rng,torch.random.get_rng_state()),'observer CPU RNG unchanged')
        if exc_type is None:
            require(len(self.calls)==4 and len(self.fps)==2 and self.pool is not None and len(self.normalization)==2,'complete grouper trace')
        return False

class NativeModelObserver:
    """OASG+LQI eval observer; records only native tensors, zero extra calls.

    Grouped source/weights and actual CUDA providers must be bound by the future
    short entry before use. Context is single-threaded and supports one forward.
    """
    def __init__(self,model,case_id,expected_n=8192,centers=(512,256),queries=256):
        self.model=model; self.case_id=case_id; self.queries=queries
        self.local=NativeGrouperObserver(model.base_model.grouper,case_id,expected_n,centers)
        self.handles=[]; self.records={}; self.max_bytes=256*1024**2

    def put(self,key,value):
        require(key not in self.records,'one actual '+key+' capture')
        require(isinstance(value,torch.Tensor) and bool(torch.isfinite(value).all()),'finite '+key)
        self.records[key]=value.detach().cpu().clone()

    def __enter__(self):
        require(not self.model.training and not torch.is_grad_enabled(),'Native eval/no_grad only')
        self.before=state_hashes(self.model); self.rng_before=rng_hashes()
        try:
            self.local.__enter__()
            def head(module,args,output):
                require(len(args)==3 and isinstance(output,tuple) and len(output)==2,'actual OASG head contract')
                self.put('first_coarse',output[0]); self.put('Memory_F',args[1]); self.put('Memory_S',args[2])
            def decoder(module,args,kwargs):
                require(not args and all(k in kwargs for k in ('q','v','q_pos','v_pos')),'actual LQI decoder kwargs')
                self.put('decoder_Q',kwargs['q_pos'])
                require(tensor_sha(kwargs['v'])==tensor_sha(self.records['Memory_F']),'coarse and decoder actual Memory F identity')
                require(tensor_sha(kwargs['v_pos'])==tensor_sha(self.records['Memory_S']),'coarse and decoder actual Memory S identity')
            def native(module,args,output):
                require(len(args)==1 and isinstance(output,tuple) and len(output)==2,'Native (Q,P) output only')
                self.put('input_xyz',args[0]); self.put('Q',output[0]); self.put('P',output[1])
            self.handles.append(self.model.base_model.coarse_pred.register_forward_hook(head))
            self.handles.append(self.model.base_model.decoder.register_forward_pre_hook(decoder,with_kwargs=True))
            self.handles.append(self.model.register_forward_hook(native))
            return self
        except BaseException:
            self.close(); raise

    def close(self):
        for h in self.handles: h.remove()
        self.handles=[]
        self.local.close()

    def __exit__(self,exc_type,exc,tb):
        self.close()
        require(self.before==state_hashes(self.model),'all model state unchanged')
        require(self.rng_before==rng_hashes(),'all model RNG unchanged')
        if exc_type is None:
            require(len(self.local.calls)==4 and len(self.local.fps)==2 and self.local.pool is not None,'complete local trace')
            require(set(self.records)=={'first_coarse','Memory_F','Memory_S','decoder_Q','input_xyz','Q','P'},'complete Native outputs')
            require(self.records['Q'].shape==(1,self.queries,3) and self.records['P'].shape==(1,self.local.expected_n,3),'actual Q/P shapes')
            require(tensor_sha(self.records['Memory_S'].transpose(1,2))==self.local.calls[-1]['center_xyz_sha256'],'final FPS to Memory S ordered identity')
            def size(x):
                if isinstance(x,torch.Tensor): return x.numel()*x.element_size()
                if isinstance(x,dict): return sum(size(v) for v in x.values())
                if isinstance(x,(list,tuple)): return sum(size(v) for v in x)
                return 0
            self.trace_tensor_bytes=size(self.records)+size(self.local.calls)+size(self.local.fps)+size(self.local.pool)
            require(self.trace_tensor_bytes<=self.max_bytes,'bounded trace tensors')
            self.state_unchanged=True; self.RNG_unchanged=True
        return False

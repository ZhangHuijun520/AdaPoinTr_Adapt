"""SSM-A3 P0A D-only zero-update CUDA structure qualification."""

from contextlib import ExitStack
import hashlib
import importlib
import json
import os
from pathlib import Path
import runpy
import shutil
import socket
import subprocess
import sys
from unittest.mock import patch

HOME = Path('/home/jovyan')
STAGE = HOME/'pv_ssm_a3_p0a_inputs_v1'
OUT = HOME/'pv_ssm_a3_p0a_results_v1'
BUILD = HOME/'pv_ra_3dmc_a2_extensions_1l68oj_v1'
PREFIX = Path('/opt/conda/envs/adapointr-mamba')
REQUEST = 'SSM_A3_P0A_CUDA_request_v1.json'
SCOPE = dict(forward=51, post_fps=50, warmup=0, loss=0, backward=0, updates=0, retry=False)
LENGTHS = [n for n in range(128,256,16) for _ in range(6)]+[256]*36


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(4194304),b''):
            h.update(block)
    return h.hexdigest()


def exact(pin):
    p=Path(pin['path'])
    need(p.is_file() and p.resolve()==p and ('bytes' not in pin or p.stat().st_size==pin['bytes'])
         and sha(p)==pin['sha256'], 'file: '+str(p))
    return p


def write_json(p, data):
    with p.open('x') as f:
        json.dump(data,f,indent=2,sort_keys=True,allow_nan=False)


def validate(q):
    need(q['schema']=='SSM_A3_P0A_CUDA_V1' and q['scope']==SCOPE,'scope')
    need(q['status']=='AWAITING_EXPLICIT_EXECUTION_AUTHORIZATION' and q['readiness_receipt'],'readiness')
    need(Path(q['stage'])==STAGE and Path(q['output'])==OUT and q['wall_s']==3000,'paths/budget')
    need(q['mixer_lengths']==LENGTHS and q['seed']==2026120801,'shape/seed')
    need(q['configuration']=='author/cfgs/PCN_models/AnchorFormer.yaml' and q['weights']=='seeded_random','configuration')
    need(set(q['modules'])=={'pointnet2','knn','chamfer','mst','scan','conv','mamba_python'},'module set')
    need(len(q['schedule'])==51 and set(q['inputs'])=={x['input'] for x in q['schedule']},'explicit schedule')
    need(sum(q['inputs'][r['input']]['shape'][1]==8192 for r in q['schedule'])==50,'D8 count')
    for pin in q['inputs'].values():
        b,n,c=pin['shape']
        p=Path(pin['path'])
        need(p.parent==STAGE/'d_only' and p.suffix=='.f32' and (b,n,c) in {(1,2048,3),(1,8192,3),(8,8192,3)}
            and pin['bytes']==b*n*c*4,'D-only whitelist')


def preflight(q):
    need(socket.gethostname()==q['host'] and os.getuid()==1000 and HOME.stat().st_dev==q['mount_dev'],'host')
    need(STAGE.resolve()==STAGE and not os.path.lexists(OUT),'target')
    need(Path(sys.executable).resolve()==exact(q['interpreter']),'interpreter')
    need(exact(q['entry'])==Path(__file__).resolve(),'entry')
    for pin in [*q['inputs'].values(),q['readiness_receipt'],q['abi_completion'],q['resolver'],*q['sources'].values(),*q['modules'].values(),*q['support'].values()]:
        exact(pin)
    def smi(k):
        return subprocess.check_output(['/usr/bin/nvidia-smi','--query-'+k,'--format=csv,noheader,nounits'],text=True,timeout=10).strip()
    g=smi('gpu=uuid,compute_cap,driver_version,memory.free').split(', ')
    need(g[:3]==q['gpu'] and int(g[3])>=20480 and not smi('compute-apps=pid'),'device')
    cg=Path('/sys/fs/cgroup/memory')
    ram=int((cg/'memory.limit_in_bytes').read_text())-int((cg/'memory.usage_in_bytes').read_text())
    disk=shutil.disk_usage(HOME).free
    need(ram>=12<<30 and disk>=4<<30,'resources')
    return dict(gpu=g,ram=ram,disk=disk)


def tensor_sha(x):
    return hashlib.sha256(x.detach().cpu().contiguous().numpy().tobytes()).hexdigest()


def state_sha(model):
    hash_=hashlib.sha256()
    for n,t in model.state_dict().items():
        hash_.update(json.dumps([n,str(t.dtype),list(t.shape),tensor_sha(t)]).encode())
    return hash_.hexdigest()


def child(q):
    author=STAGE/'author'
    sys.path[:0]=[str(author),str(BUILD/'author'),str(BUILD/'lib'),str(BUILD/'knn'),
                  q['pointnet_root'],str(PREFIX/'lib/python3.10/site-packages')]
    import numpy as np
    import torch
    import torch.utils.cpp_extension as ext
    import yaml
    from easydict import EasyDict
    need(str(torch.__version__)=='2.4.1+cu118' and torch.version.cuda=='11.8'
         and not torch.compiled_with_cxx11_abi(),'ABI')
    need(torch.cuda.device_count()==1 and torch.cuda.get_device_capability()==(8,9),'CUDA device')
    torch.set_num_threads(2)
    torch.manual_seed(q['seed'])
    torch.cuda.manual_seed_all(q['seed'])
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cudnn.benchmark=False
    resolver=runpy.run_path(str(exact(q['resolver'])))['import_prebuilt']
    calls=[]
    with patch.object(ext,'load',resolver(q['modules']['knn'],BUILD/'knn/knn_cuda',calls)):
        import models
        from pointnet2_ops import pointnet2_utils
        from knn_cuda import _knn
        from mamba_ssm.modules.mamba_simple import Mamba
    loaded={'knn':_knn,'pointnet2':importlib.import_module('pointnet2_ops._ext'),
         'chamfer':importlib.import_module('chamfer'),'mst':importlib.import_module('expansion_penalty'),
         'scan':importlib.import_module('selective_scan_cuda'),'conv':importlib.import_module('causal_conv1d_cuda'),
         'mamba_python':importlib.import_module(Mamba.__module__)}
    need(calls==[q['modules']['knn']['path']],'KNN load count')
    need(Path(models.__file__).resolve()==author/'models/__init__.py','registered author module')
    for relative in q['sources']:
        if relative.endswith('.py'):
            name=relative.removeprefix('author/').removesuffix('.py').replace('/','.')
            if name.endswith('.__init__'):
                name=name.removesuffix('.__init__')
            mod=importlib.import_module(name)
            need(Path(mod.__file__).resolve()==STAGE/relative,'author module origin '+name)
    modules={}
    for k,mod in loaded.items():
        p=Path(mod.__file__).resolve()
        need(p==exact(q['modules'][k]),'loaded path '+k)
        modules[k]=dict(path=str(p),sha256=sha(p))
    yml=yaml.safe_load((STAGE/q['configuration']).read_text())['model']
    need([yml[k] for k in ('NAME','num_pred','num_query','num_encoder_blk','num_decoder_blk','trans_dim')]
         ==['AnchorFormer',16384,256,8,6,384],'native config')
    model=models.build_model_from_cfg(EasyDict(yml)).cuda().eval().requires_grad_(False)
    need(not model.include_input and model.fold_step==8,'native dense route')

    import resource
    from collections import defaultdict
    edge=importlib.import_module('models.EdgeConv')
    native_fps=pointnet2_utils.furthest_point_sample
    native_knn=edge.knn
    counters=dict(forward=0, post_fps=0, updates=0)
    reference={}
    records=[]
    before=dict(model=state_sha(model),cpu=tensor_sha(torch.get_rng_state()),cuda=tensor_sha(torch.cuda.get_rng_state()),
                grid=tensor_sha(model.upsample_net.folding_seed))
    torch.cuda.reset_peak_memory_stats()
    for step in q['schedule']:
        ident=step['input']
        pin=q['inputs'][ident]
        b,n=pin['shape'][:2]
        x=torch.from_numpy(np.fromfile(exact(pin),dtype='<f4').reshape(b,n,3)).cuda().contiguous()
        need(tensor_sha(x)==pin['sha256'],'loaded D-only bytes')
        fps=[]; kc=[]; shapes=[]; cap={}; growth=[]
        def observe_knn(k,query):
            if not kc:
                need(torch.equal(k,x.transpose(1,2)) and torch.equal(query,x.transpose(1,2)),'first KNN input')
            kc.append([list(k.shape),list(query.shape)])
            return native_knn(k,query)
        def observe_fps(p,count):
            idx=native_fps(p,count)
            fps.append((p.detach(),idx.detach(),count))
            return idx
        def observe_module(name):
            def hook(_m,args):
                shapes.append((name,list(args[0].shape)))
            return hook
        def group_hook(_m,_args,out):
            cap['s128']=out[0].transpose(1,2).detach()
        def parent_hook(_m,_args,out):
            cap['parent']=out[1].detach()
        def encoder_hook(_m,_args,out):
            growth.append(out[1].detach())
        def spread_hook(_m,_args,out):
            cap['learned_offsets']=out.reshape(b,128,3).detach()
        def offsets_hook(_m,_args,out):
            cap['offsets']=out.detach()
        i=counters['forward']
        with (OUT/'attempts.jsonl').open('a') as log:
            log.write(json.dumps(dict(index=i,input=ident))+'\n')
        counters['forward']+=1
        with ExitStack() as stack:
            stack.enter_context(patch.object(edge,'knn',observe_knn))
            stack.enter_context(patch.object(pointnet2_utils,'furthest_point_sample',observe_fps))
            for m,hook in ((model.base_model.grouper,group_hook),(model.base_model,parent_hook),(model.upsample_net,offsets_hook)):
                stack.callback(m.register_forward_hook(hook).remove)
            for block in model.base_model.encoder:
                stack.callback(block.register_forward_hook(encoder_hook).remove)
            stack.callback(model.base_model.coarse_pred.register_forward_hook(spread_hook).remove)
            for name,m in model.named_modules():
                if isinstance(m,Mamba):stack.callback(m.register_forward_pre_hook(observe_module(name)).remove)
            with torch.inference_mode():
                q512,p16=model(x)
                if n==8192:
                    idx8=native_fps(p16.contiguous(),8192)
                    counters['post_fps']+=1
            torch.cuda.synchronize()
        need(len(kc)==4 and len(shapes)==84 and len({name for name,_ in shapes})==84
             and [s for _,s in shapes]==[[b,length,384] for length in LENGTHS],'mixer/KNN schedule')
        need([(p.shape[1],c) for p,_,c in fps]==[(n,512),(512,128),(n,256)],'native FPS schedule')
        def gather(p,idx,count):
            need(tuple(idx.shape)==(b,count) and bool(((idx>=0)&(idx<p.shape[1])).all())
                and all(torch.unique(row).numel()==count for row in idx),'unique legal FPS IDs')
            return p.gather(1,idx.long().unsqueeze(-1).expand(-1,-1,3))
        i512,i128,tail=(rec[1] for rec in fps)
        first=gather(x,i512,512)
        need(torch.equal(fps[0][0],x) and torch.equal(fps[1][0],first) and torch.equal(fps[2][0],x),'FPS physical input')
        parent,offset=cap['parent'],cap['offsets']
        need(tuple(parent.shape)==(b,256,3) and tuple(offset.shape)==(b*256,3,64)
            and tuple(p16.shape)==(b,16384,3),'native shapes')
        need(torch.equal(gather(first,i128,128),cap['s128']) and torch.equal(parent[:,:128],cap['s128']),'observed parents')
        need([list(g.shape) for g in growth]==[[b,128+16*k,3] for k in range(1,9)],'HyperPoint growth')
        for prev,g in zip([cap['s128'],*growth[:-1]],growth):
            need(torch.equal(g[:,:prev.shape[1]],prev),'HyperPoint append identity')
        need(torch.equal(parent[:,128:],growth[-1][:,128:]+cap['learned_offsets']),'generated parents')
        cap['learned_anchors']=growth[-1][:,128:]
        need(torch.equal(q512,torch.cat((parent,gather(x,tail,256)),1))
            and torch.equal(p16,(parent.unsqueeze(-1)+offset.reshape(b,256,3,64)).transpose(2,3).reshape(b,16384,3)),'native lineage')
        arrays=dict(i512=i512,i128=i128,tail256=tail,**cap,q512=q512,p16=p16)
        if n==8192:
            arrays.update(idx8=idx8,q128=parent[:,128:],p8=gather(p16,idx8,8192))
        hashes={}
        for name,value in arrays.items():
            need(bool(torch.isfinite(value).all()),'nonfinite '+name)
            hashes[name]=tensor_sha(value)
            with (OUT/f'{i:02d}_{name}.npy').open('xb') as f:np.save(f,value.detach().cpu().numpy(),allow_pickle=False)
        if ident in reference:
            need(hashes['idx8']==reference[ident]['idx8'],'FPS repeat index')
            need(hashes==reference[ident],'same-input tensor repeat')
        reference[ident]=hashes
        peak=[torch.cuda.max_memory_allocated(),torch.cuda.max_memory_reserved()]
        need(peak[1]<=q['max_reserved_bytes'] and torch.cuda.mem_get_info()[0]>=2<<30
             and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<=8<<30,'resource guard')
        row=dict(index=i,input=ident,fold=step['fold'],shape=pin['shape'],hashes=hashes,mamba=shapes,knn=kc,peak=peak)
        records.append(row)
        with (OUT/'done.jsonl').open('a') as log:log.write(json.dumps(row,allow_nan=False)+'\n')
    after=dict(model=state_sha(model),cpu=tensor_sha(torch.get_rng_state()),cuda=tensor_sha(torch.cuda.get_rng_state()),
               grid=tensor_sha(model.upsample_net.folding_seed))
    need(before==after and all(t.grad is None for t in model.parameters()),'persistent state')
    need(counters==dict(forward=51,post_fps=50,updates=0),'final counts')
    write_json(OUT/'observations.json',dict(counters=counters,records=len(records),modules=modules,before=before,after=after))


def main():
    need(len(sys.argv) in (3,4),'CLI')
    path=Path(sys.argv[1]);h=sys.argv[2]
    need(path==STAGE/REQUEST and path.resolve()==path and sha(path)==h,'request')
    q=json.loads(path.read_bytes());validate(q)
    if len(sys.argv)==4:
        need(sys.argv[3]=='child' and os.environ.pop('A2_NATIVE_PARENT','')==str(os.getppid()),'child')
        child(q)
        return
    pre=preflight(q)
    os.umask(0o077);OUT.mkdir(mode=0o700)
    tmp=OUT/'scratch';tmp.mkdir()
    cuda='/usr/local/cuda-11.8'
    env=dict(A2_NATIVE_PARENT=str(os.getpid()),PATH=f'{PREFIX}/bin:{cuda}/bin:/usr/bin:/bin',
       LD_LIBRARY_PATH=f'{PREFIX}/lib/python3.10/site-packages/torch/lib:{cuda}/lib64:{PREFIX}/lib',
       CUDA_VISIBLE_DEVICES=q['gpu'][0],HOME=str(tmp),TMPDIR=str(tmp),XDG_CACHE_HOME=str(tmp),
       CUDA_CACHE_DISABLE='1',MPLCONFIGDIR=str(tmp),MPLBACKEND='Agg')
    with (OUT/'stdout.log').open('xb') as out,(OUT/'stderr.log').open('xb') as err:
        subprocess.run([sys.executable,'-I','-S','-B',__file__,str(path),h,'child'],env=env,stdout=out,stderr=err,
                       timeout=q['wall_s'],check=True)
    obs=json.loads((OUT/'observations.json').read_bytes())
    need(obs['records']==51 and obs['counters']==dict(forward=51,post_fps=50,updates=0),'completion counts')
    write_json(OUT/'completion.json',dict(request=h,result='PASS',scope=SCOPE,preflight=pre,
        files={p.name:sha(p) for p in OUT.iterdir() if p.is_file()}))


if __name__=='__main__':main()

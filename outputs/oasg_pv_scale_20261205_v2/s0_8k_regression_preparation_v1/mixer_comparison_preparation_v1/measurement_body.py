"""8K resource measurement body, grafted on the audited S0 constructor."""
def run(q, prev, history, old, legacy, digest):
    from contextlib import ExitStack

    OUT.mkdir(mode=0o700)
    state={"request_sha256":digest,"status":"INCOMPLETE","error":None,"rows":[],"arms":{}}
    try:
        for name in ("cache","tmp","mplconfig","triton","hf"):
            (OUT/name).mkdir()
        os.environ.update(CUDA_VISIBLE_DEVICES=q["gpu_uuid"], CUBLAS_WORKSPACE_CONFIG=":4096:8",
                          CUDA_CACHE_DISABLE="1", TMPDIR=str(OUT/"tmp"), XDG_CACHE_HOME=str(OUT/"cache"),
                          MPLCONFIGDIR=str(OUT/"mplconfig"), TRITON_CACHE_DIR=str(OUT/"triton"),
                          HF_HOME=str(OUT/"hf"), MPLBACKEND="Agg", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                          OMP_NUM_THREADS="2", MKL_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2")
        allowed={Path(r["path"]) for r in prev["training"].values()} | {Path(old["checkpoints"]["A"]["path"])}
        allowed.update(Path(r["path"]) for r in replay_rows(q))
        legacy.enforce_file_scope(allowed)
        sys.path.insert(0,old["site_packages"])
        support=legacy.load_module("mix_historical_support",old["p2_support"]["path"])
        native=legacy.load_module("mix_historical_native",old["worker"]["path"])
        torch,np,helper,build=native.prepare_models(old,support)
        from attention_8k import attention_arm, common_digest, mixers
        from s0_native_observer_v1 import load_final_state

        def array(row,key,identity):
            with np.load(row["path"],allow_pickle=False) as f:
                v=np.ascontiguousarray(f[key])
            if v.shape!=(8192,3) or v.dtype!=np.float32 or not np.isfinite(v).all() or hashlib.sha256(v.tobytes()).hexdigest()!=row[identity]:
                raise ValueError("fixed batch array identity")
            return v

        def contract(model,arm,x):
            blocks=mixers(model)
            calls=[[] for _ in blocks]
            with ExitStack() as stack,torch.inference_mode():
                for i,m in enumerate(blocks):
                    stack.callback(m.register_forward_pre_hook(lambda m,a,i=i:calls[i].append(a[0].shape[1])).remove)
                coarse,dense=model(x)
            expected=[[256]*(2 if arm=="M" else 1) for _ in range(6)]
            expected.extend(v for _ in range(8) for v in ([[256]*(2 if arm=="M" else 1),[512]]))
            if calls!=expected or coarse.shape!=(1,256,3) or dense.shape!=(1,8192,3) or not torch.isfinite(dense).all():
                raise RuntimeError("real topology or mixer call contract differs")
            return [v for seq in calls for v in seq]

        def measure(fn,warm,count,arm,phase,session):
            for i in range(warm+count):
                torch.cuda.synchronize()
                torch.cuda.reset_peak_memory_stats()
                start=time.perf_counter()
                fn()
                torch.cuda.synchronize()
                ms=(time.perf_counter()-start)*1000
                allocated=torch.cuda.max_memory_allocated()//2**20
                reserved=torch.cuda.max_memory_reserved()//2**20
                if reserved>LIMITS["reserved_mib"]:
                    raise RuntimeError("GPU memory ceiling")
                state["rows"].append(dict(arm=arm,phase=phase,session=session,iter=i,measured=i>=warm,
                                          host_sync_ms=ms,allocated_mib=allocated,reserved_mib=reserved))

        xcases=[torch.from_numpy(array(r,"partial","partial_sha256")).unsqueeze(0) for r in replay_rows(q)]
        bx=torch.from_numpy(np.stack([array(r,"partial","partial_sha256") for r in prev["training"].values()]))
        by=torch.from_numpy(np.stack([array(r,"implant","target_sha256") for r in prev["training"].values()]))
        shared={}
        for phase,ns,warm,count in SCHEDULE:
            for i in range(ns):
                for arm in ("MT" if i%2==0 else "TM"):
                    with helper.rng_preserved(torch,np,cuda=True):
                        model,construction=build("A")
                        legacy.need(construction==history["construction"],"historical constructor identity")
                        helper.validate_model(model)
                        load_final_state(model,old["checkpoints"]["A"]["path"])
                        legacy.need(helper.state_sha(model)==history["state_before"],"historical checkpoint state")
                        shared[arm]=attention_arm(model) if arm=="T" else common_digest(model)
                        if len(shared)==2:
                            legacy.need(shared["M"]==shared["T"],"shared arm identity")
                        model.eval().cuda()
                        x=xcases[i].cuda()
                        before=helper.state_sha(model)
                        if arm not in state["arms"]:
                            schedule=contract(model,arm,x)
                            profile={}
                            if arm=="T":
                                with torch.inference_mode(),torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU]) as prof:
                                    model(x)
                                profile={"aten_ops":sorted(k.key for k in prof.key_averages()
                                                           if "scaled_dot_product" in k.key)}
                            state["arms"][arm]=dict(shared_state=shared[arm],total_parameters=sum(p.numel() for p in model.parameters()),
                                                    mixer_parameters=sum(p.numel() for m in mixers(model) for p in m.parameters()),
                                                    mixer_call_lengths=schedule,dispatch_separate_profile=profile)
                        if phase=="F_B":
                            tx,ty=bx.cuda(),by.cuda()
                            named=tuple(p for p in model.parameters() if p.requires_grad)
                            used=set()
                            evidence={}
                            with helper.no_update(torch,model,evidence):
                                def step():
                                    ret=model(tx,epoch=0)
                                    a,b=model.get_loss(ret,ty,0,partial=tx)
                                    grads=torch.autograd.grad(a+b,named,allow_unused=True)
                                    used.update(i for i,g in enumerate(grads) if g is not None)
                                measure(step,warm,count,arm,phase,i)
                            active=sum(named[i].numel() for i in used)
                            state["arms"][arm].setdefault("active_parameters",active)
                            legacy.need(state["arms"][arm]["active_parameters"]==active,"active parameter count drift")
                            del tx,ty,named
                        else:
                            m=mixers(model)
                            lengths=[256]*6+[v for _ in range(8) for v in (256,512)]
                            gen=torch.Generator().manual_seed(2026120511+i)
                            tokens={k:torch.randn(1,k,384,generator=gen).cuda() for k in (256,512)} if phase=="MIX" else {}
                            def scan():
                                for block,k in zip(m,lengths):
                                    z=tokens[k]
                                    result=block(z)
                                    if arm=="M" and k==256:
                                        result=(result+block(z.flip(1).contiguous()).flip(1))*.5
                            with torch.inference_mode():
                                measure(scan if phase=="MIX" else lambda:model(x),warm,count,arm,phase,i)
                            del m,tokens
                        legacy.need(helper.state_sha(model)==before and all(p.grad is None for p in model.parameters()),"persistent state or gradient changed")
                        del model,x
                        torch.cuda.empty_cache()
        assert len(state["rows"])==2*sum(n*(w+k) for _,n,w,k in SCHEDULE)
        state["optimizer_steps"]=0
        state["status"]="COMPLETE_PENDING_READONLY_AUDIT"
    except BaseException as exc:
        state["error"]=f"{type(exc).__name__}: {exc}"
        raise
    finally:
        legacy.save(OUT/"completion.json",state)

"""Fixed paired inference measurements for the T=512 preparation."""
def run(q, prev, history, old, legacy, digest):
    from contextlib import ExitStack

    OUT.mkdir(mode=0o700)
    record = {"request_sha256":digest,"status":"INCOMPLETE","rows":[],"topology":[],"error":None}
    try:
        for name in ("cache","tmp","mplconfig","triton","hf"):
            (OUT/name).mkdir()
        os.environ.update(CUDA_VISIBLE_DEVICES=q["gpu_uuid"],CUBLAS_WORKSPACE_CONFIG=":4096:8",
                          CUDA_CACHE_DISABLE="1",TMPDIR=str(OUT/"tmp"),XDG_CACHE_HOME=str(OUT/"cache"),
                          MPLCONFIGDIR=str(OUT/"mplconfig"),TRITON_CACHE_DIR=str(OUT/"triton"),
                          HF_HOME=str(OUT/"hf"),MPLBACKEND="Agg",HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",
                          OMP_NUM_THREADS="2",MKL_NUM_THREADS="2",OPENBLAS_NUM_THREADS="2")
        allowed={Path(row["path"]) for row in replay_rows(q)}
        allowed.add(Path(old["checkpoints"]["A"]["path"]))
        legacy.enforce_file_scope(allowed)
        sys.path.insert(0,old["site_packages"])
        support=legacy.load_module("scale_historical_support",old["p2_support"]["path"])
        native=legacy.load_module("scale_historical_native",old["worker"]["path"])
        torch,np,helper,build=native.prepare_models(old,support)
        from attention_scaled import attention_arm, common_digest, mixers
        from token_scale import scale_eval_512
        from s0_native_observer_v1 import load_final_state

        inputs={}
        for item in replay_rows(q):
            with np.load(item["path"],allow_pickle=False) as f:
                coordinates=np.ascontiguousarray(f["partial"])
            if (coordinates.shape!=(item["rows"],3) or coordinates.dtype!=np.float32
                    or not np.isfinite(coordinates).all()
                    or hashlib.sha256(coordinates.tobytes()).hexdigest()!=item["partial_sha256"]):
                raise ValueError("frozen input row contract")
            inputs[item["case"],item["rows"]]=torch.from_numpy(coordinates).unsqueeze(0)

        def topology(model,x,t,arm):
            blocks=mixers(model)
            calls=[[] for _ in blocks]
            base=model.base_model
            provider=base.grouper.fps_downsample.__globals__["pointnet2_utils"]
            before_fps=provider.furthest_point_sample
            fps=[]
            observed={}

            def sampled(coords,count,*args,**kwargs):
                inds=before_fps(coords,count,*args,**kwargs)
                fps.append([coords.shape[1],count])
                return inds

            def capture(label):
                def hook(_m,_a,v):
                    if label in observed:
                        raise ValueError("duplicate topology observation")
                    observed[label]=v
                return hook

            with ExitStack() as stack:
                from unittest.mock import patch
                stack.enter_context(patch.object(provider,"furthest_point_sample",sampled))
                stack.callback(base.coarse_pred.register_forward_hook(capture("head")).remove)
                stack.callback(model.decode_head.register_forward_hook(capture("fc")).remove)
                for i,m in enumerate(blocks):
                    stack.callback(m.register_forward_pre_hook(lambda m,a,i=i:calls[i].append(a[0].shape[1])).remove)
                coarse,dense=model(x)
            expected=[[t]*(2 if arm=="M" else 1) for _ in range(6)]
            expected.extend(v for _ in range(8) for v in ([[t]*(2 if arm=="M" else 1),[2*t]]))
            if (fps!=[[x.shape[1],2*t],[2*t,t],[x.shape[1],t//2]] or calls!=expected
                    or coarse.shape!=(1,t,3) or dense.shape!=(1,t*32,3)
                    or not torch.equal(observed["head"][0],coarse)
                    or not torch.equal((observed["fc"]+coarse[:,:,None,:]).reshape(1,t*32,3),dense)
                    or not torch.isfinite(dense).all()):
                raise RuntimeError("real FPS, query, mixer or parent-major FC contract differs")
            return dict(fps=fps,mixer_call_lengths=[v for a in calls for v in a],dense_rows=dense.shape[1])

        def measure(fn,metadata):
            for step in range(50):
                torch.cuda.synchronize()
                torch.cuda.reset_peak_memory_stats()
                start=time.perf_counter()
                fn()
                torch.cuda.synchronize()
                elapsed=(time.perf_counter()-start)*1000
                allocated=int(torch.cuda.max_memory_allocated())
                reserved=int(torch.cuda.max_memory_reserved())
                if reserved>LIMITS["reserved_mib"]*2**20:
                    raise RuntimeError("GPU ceiling crossed")
                record["rows"].append(dict(**metadata,iteration=step,measured=step>=20,host_sync_ms=elapsed,
                                           peak_allocated_bytes=allocated,peak_reserved_bytes=reserved))

        from itertools import product
        for task,(i,cid) in product(SCHEDULE,enumerate(q["cases"])):
            phase,n,t=task
            shared={}
            for arm in ("MT" if i%2==0 else "TM"):
                with helper.rng_preserved(torch,np,cuda=True):
                    model,construction=build("A")
                    legacy.need(construction==history["construction"],"historical constructor identity")
                    helper.validate_model(model)
                    load_final_state(model,old["checkpoints"]["A"]["path"])
                    legacy.need(helper.state_sha(model)==history["state_before"],"historical checkpoint state")
                    model.eval()
                    if t==512:
                        before_resize=helper.state_sha(model)
                        scale_eval_512(model)
                        legacy.need(helper.state_sha(model)==before_resize,"resize altered tensors")
                    shared[arm]=attention_arm(model) if arm=="T" else common_digest(model)
                    if len(shared)==2:
                        legacy.need(shared["M"]==shared["T"],"shared arm tensors differ")
                    model.cuda()
                    initial=helper.state_sha(model)
                    metadata=dict(arm=arm,phase=phase,input_rows=n,tokens=t,session=i,case=cid)
                    with torch.inference_mode():
                        if phase=="NET":
                            x=inputs[cid,n].cuda()
                            probe=topology(model,x,t,arm)
                            if arm=="T" and i==0:
                                with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU]) as prof:
                                    model(x)
                                probe["sdpa_dispatch_ops"]=sorted(k.key for k in prof.key_averages()
                                                                  if "scaled_dot_product" in k.key)
                            record["topology"].append(dict(**metadata,**probe,shared_state=shared[arm]))
                            measure(lambda:model(x),metadata)
                            del x
                        else:
                            ms=mixers(model)
                            lens=[t]*6+[v for _ in range(8) for v in (t,2*t)]
                            gen=torch.Generator().manual_seed(2026120511+i)
                            # Same master positions at both token sizes.
                            tokens=torch.randn(1,1024,384,generator=gen).cuda()

                            def scan():
                                for m,nrows in zip(ms,lens):
                                    z=tokens[:,:nrows]
                                    res=m(z)
                                    if arm=="M" and nrows==t:
                                        res=(res+m(z.flip(1).contiguous()).flip(1))*.5
                            measure(scan,metadata)
                            del ms,tokens
                    legacy.need(helper.state_sha(model)==initial and all(p.grad is None for p in model.parameters()),
                                "inference changed model state")
                    del model
                    torch.cuda.empty_cache()
        legacy.need(len(record["rows"])==COUNTS["session_iterations"] and len(record["topology"])==18,"run counts differ")
        record.update(status="COMPLETE_PENDING_READONLY_AUDIT",optimizer_steps=0)
    except BaseException as exc:
        record["error"]=f"{type(exc).__name__}: {exc}"
        raise
    finally:
        legacy.save(OUT/"completion.json",record)

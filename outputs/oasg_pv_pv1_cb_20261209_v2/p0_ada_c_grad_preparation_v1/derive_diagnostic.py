"""Derive the diagnostic from the byte-pinned original worker."""


def derive(source, original_root):
    def replace(old,new):
        nonlocal source
        if source.count(old)!=1:
            raise ValueError("original source anchor mismatch")
        source=source.replace(old,new,1)

    replace("ROOT = Path(__file__).resolve().parent",
            f"HERE = Path(__file__).resolve().parent\nROOT = Path({original_root!r})")
    replace("    import cb_adapter as cb",
            "    import cb_adapter as cb\n    from gradient_evidence import chamfer_rows, observe_chamfer, parameter_rows, summary, guard_decision")
    start=source.index("    guard()\n    out.mkdir")
    end=source.index("\n\ndef main():")
    # Preserve the verified environment, device flags, model factory, and data readers above.
    source=source[:start]+'''    guard()
    out.mkdir(exist_ok=False)
    emit(out/"attempt.json",dict(request_sha256=q["digest"],automatic_retry=False))
    report={}
    try:
        d,g=load_batch(q["batch"])
        model,cd=new_model("Ada8-DN")
        param_versions={n:p._version for n,p in model.named_parameters()}
        rank={id(p) for p in model.base_model.query_ranking.parameters()}
        torch.cuda.reset_peak_memory_stats()
        offsets=[]
        handle=model.decode_head.register_forward_hook(lambda m,i,o:offsets.append(o.detach()))
        try:
            counters["forward_train"]+=1
            result=cb.normalize_output("Ada8-DN",model(d),True)
        finally:
            handle.remove()
        verify_output(result,offsets[0])
        slots=dict(Q=result.raw[0],aux_Q=result.raw[1],aux_P=result.raw[2],P=result.raw[3])
        for value in slots.values():
            if value.requires_grad:
                value.retain_grad()
        captures=[]
        with observe_chamfer(chamfer_dist,cd,captures):
            total,parts=cb.loss("Ada8-DN",model,result,g,0,cd)
        report["loss_terms"]=chamfer_rows(captures)
        report["weighted_loss"]={k:summary(v) for k,v in parts.items()} | {"total":summary(total)}
        check(torch.isfinite(total).item(),"finite loss")
        counters["backward"]+=1
        total.backward()
        report["parameters"]=parameter_rows(model,rank)
        report["gradient_gate"]=guard_decision(report["parameters"])
        report["generated_coordinates"]={k:summary(v.grad) for k,v in slots.items()}
        report["parameters_unmodified"]=all(p._version==param_versions[n] for n,p in model.named_parameters())
        check(report["parameters_unmodified"] and counters==q["counts"],"parameter or call contract")
        report["memory"]=memory()
        status="DIAGNOSTIC_COMPLETE_PENDING_READONLY_AUDIT"
    except BaseException as exc:
        error=f"{type(exc).__name__}: {exc}"
        raise
    finally:
        emit(out/"completion.json",dict(status=status,error=error,request_sha256=q["digest"],
            counters=counters,report=report,wall_s=time.monotonic()-started))
'''
    source=source[:source.index("    def step(")]+source[source.index("    guard()\n    out.mkdir"):]
    return source+'''

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("sha256")
    parser.add_argument("--child",action="store_true",help=argparse.SUPPRESS)
    args=parser.parse_args()
    b=(HERE/"PV1_CB_P0_ADA_C_GRAD_request_v1.json").read_bytes()
    check(digest(b)==args.sha256,"request SHA256")
    q=json.loads(b)
    check(q["schema"]=="PV1_CB_P0_ADA_C_GRAD_ONCE_V1" and q["automatic_retry"] is False
          and q["counts"]==dict(forward_train=1,forward_eval=0,backward=1,step=0),"diagnostic contract")
    env=q["readiness"]["environment"]
    check(HERE==Path(q["install_root"]) and socket.gethostname()==env["host"]
          and Path(sys.executable).resolve()==Path(env["python"]["path"]),"launch identity")
    check(not Path(q["output"]).exists() and shutil.disk_usage(HERE).free>=q["limits"]["disk_min_bytes"],
          "output path or disk")
    gpu=subprocess.check_output(["nvidia-smi","--query-gpu=uuid,driver_version",
                                 "--format=csv,noheader,nounits"],text=True).strip().split(", ")
    check(gpu==[env["gpu"][0],env["gpu"][2]],"GPU or driver changed")
    check(not subprocess.check_output(["nvidia-smi","--query-compute-apps=pid",
                                       "--format=csv,noheader,nounits"],text=True).strip(),"GPU active")
    for item in [env["python"],*env["ops"].values(),*q["assets"],*q["payload"]]:
        exact(item)
    if not args.child:
        subprocess.run([sys.executable,"-I","-B",str(Path(__file__)),args.sha256,"--child"],
                       timeout=q["limits"]["hard_wall_s"],check=True)
        return
    sys.path[:0]=[str(HERE),str(ROOT),q["provider_root"]]
    run(q | {"digest":args.sha256})


if __name__=="__main__":
    main()
'''

"""One versioned manual CPU validation batch. Synthetic data only; fail-fast.

Loads the exact frozen Grouper class by AST with explicit artificial CPU KNN/FPS
providers. This is NOT validation of native CUDA kernels or real-case equivalence.
"""
import ast
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import sys
import tempfile
import time
from types import SimpleNamespace
import numpy as np
import torch
from torch import nn

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE))
from lgcs_d_replay_v1 import (surface,geometry,sample,frame,replay_arrays,replay_files,verify_row_provenance,frozen_sampler_functions,file_sha,read_D)
from lgcs_native_observer_v1 import NativeGrouperObserver,NativeModelObserver,max_summary,state_hashes,tensor_sha
from lgcs_reference_v1 import build_graph,face_id,classify,chord_inside
from lgcs_point_kernels_v1 import direction,controls,ess,null_axis

def main(out):
    out=Path(out); out.mkdir(parents=True,exist_ok=False)
    start=time.monotonic(); checks=[]
    torch.set_num_threads(2)
    def check(name,call):
        before=time.monotonic()
        result=call()
        checks.append(dict(name=name,status='PASS',seconds=time.monotonic()-before,evidence=result))
    def reject(call):
        try: call()
        except (ValueError,RuntimeError,AssertionError): return True
        raise AssertionError('expected rejection')
    def save(name,data):
        (out/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    try:
        sampler=ROOT/'outputs/cranial_bcsp_geov1_20261024/real_data_qc_v1.py'
        frozen=frozen_sampler_functions(sampler)
        # Same masks across fixed rotations/shear/spacings; no patient geometry.
        D=np.zeros((13,14,9),bool); D[2:11,2:12,3:6]=True
        D[5:8,6:9,3:6]=False  # explicit through-hole
        transforms=[]
        for angle in (0,30,45,60):
            a=np.deg2rad(angle); rot=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1.]])
            transforms.append((f'rotation{angle}',np.diag([.6,1.2,.8])@rot))
        transforms.append(('shear',np.array([[.7,.2,0],[0,1.1,.15],[.1,0,.9]])))
        replay=None
        for name,A in transforms:
            def verify(A=A):
                o=np.array([12.,-4.,7.]); s=surface(D); old_s=frozen['surface'](D)
                assert all(np.array_equal(a,b) for a,b in zip(s,old_s))
                p,ids,uv,centers,areas,normals=sample(s,A,o)
                oldp,oldids,oldc,oldw=frozen['sample'](old_s,A,o,0,16384)
                assert p.tobytes()==oldp.tobytes() and ids.tobytes()==oldids.tobytes()
                c,scale=frozen['frame'](D,A,o); partial=((oldp-c)/scale).astype(np.float32)[:8192]
                result=replay_arrays(D,A,o,c,scale,partial)
                assert result['ordered_byte_match'] and np.array_equal(result['face_key'],np.column_stack(s)[ids[:8192]])
                assert np.allclose(np.linalg.norm(normals,axis=1),1)
                for axis in range(3):
                    n=normals[np.flatnonzero(s[1]==axis)[0]]
                    assert abs(n@A[(axis+1)%3])<1e-12 and abs(n@A[(axis+2)%3])<1e-12
                return dict(face_count=len(ids),ordered_byte_match=True,world_sha256=hashlib.sha256(p.tobytes()).hexdigest())
            check('D_replay_original_sampler_'+name,verify)
        A=np.eye(3); o=np.zeros(3); p,ids,*_=sample(surface(D),A,o); c,scale=frame(D,A,o)
        partial=((p-c)/scale).astype(np.float32)[:8192]; replay=replay_arrays(D,A,o,c,scale,partial)
        def negative_replay():
            assert reject(lambda:replay_arrays(D,A,o,c,scale,partial[::-1].copy()))
            wrong=partial.copy(); wrong[0,0]=np.nextafter(wrong[0,0],np.float32(np.inf))
            assert reject(lambda:replay_arrays(D,A,o,c,scale,wrong))
            bad=replay['face_key'].copy(); bad[0,-1]*=-1
            assert reject(lambda:verify_row_provenance(replay,bad,np.arange(8192)))
            # Incorrect 8192-only sampling moves the subsequent UV RNG position.
            s=surface(D); centers,w,_=geometry(s,A,o); rng=np.random.default_rng(0)
            short=rng.choice(len(w),8192,p=w/w.sum()); uv=rng.random((8192,2))-.5
            pp=centers[short].copy()
            for a in range(3):
                sel=s[1][short]==a; pp[sel]+=uv[sel,0,None]*A[(a+1)%3]+uv[sel,1,None]*A[(a+2)%3]
            assert reject(lambda:replay_arrays(D,A,o,c,scale,((pp-c)/scale).astype(np.float32)))
            return dict(wrong_order_rejected=True,one_bit_rejected=True,wrong_key_rejected=True,wrong_rng_length_rejected=True)
        check('D_replay_identity_negative_controls',negative_replay)
        with tempfile.TemporaryDirectory(dir=out,prefix='synthetic_') as tmp:
            tmp=Path(tmp); nrrd=tmp/'D.nrrd'; point=tmp/'points.npz'
            header=('NRRD0005\ntype: uint8\ndimension: 3\nsizes: 13 14 9\nspace directions: (1,0,0) (0,1,0) (0,0,1)\nspace origin: (0,0,0)\nencoding: gzip\n\n').encode()
            nrrd.write_bytes(header+gzip.compress(D.astype('u1').tobytes(order='F')))
            np.savez_compressed(point,partial=partial,implant=np.zeros((8192,3),np.float32))
            def files():
                result=replay_files(D_path=nrrd,D_sha256=file_sha(nrrd),point_path=point,point_sha256=file_sha(point),center=c,scale=scale,sampler_path=sampler)
                assert result['ordered_byte_match']
                assert reject(lambda:read_D(nrrd,'0'*64))
                return dict(original_file_hash_guard=True,NRRD_Fortran_order=True,G_target_not_accessed=True)
            check('synthetic_NRRD_file_chain',files)

        # Exact source class, artificial CPU providers, input duplicates/ties retained.
        model=ROOT/'outputs/bcsp_publish_20261104_v2/models/AdaPoinTr.py'
        assert file_sha(model)=='1f3eb07ad0c3e2f78756682dcb273d745939dc7efda5563c6528915d6d89a1d4'
        node=next(n for n in ast.parse(model.read_bytes()).body if isinstance(n,ast.ClassDef) and n.name=='DGCNN_Grouper')
        def knn(k,xyz,query):
            d=-2*query@xyz.transpose(1,2); d+=torch.sum(query**2,-1)[:,:,None]; d+=torch.sum(xyz**2,-1)[:,None,:]
            return d.topk(k,dim=-1,largest=False,sorted=False).indices
        def fps(x,num):
            # Artificial exact deterministic farthest-point reference, no CUDA claim.
            ids=torch.empty((1,num),dtype=torch.int32); distance=torch.full((x.shape[1],),float('inf')); current=0
            for i in range(num):
                ids[0,i]=current; distance=torch.minimum(distance,((x[0]-x[0,current])**2).sum(-1)); current=int(distance.argmax())
            return ids
        provider=SimpleNamespace(furthest_point_sample=fps,gather_operation=lambda x,idx:x.gather(2,idx.long()[:,None,:].expand(-1,x.shape[1],-1)))
        ns=dict(torch=torch,nn=nn,knn_point=knn,pointnet2_utils=provider)
        exec(compile(ast.Module(body=[node],type_ignores=[]),str(model),'exec'),ns)
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(991); grouper=ns['DGCNN_Grouper']().eval(); x=torch.randn(1,64,3); x[:,1]=x[:,0]
        def observer_identity():
            before=state_hashes(grouper); rng=torch.random.get_rng_state().clone()
            py=random.getstate(); numpy_state=np.random.get_state()
            with torch.no_grad():
                baseline=grouper(x,[16,8])
                with NativeGrouperObserver(grouper,'ARTIFICIAL_CASE',64,(16,8)) as observer:
                    actual=grouper(x,[16,8])
                with NativeGrouperObserver(grouper,'ARTIFICIAL_CASE',64,(16,8)) as again:
                    repeated=grouper(x,[16,8])
            assert all(torch.equal(a,b) and torch.equal(a,c) for a,b,c in zip(baseline,actual,repeated))
            assert before==state_hashes(grouper) and torch.equal(rng,torch.random.get_rng_state())
            assert py==random.getstate() and np.array_equal(numpy_state[1],np.random.get_state()[1])
            assert len(observer.calls)==4 and len(observer.fps)==2
            assert observer.pool['z_sha256']==again.pool['z_sha256']
            assert all(torch.equal(a['indices'],b['indices']) for a,b in zip(observer.calls,again.calls))
            assert 'get_graph_feature' not in grouper.__dict__ and 'fps_downsample' not in grouper.__dict__ and provider.furthest_point_sample is fps and ns['knn_point'] is knn
            torch.save(dict(calls=observer.calls,fps=observer.fps,pool=observer.pool,norm=observer.normalization),out/'artificial_native_trace.pt')
            return dict(source_class_sha256=file_sha(model),providers='ARTIFICIAL_CPU_ONLY',baseline_and_2_observed_byte_equal=True,actual_KNN_calls=4,actual_FPS_calls=2,original_rows_traceable=True,state_RNG_unchanged=True)
        check('frozen_grouper_actual_loading_chain',observer_identity)
        def observer_failure():
            with torch.no_grad():
                assert reject(lambda:run_wrong())
                try:
                    with NativeGrouperObserver(grouper,'FAIL',64,(16,8)):
                        raise RuntimeError('artificial abort before graph')
                except RuntimeError: pass
                with NativeGrouperObserver(grouper,'REENTRY',64,(16,8)):
                    assert reject(lambda:NativeGrouperObserver(grouper,'REENTRY',64,(16,8)).__enter__())
                    grouper(x,[16,8])
            assert 'get_graph_feature' not in grouper.__dict__ and provider.furthest_point_sample is fps and ns['knn_point'] is knn
            return dict(shape_failure_restores=True,exception_restores=True,reentry_rejected=True)
        def run_wrong():
            with NativeGrouperObserver(grouper,'WRONG',65,(16,8)):
                grouper(x,[16,8])
        check('observer_exception_and_reentry_cleanup',observer_failure)
        def ties():
            z=torch.zeros(1,32,3,16); z[0,0,0,0]=2; z[0,0,0,1]=2
            a=max_summary(z)
            assert a['winner_tie_mask'][0,0,0]==3 and a['tie_count'][0,0,0]==2 and a['native_first_argmax'][0,0,0]==0
            assert a['top2'][0,0,0]==2 and a['margin'][0,0,0]==0 and a['strict_top2'][0,0,0]==0
            assert not a['strict_top2_valid'][0,1,0] and a['winner_tie_mask'][0,1,0]==65535
            return dict(full_tie_mask=True,strict_vs_ordered_second_separate=True,all_equal_no_infinity=True)
        check('exact_pool_ties_and_margin',ties)
        def full_native_contract():
            metadata=json.loads((ROOT/'outputs/bcsp_lgcs_p0_20261129_v2/p0a_local_readonly_v1/P0a_local_readonly_receipt_v1.json').read_bytes())
            head_record=next(row for row in metadata['source_bindings'] if row['key']=='oasg_head')
            hp=Path(head_record['path']); assert file_sha(hp)==head_record['sha256']
            headnode=next(n for n in ast.parse(hp.read_bytes()).body if isinstance(n,ast.ClassDef) and n.name=='ObservationAnchoredHead')
            headns=dict(torch=torch,nn=nn)
            exec(compile(ast.Module(body=[headnode],type_ignores=[]),str(hp),'exec'),headns)
            class Decoder(nn.Module):
                def forward(self,*,q,v,q_pos,v_pos):
                    return q_pos  # artificial decoder: only the hook-call contract is tested.
            class SyntheticNative(nn.Module):
                def __init__(self):
                    super().__init__(); self.base_model=nn.Module()
                    self.base_model.grouper=ns['DGCNN_Grouper']()
                    self.base_model.proj=nn.Linear(128,384)
                    self.base_model.global_proj=nn.Linear(128,1024)
                    self.base_model.coarse_pred=headns['ObservationAnchoredHead']()
                    self.base_model.decoder=Decoder()
                def forward(self,x):
                    S,F=self.base_model.grouper(x,[300,256])
                    mem=self.base_model.proj(F); z=self.base_model.global_proj(F.mean(1))
                    Q,_=self.base_model.coarse_pred(z,mem,S)
                    used=self.base_model.decoder(q=mem,v=mem,q_pos=Q,v_pos=S)
                    return used,used.repeat_interleave(2,1)
            with torch.random.fork_rng(devices=[]):
                torch.manual_seed(817); model=SyntheticNative().eval(); xx=torch.randn(1,512,3)
            with torch.no_grad():
                baseline=model(xx)
                with NativeModelObserver(model,'SYNTHETIC_NATIVE',512,(300,256)) as obs:
                    output=model(xx)
            assert all(torch.equal(a,b) for a,b in zip(baseline,output))
            assert obs.trace_tensor_bytes<256*1024**2 and obs.state_unchanged and obs.RNG_unchanged
            assert not model._forward_hooks and not model.base_model.decoder._forward_pre_hooks
            # Inject a mismatch in the decoder's actual Memory consumer, require rejection and cleanup.
            def corrupt(module,args,kwargs):
                changed=dict(kwargs); changed['v']=kwargs['v']+1
                return args,changed
            handle=model.base_model.decoder.register_forward_pre_hook(corrupt,with_kwargs=True)
            try:
                with torch.no_grad():
                    def wrong():
                        with NativeModelObserver(model,'BAD_MEMORY',512,(300,256)):
                            model(xx)
                    assert reject(wrong)
            finally: handle.remove()
            assert not model._forward_hooks and not model.base_model.decoder._forward_pre_hooks and not model.base_model.coarse_pred._forward_hooks
            return dict(real_frozen_OASG_class=True,full_Mamba_model=False,decoder='ARTIFICIAL_ONLY',Memory_order_checked=True,Q_P_byte_equal=True,all_state_and_RNG_unchanged=True,Memory_mismatch_rejected=True,trace_tensor_bytes=obs.trace_tensor_bytes)
        check('OASG_Memory_decoder_Native_capture_chain',full_native_contract)

        geometry_rows=[]
        for thickness in (.6,1.,2.,4.):
            for angle in (0,30,45,60):
                def thin(thickness=thickness,angle=angle):
                    D=np.zeros((25,25,7),bool); D[2:23,2:23,3]=True
                    a=np.deg2rad(angle); rotation=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1.]])
                    A=np.diag([1.,1.,thickness])@rotation
                    g=build_graph(D,A,np.zeros(3)); i=face_id(g,[12,12,3],2,-1); j=face_id(g,[12,12,3],2,1)
                    x,y=g['centers'][[i,j]]
                    v=classify(g,i,j,x,y,region_i='E',region_j='E')
                    expected='OUT_OF_PROXY_RANGE' if thickness<1 else 'H_BONE'
                    assert v['reason_code']==expected,(thickness,angle,v)
                    if thickness>=1:
                        assert classify(g,i,j,x,y)['reason_code']=='UNKNOWN_REGION'
                        assert classify(g,i,j,x,y,region_i='J',region_j='E')['reason_code']=='OTHER_KNOWN'
                    geometry_rows.append(dict(fixture='closed_thin_box',thickness=thickness,angle=angle,expected=expected,actual=v['reason_code'],independent_reference='parallel planes distance=thickness; straight inward chord fully occupied; continuous path >=21+thickness'))
                    return v
                check(f'thin_box_{thickness}mm_{angle}deg',thin)
        def planar_and_side():
            D=np.zeros((25,25,7),bool); D[2:23,2:23,3:5]=True
            g=build_graph(D,np.eye(3),np.zeros(3))
            i=face_id(g,[12,12,3],2,-1); j=face_id(g,[13,12,3],2,-1)
            v=classify(g,i,j,*g['centers'][[i,j]],region_i='E',region_j='E')
            assert v['reason_code']=='K',v
            i=face_id(g,[2,12,3],2,-1); j=face_id(g,[2,12,4],2,1)
            side=classify(g,i,j,*g['centers'][[i,j]],region_i='E',region_j='E')
            assert side['reason_code']!='H_BONE'
            return dict(plane=v['reason_code'],sidewall_shortcut=side['reason_code'])
        check('single_plane_and_sidewall_negative_controls',planar_and_side)
        def disconnected():
            D=np.zeros((25,25,12),bool); D[2:23,2:23,2]=True; D[2:23,2:23,5]=True
            g=build_graph(D,np.eye(3),np.zeros(3)); i=face_id(g,[12,12,2],2,1); j=face_id(g,[12,12,5],2,-1)
            v=classify(g,i,j,*g['centers'][[i,j]],region_i='E',region_j='E')
            assert v['reason_code']=='DIFF_COMPONENT' and not v['label_known'] and not v['graph_detour']
            assert chord_inside(D,np.eye(3),np.zeros(3),g['centers'][i],g['centers'][j])==0
            return v
        check('disconnected_nearby_boxes_are_unknown',disconnected)
        def edge_cases():
            D=np.zeros((8,8,8),bool); D[0:5,2:6,2:6]=True
            g=build_graph(D,np.eye(3),np.zeros(3)); i=face_id(g,[0,3,3],0,-1); j=face_id(g,[0,4,3],0,-1)
            fov=classify(g,i,j,*g['centers'][[i,j]],region_i='E',region_j='E')
            assert fov['reason_code']=='UNKNOWN_TOPOLOGY'
            D=np.zeros((7,7,7),bool); D[2,2,2]=True; D[3,3,2]=True
            g=build_graph(D,np.eye(3),np.zeros(3)); assert g['uncertain'].any()
            assert chord_inside(D,np.eye(3),np.zeros(3),[2.5,1,2],[2.5,5,2]) is None
            return dict(FOV=fov['reason_code'],nonmanifold_edges_unknown=True,boundary_chord_unknown=True)
        check('FOV_nonmanifold_boundary_chord',edge_cases)
        def curved_hole_and_step():
            results=[]
            for name in ('hole','fold','stair'):
                D=np.zeros((25,25,16),bool)
                if name=='hole':
                    D[2:23,2:23,3:8]=True; D[9:16,9:16,3:8]=False
                    qa,qb,aa,ab,sa,sb=[8,12,5],[16,12,5],0,0,1,-1
                elif name=='fold':
                    D[2:23,2:23,3]=True; D[2:23,2:23,8]=True; D[2,2:23,3:9]=True
                    qa,qb,aa,ab,sa,sb=[12,12,3],[12,12,8],2,2,1,-1
                else:
                    D[2:12,2:23,3:6]=True; D[12:23,2:23,3:7]=True
                    qa,qb,aa,ab,sa,sb=[8,12,5],[16,12,6],2,2,1,1
                g=build_graph(D,np.eye(3),np.zeros(3))
                i=face_id(g,qa,aa,sa); j=face_id(g,qb,ab,sb)
                v=classify(g,i,j,*g['centers'][[i,j]],region_i='E',region_j='E')
                assert v['reason_code']!='H_BONE',(name,v)
                if name in ('hole','fold'):
                    # The classifier may reject before chord evaluation; independent
                    # analytic chord audit must not require a skipped field to exist.
                    assert v['reason_code']=='OTHER_KNOWN'
                    assert chord_inside(D,np.eye(3),np.zeros(3),*g['centers'][[i,j]])==0
                results.append(dict(fixture=name,expected='NOT_H_BONE',actual=v['reason_code'],independent_reference='hole/fold chord lies in air; staircase same-facing surfaces are not opposed'))
            geometry_rows.extend(results)
            return results
        check('hole_fold_stair_negative_controls',curved_hole_and_step)
        def shear_graph_and_chord():
            D=np.zeros((7,7,7),bool); D[2:5,2:5,2:5]=True
            A=np.array([[.7,.2,0],[0,1.2,.1],[0,0,1.8]]); o=np.array([3.,-5.,1.])
            g=build_graph(D,A,o); i=face_id(g,[3,3,2],2,-1); j=face_id(g,[4,3,2],2,-1)
            expected=np.linalg.norm(A[0])
            assert abs(g['adjacency'][i][j]-expected)<1e-12
            x=np.array([3.,3.,1.5])@A+o; y=np.array([3.,3.,4.5])@A+o
            assert abs(chord_inside(D,A,o,x,y)-1)<1e-12
            # Segment crosses three occupied and two empty voxel-lengths; [.1,.9] leaves 4 lengths.
            D=np.zeros((9,7,7),bool); D[3:6,2:5,2:5]=True
            x=np.array([1.5,3.,3.])@A+o; y=np.array([6.5,3.,3.])@A+o
            assert abs(chord_inside(D,A,o,x,y)-.75)<1e-12
            return dict(physical_shared_edge_error_mm=abs(g['adjacency'][i][j]-expected),analytic_chord_inside_fraction=.75)
        check('shear_graph_edge_and_exact_piecewise_chord',shear_graph_and_chord)
        def point_only():
            grid=np.array([[i,j,0.] for i in range(-4,5) for j in range(-4,5)])
            planar=direction(grid,np.zeros(3)); assert planar['rho']>.25 and abs(planar['normal'][2])>1-1e-10
            line=np.array([[i,0,0] for i in range(-20,21)],float); assert direction(line,np.zeros(3))['rho']==0
            assert direction(np.zeros((30,3)),np.zeros(3))['rho']==0
            # Uniform sphere has no stable planar direction at either scale.
            sphere=np.array([[x,y,z] for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if x*x+y*y+z*z>0],float)
            sphere/=np.linalg.norm(sphere,axis=1)[:,None]
            assert direction(sphere,np.zeros(3))['rho']==0
            # Two parallel layers CAN look reliable; high rho must not mean single layer.
            mixed=np.array([[i,j,z] for i in range(-4,5) for j in range(-4,5) for z in (-.01,.01)])
            mixture=direction(mixed,np.zeros(3)); assert mixture['rho']>.25
            offsets=np.array([[i,0,i%2] for i in range(1,17)],float)
            for rho,beta in [(0,3),(1,0)]:
                v=controls(offsets,np.array([0.,0.,1.]),rho,beta)
                assert np.array_equal(v['C'],v['L']) and np.array_equal(v['C0'],v['L'])
            fallback=controls(offsets,np.full(3,np.nan),0)
            assert fallback['valid'] and np.array_equal(fallback['C'],fallback['L'])
            matched=controls(offsets,np.array([0.,0.,1.]),1)
            assert matched['valid'] and matched['ess_error']<=max(.05,.01*ess(matched['L']))
            # Equal Euclidean radius has fixed isotropic ESS, anisotropy is unmatched.
            circle=np.array([[np.cos(t),np.sin(t),0] for t in np.arange(16)*np.pi/8])
            bad=controls(circle,np.array([1.,0.,0.]),1)
            assert not bad['valid'] and bad['zero_effect']
            assert not controls(np.zeros((16,3)),np.zeros(3),0)['valid']
            axes=np.array([null_axis('SYNTHETIC',17,k) for k in range(16)])
            assert np.allclose(np.linalg.norm(axes,axis=1),1) and np.array_equal(axes[0],null_axis('SYNTHETIC',17,0))
            return dict(planar_rho=planar['rho'],parallel_mixture_rho=mixture['rho'],mixture_is_not_single_layer_proof=True,ESS_unmatched_explicit=True,null_directions=16)
        check('PCA_kernels_ESS_and_direction_null_contracts',point_only)
        save('synthetic_geometry_confusion_table_v1.json',dict(rows=geometry_rows,patient_data=False,claim='Only tested artificial geometries; no anatomical validation'))
        save('CPU_contract_receipt_v1.json',dict(status='PASS',checks=checks,elapsed_seconds=time.monotonic()-start,real_patient_arrays_read=0,real_model_forwards=0,synthetic_grouper_only=True,CUDA_called=False,loss_calls=0,backward_calls=0,optimizer_steps=0,not_validated=['real D row replay','native CUDA KNN/FPS and hook equivalence','full reference cost/coverage','real model state and all CUDA RNG','15-case or 30-case science gates']))
        print(json.dumps(dict(status='PASS',checks=len(checks),seconds=time.monotonic()-start)))
    except BaseException as e:
        save('CPU_contract_receipt_v1.json',dict(status='FAIL',passed_checks=checks,error_type=type(e).__name__,error=str(e),elapsed_seconds=time.monotonic()-start,auto_retry=False))
        raise

if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('one new evidence output directory required')
    main(sys.argv[1])

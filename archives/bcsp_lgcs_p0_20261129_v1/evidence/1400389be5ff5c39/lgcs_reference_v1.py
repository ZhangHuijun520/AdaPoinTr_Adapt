"""CPU discrete-face reference and exact voxel chord. Not continuous geodesic truth.

All arrays use row-vector NRRD affine x=v@A+o. No point PCA enters labels.
The full-volume cost of this reference is UNMEASURED until the bounded pilot.
"""
import heapq
import itertools
import numpy as np
from lgcs_d_replay_v1 import surface, geometry, require

def build_graph(D,A,o):
    s=surface(D); q,axis,sign=s
    centers,areas,normals=geometry(s,A,o)
    n=len(q); edges={}; adjacency=[{} for _ in range(n)]
    fov=q[np.arange(n),axis]==np.where(sign<0,0,np.asarray(D.shape)[axis]-1)
    uncertain=fov.copy()
    for i in range(n):
        a=int(axis[i]); b=(a+1)%3; c=(a+2)%3
        v=2*q[i].astype(np.int64); v[a]+=sign[i]
        corners=[]
        for u,w in [(-1,-1),(-1,1),(1,1),(1,-1)]:
            p=v.copy(); p[b]+=u; p[c]+=w; corners.append(tuple(p))
        for j in range(4):
            key=tuple(sorted((corners[j],corners[(j+1)%4])))
            edges.setdefault(key,[]).append(i)
    for key,ids in edges.items():
        ids=sorted(set(ids))
        if len(ids)!=2:
            uncertain[ids]=True
            continue
        i,j=ids
        if fov[i] or fov[j]:
            uncertain[i]=uncertain[j]=True
            continue
        midpoint=(np.asarray(key[0])+np.asarray(key[1]))/4 @ A + o
        w=float(np.linalg.norm(centers[i]-midpoint)+np.linalg.norm(centers[j]-midpoint))
        require(w>0 and np.isfinite(w),'positive physical edge weight')
        adjacency[i][j]=min(adjacency[i].get(j,np.inf),w)
        adjacency[j][i]=min(adjacency[j].get(i,np.inf),w)
    components=np.full(n,-1,np.int32)
    k=0
    for i in range(n):
        if components[i]>=0: continue
        stack=[i]; components[i]=k
        while stack:
            u=stack.pop()
            for v in adjacency[u]:
                if components[v]<0: components[v]=k; stack.append(v)
        k+=1
    return dict(D=D,A=np.asarray(A),o=np.asarray(o),surface=s,centers=centers,areas=areas,normals=normals,adjacency=adjacency,uncertain=uncertain,components=components,normal_cache={})

def bounded_paths(g,source,radius):
    dist={source:0.}; heap=[(0.,source)]
    while heap:
        d,u=heapq.heappop(heap)
        if d!=dist[u]: continue
        for v,w in g['adjacency'][u].items():
            nd=d+w
            if nd<=radius+1e-6 and nd<dist.get(v,np.inf):
                dist[v]=nd; heapq.heappush(heap,(nd,v))
    return dist

def reference_normal(g,face):
    if face not in g['normal_cache']:
        dist=bounded_paths(g,face,3.)
        ids=np.array(list(dist),np.int64)
        v=np.average(g['normals'][ids],axis=0,weights=g['areas'][ids])
        norm=float(np.linalg.norm(v))
        valid=len(ids)>=5 and norm>=.60 and not g['uncertain'][ids].any()
        g['normal_cache'][face]=(v/norm if norm>0 else np.zeros(3),bool(valid))
    return g['normal_cache'][face]

def chord_inside(D,A,o,x,y):
    """Integrate occupancy on t in [.1,.9] split at every voxel boundary."""
    a=(np.asarray(x)-o)@np.linalg.inv(A); b=(np.asarray(y)-o)@np.linalg.inv(A)
    delta=b-a
    if not np.isfinite(a).all() or not np.isfinite(b).all() or np.linalg.norm(delta)==0:
        return None
    knots=[.1,.9]
    for axis in range(3):
        if abs(delta[axis])<1e-14:
            if abs(a[axis]-(np.floor(a[axis])+.5))<=1e-10:
                return None  # positive-length segment on an ambiguous voxel boundary.
            continue
        low,high=sorted((a[axis]+.1*delta[axis],a[axis]+.9*delta[axis]))
        for integer in range(int(np.floor(low-.5)),int(np.ceil(high-.5))+1):
            t=(integer+.5-a[axis])/delta[axis]
            if .1<t<.9: knots.append(float(t))
    knots=np.unique(knots); inside=0.
    for lo,hi in zip(knots[:-1],knots[1:]):
        p=a+((lo+hi)/2)*delta
        ijk=np.floor(p+.5).astype(np.int64)
        if np.any(ijk<0) or np.any(ijk>=D.shape): return None
        if D[tuple(ijk)]: inside+=hi-lo
    return float(inside/.8)

def classify(g,fi,fj,x,y,region_i=None,region_j=None):
    """Conservative proxy; all unknown reasons explicit, disconnected is not H."""
    x=np.asarray(x); y=np.asarray(y); de=float(np.linalg.norm(y-x))
    base=dict(distance_mm=de,graph_known=False,graph_detour=False,normal_valid=False,opposed_chord=False,inside_fraction=None,region_i=region_i,region_j=region_j)
    def result(reason,known=False,**more):
        return dict(base,**dict(reason_code=reason,label_known=known,**more))
    if de==0: return result('ZERO_DISTANCE',True)
    if de<1 or de>15: return result('OUT_OF_PROXY_RANGE',True)
    if min(fi,fj)<0 or max(fi,fj)>=len(g['centers']): return result('MISSING_FACE')
    if g['uncertain'][fi] or g['uncertain'][fj]: return result('UNKNOWN_TOPOLOGY')
    if g['components'][fi]!=g['components'][fj]: return result('DIFF_COMPONENT')
    T=max(3*de,de+5)
    paths=bounded_paths(g,fi,T)
    if any(g['uncertain'][u] for u,d in paths.items() if d<=T+1e-6): return result('UNKNOWN_TOPOLOGY')
    ds=de if fi==fj else np.linalg.norm(x-g['centers'][fi])+paths.get(fj,np.inf)+np.linalg.norm(y-g['centers'][fj])
    base['graph_known']=True
    if np.isfinite(ds) and abs(ds-T)<=1e-6: return result('GRAPH_THRESHOLD_BOUNDARY')
    detour=bool(ds>T)
    base['graph_detour']=detour
    ni,vi=reference_normal(g,fi); nj,vj=reference_normal(g,fj)
    base['normal_valid']=bool(vi and vj)
    if not detour:
        if vi and vj and ds<=1.5*de and float(ni@nj)>=np.cos(np.pi/6): return result('K',True)
        return result('OTHER_KNOWN',True)
    if region_i is None or region_j is None:
        return result('UNKNOWN_REGION')
    if region_i!='E' or region_j!='E': return result('OTHER_KNOWN',True)
    if not (vi and vj): return result('UNKNOWN_NORMAL')
    r=(y-x)/de
    opposed=float(ni@nj)<=-.5 and float(ni@r)<=-.5 and float(nj@r)>=.5
    base['opposed_chord']=bool(opposed)
    if not opposed: return result('OTHER_KNOWN',True)
    fraction=chord_inside(g['D'],g['A'],g['o'],x,y)
    base['inside_fraction']=fraction
    if fraction is None: return result('UNKNOWN_CHORD')
    return result('H_BONE' if fraction>=.80 else 'OTHER_KNOWN',True)

def face_id(g,q,axis,sign):
    xyz,a,s=g['surface']
    ids=np.flatnonzero((xyz==q).all(1)&(a==axis)&(s==sign))
    require(len(ids)==1,'unique synthetic face')
    return int(ids[0])

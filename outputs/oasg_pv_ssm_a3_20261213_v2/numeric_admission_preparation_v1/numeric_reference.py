"""CPU references for the SSM-A3 numerical CUDA admission."""
import numpy as np


def close(a, b, atol, rtol, *, both=False):
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    if a.shape != b.shape or not (np.isfinite(a).all() and np.isfinite(b).all()):
        return False
    absolute = float(np.max(np.abs(a-b), initial=0)) <= atol
    norm = np.linalg.norm(b.ravel())
    relative = np.linalg.norm((a-b).ravel()) / max(norm, 1e-8) <= rtol
    return absolute if norm <= 1e-8 else (absolute and relative if both else absolute or relative)


def cd_reference(x, y, a, b):
    d2 = ((x[:, :, None].astype(np.float64)-y[:,None].astype(np.float64))**2).sum(-1)
    gx, gy = np.zeros(x.shape), np.zeros(y.shape)
    distances = []
    for bi in range(len(x)):
        for X,Y,GX,GY,I,D in [(x,y,gx,gy,a,d2),(y,x,gy,gx,b,d2.transpose(0,2,1))]:
            i=I[bi]
            if np.any((i<0)|(i>=Y.shape[1])):
                raise ValueError("nearest-neighbor index out of range")
            chosen=D[bi,np.arange(len(i)),i]
            if not np.allclose(chosen,D[bi].min(1),rtol=1e-5,atol=2e-8):
                raise ValueError("nearest-neighbor identity")
            d=np.sqrt(chosen)
            delta=X[bi].astype(np.float64)-Y[bi,i].astype(np.float64)
            w=np.divide(.5/len(i)/len(x),d,out=np.zeros_like(d),where=d>0)
            GX[bi]+=delta*w[:,None]
            np.add.at(GY[bi],i,-delta*w[:,None])
            distances.extend(d.tolist())
    return d2.min(2),d2.min(1),gx,gy


def mst_reference(x, dist, assignment, group, alpha, upstream):
    """Validate selected edges against a minimum tree that includes all of them."""
    native=np.zeros(x.shape); exact=np.zeros(x.shape); means=[]
    for b,points in enumerate(x.astype(np.float64)):
        group_means=[]
        for start in range(0,len(points),group):
            p=points[start:start+group]
            edge=sorted((float(np.linalg.norm(p[i]-p[j])),i,j) for i in range(group) for j in range(i+1,group))
            def tree(required, allowed):
                parent=list(range(group))
                def find(i):
                    while parent[i]!=i:i=parent[i]
                    return i
                total=0.; count=0
                for d,i,j in [*required,*allowed]:
                    a,c=find(i),find(j)
                    if a!=c:
                        parent[c]=a;total+=d;count+=1
                    elif (d,i,j) in required:return np.inf
                    if count==group-1:break
                return total if count==group-1 else np.inf
            optimum=tree([],edge); mean=optimum/(group-1);group_means.append(mean)
            cut=float(np.float32(mean)*np.float32(alpha))
            required=[];seen=set()
            for j in range(start,start+group):
                a=int(assignment[b,j]); val=float(dist[b,j])
                if a==-1:
                    if val!=0:raise ValueError("unassigned row has nonzero penalty")
                    continue
                if not start<=a<start+group or a==j:raise ValueError("cross-group or self edge")
                u,v=sorted((j-start,a-start)); length=float(np.linalg.norm(points[j]-points[a]))
                if (u,v) in seen:raise ValueError("duplicate undirected edge")
                if not np.isclose(length,val,atol=2e-6,rtol=1e-4):
                    raise ValueError("penalty length mismatch")
                if not np.float32(length)>np.float32(cut):raise ValueError("strict threshold")
                seen.add((u,v));required.append((length,u,v))
                delta=points[j]-points[a];g=upstream[b,j]
                native[b,j]+=2*g*delta
                if length:
                    exact[b,j]+=g*delta/length
                    exact[b,a]-=g*delta/length
            legal=[(d,i,j) for d,i,j in edge if (i,j) not in seen and np.float32(d)<=np.float32(cut)]
            if not np.isclose(tree(required,legal),optimum,atol=2e-6,rtol=1e-4):
                raise ValueError("reported edges omit or contradict a valid minimum tree")
        means.append(np.mean(group_means))
    return means,native,exact

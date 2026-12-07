"""PV-SCALE sampling primitives. Importing this module never opens data."""
from dataclasses import dataclass
from hashlib import sha256

import numpy as np

COUNTS=(8192,16384,32768)
MASTER_SEED=2026120507


@dataclass(frozen=True)
class Faces:
    voxel: np.ndarray
    axis: np.ndarray
    side: np.ndarray
    centers: np.ndarray
    area: np.ndarray


def exposure(mask, affine, origin):
    """V1 face order: axis, negative then positive, then C-order voxel index."""
    mask=np.asarray(mask)
    A=np.asarray(affine,dtype=np.float64)
    o=np.asarray(origin,dtype=np.float64)
    if mask.ndim!=3 or mask.dtype!=bool or not mask.any():
        raise ValueError("require nonempty 3-D boolean mask")
    if A.shape!=(3,3) or o.shape!=(3,) or not np.isfinite(A).all() or not np.isfinite(o).all() or abs(np.linalg.det(A))<1e-9:
        raise ValueError("invalid physical frame")
    voxels,axes,sides=[],[],[]
    for axis in range(3):
        for side in (-1,1):
            exposure_mask=mask.copy()
            a=[slice(None)]*3
            b=[slice(None)]*3
            a[axis]=slice(None,-1) if side==1 else slice(1,None)
            b[axis]=slice(1,None) if side==1 else slice(None,-1)
            exposure_mask[tuple(a)] &= ~mask[tuple(b)]
            q=np.argwhere(exposure_mask).astype(np.int32)
            voxels.append(q)
            axes.append(np.full(len(q),axis,np.int8))
            sides.append(np.full(len(q),side,np.int8))
    voxel=np.concatenate(voxels)
    axis=np.concatenate(axes)
    side=np.concatenate(sides)
    pos=voxel.astype(np.float64)
    pos[np.arange(len(pos)),axis]+=.5*side
    face_area=np.array([np.linalg.norm(np.cross(A[(k+1)%3],A[(k+2)%3])) for k in range(3)])
    return Faces(voxel,axis,side,pos@A+o,face_area[axis])


def seed(case,role,family,stream):
    for token in (case,role,family,stream):
        if not token or "|" in token:
            raise ValueError("invalid seed token")
    message=f"PVScale|{MASTER_SEED}|{case}|{role}|{family}|{stream}"
    return int.from_bytes(sha256(message.encode("utf-8")).digest()[:8],"little")


def draw(faces,A,seed_value,n):
    """Draw all categorical IDs first, then all two-dimensional offsets once."""
    rng=np.random.Generator(np.random.PCG64(seed_value))
    ids=rng.choice(len(faces.area),n,p=faces.area/faces.area.sum())
    uv=rng.random((n,2))-.5
    xyz=faces.centers[ids].copy()
    for axis in range(3):
        sel=faces.axis[ids]==axis
        xyz[sel]+=uv[sel,0,None]*A[(axis+1)%3]+uv[sel,1,None]*A[(axis+2)%3]
    return xyz,ids,uv


def sample_G_nested(G,D,affine,origin,case,center,scale):
    """GEO evaluation-side sampling. D is read only after drawing, to label J."""
    center=np.asarray(center,dtype=np.float64)
    A=np.asarray(affine,dtype=np.float64)
    if center.shape!=(3,) or not np.isfinite(center).all() or not np.isfinite(scale) or scale<=0:
        raise ValueError("invalid frozen D-only frame")
    fs=exposure(G,A,origin)
    seed_value=seed(case,"G","R","primary")
    world,ids,uv=draw(fs,A,seed_value,COUNTS[-1])
    if np.asarray(D).dtype!=bool or D.shape!=G.shape or not D.any() or np.any(G&D):
        raise ValueError("invalid disjoint G/D reference")
    k=fs.axis[ids]
    side=fs.side[ids]
    voxel=fs.voxel[ids]
    other=voxel.copy()
    other[np.arange(len(other)),k]+=side
    valid=((other>=0)&(other<np.array(D.shape))).all(1)
    j=np.zeros(len(ids),bool)
    j[valid]=D[tuple(other[valid].T)]
    return dict(world=world,normalized=((world-center)/scale).astype(np.float32),face_ids=ids,
                uv=uv,face_voxel=voxel,face_axis=k,face_side=side,face_area_mm2=fs.area[ids],is_J=j),seed_value


def prefixes(master):
    if any(len(col)!=COUNTS[-1] for col in master.values()):
        raise ValueError("expected a complete 32K master")
    return {n:{k:v[:n] for k,v in master.items()} for n in COUNTS}

"""Isolated D-only provenance replay. No model, G/complete input, or file discovery."""
import ast
import gzip
import hashlib
import itertools
from pathlib import Path
import re
import numpy as np

SAMPLER_SHA256 = '6f487dca7457d56efa00b47caa468c148fdd24b51e6e461b5aa8437810cb5420'

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def file_sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''):
            h.update(b)
    return h.hexdigest()

def array_sha(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()

def surface(mask):
    require(mask.ndim == 3 and mask.dtype == np.bool_ and mask.any(), 'nonempty boolean D')
    q, axes, signs = [], [], []
    for axis in range(3):
        for sign in (-1, 1):
            a, b = [slice(None)] * 3, [slice(None)] * 3
            a[axis] = slice(None, -1) if sign == 1 else slice(1, None)
            b[axis] = slice(1, None) if sign == 1 else slice(None, -1)
            exposed = mask.copy()
            exposed[tuple(a)] &= ~mask[tuple(b)]
            coords = np.argwhere(exposed).astype(np.int32)
            q.append(coords)
            axes.append(np.full(len(coords), axis, np.int8))
            signs.append(np.full(len(coords), sign, np.int8))
    return np.concatenate(q), np.concatenate(axes), np.concatenate(signs)

def geometry(s, A, o):
    q, axis, sign = s
    p = q.astype(np.float64)
    p[np.arange(len(p)), axis] += .5 * sign
    centers = p @ A + o  # NRRD direction vectors are ROWS, as in frozen sampler.
    area = np.array([np.linalg.norm(np.cross(A[(a+1)%3], A[(a+2)%3])) for a in range(3)])
    normals = (np.linalg.inv(A)[:, axis].T * sign[:, None])
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    return centers, area[axis], normals

def sample(s, A, o):
    centers, w, normals = geometry(s, A, o)
    rng = np.random.default_rng(0)
    ids = rng.choice(len(w), 16384, p=w/w.sum())
    p = centers[ids].copy()
    uv = rng.random((16384, 2)) - .5
    for a in range(3):
        sel = s[1][ids] == a
        p[sel] += uv[sel, 0, None]*A[(a+1)%3] + uv[sel, 1, None]*A[(a+2)%3]
    return p, ids, uv, centers, w, normals

def frame(mask, A, o):
    mins, maxs = [], []
    for a in range(3):
        ids = np.where(mask.any(axis=tuple(k for k in range(3) if k != a)))[0]
        mins.append(ids[0]); maxs.append(ids[-1])
    world = np.array(list(itertools.product(*zip(mins, maxs)))) @ A + o if np.all(A == np.diag(np.diag(A))) else np.argwhere(mask) @ A + o
    lo, hi = world.min(0), world.max(0)
    center, scale = (lo+hi)/2, float(np.linalg.norm(hi-lo)/2)
    require(np.isfinite(scale) and scale > 0, 'nondegenerate D normalization')
    return center, scale

def read_D(path, expected_sha256):
    path = Path(path)
    require(file_sha(path) == expected_sha256, 'D payload SHA256')
    with path.open('rb') as f:
        require(f.readline().startswith(b'NRRD000'), 'NRRD magic')
        lines = []
        for _ in range(100):
            line = f.readline(2048)
            require(len(line) < 2048, 'bounded NRRD line')
            if not line.strip():
                break
            lines.append(line.decode('ascii').strip())
        else:
            raise ValueError('bounded NRRD header')
        fields = {k:v.strip() for k,v in (x.split(':',1) for x in lines if x and not x.startswith('#') and ':' in x)}
        require(fields['dimension'] == '3' and fields['encoding'] == 'gzip', 'frozen NRRD encoding')
        require(not any(k in fields for k in ('data file','byte skip','line skip')), 'embedded payload only')
        require(fields['type'] in ('int32','uint8'), 'frozen NRRD dtype')
        dt = np.dtype({'int32':'i4','uint8':'u1'}[fields['type']]).newbyteorder('<' if fields.get('endian','little') == 'little' else '>')
        shape = tuple(map(int,fields['sizes'].split()))
        require(len(shape) == 3 and min(shape) > 0 and np.prod(shape) <= 160000000, 'bounded NRRD shape')
        A = np.array([[float(x) for x in v.split(',')] for v in re.findall(r'\(([^)]+)\)', fields['space directions'])])
        o = np.array([float(x) for x in fields.get('space origin','(0,0,0)').strip('()').split(',')])
        require(A.shape == (3,3) and o.shape == (3,) and np.isfinite(A).all() and np.isfinite(o).all() and abs(np.linalg.det(A)) > 1e-9, 'physical affine')
        nbytes = int(np.prod(shape))*dt.itemsize
        with gzip.GzipFile(fileobj=f) as z:
            raw = z.read(nbytes+1)
    require(len(raw) == nbytes, 'exact NRRD payload length')
    D = np.asarray(np.frombuffer(raw,dtype=dt).reshape(shape,order='F') > .5, order='C')
    return D, A, o

def replay_arrays(D, A, o, frozen_center, frozen_scale, partial):
    """CPU reference; no labels/target enter this function. Returns only after byte identity."""
    A, o = np.asarray(A,np.float64), np.asarray(o,np.float64)
    center, scale = np.asarray(frozen_center,np.float64), float(frozen_scale)
    require(A.shape == (3,3) and o.shape == center.shape == (3,), 'affine/frame shape')
    require(np.isfinite(A).all() and np.isfinite(o).all() and np.isfinite(center).all() and np.isfinite(scale) and scale > 0 and abs(np.linalg.det(A)) > 1e-9, 'finite nonsingular affine/frame')
    require(partial.shape == (8192,3) and partial.dtype == np.float32 and np.isfinite(partial).all(), 'frozen FP32 input')
    s = surface(D)
    p, ids, uv, centers, areas, normals = sample(s,A,o)
    normalized = ((p-center)/scale).astype(np.float32)[:8192]
    require(normalized.tobytes() == np.ascontiguousarray(partial).tobytes(), 'D ordered FP32 bytes: no nearest-face fallback')
    recomputed_center, recomputed_scale = frame(D,A,o)
    q, axis, sign = s
    face_key = np.column_stack((q,axis,sign)).astype(np.int32)
    fov = (q[np.arange(len(q)),axis] == np.where(sign < 0, 0, np.asarray(D.shape)[axis]-1))
    selected = ids[:8192]
    return dict(row=np.arange(8192,dtype=np.int32), face_index=selected, face_key=face_key[selected], uv=uv[:8192], world=p[:8192], face_centers=centers, face_areas=areas, face_normals=normals, face_table=face_key, face_is_fov=fov, partial_sha256=array_sha(partial), face_table_sha256=array_sha(face_key), replay_count=16384, source='D_ONLY', normalization_delta=dict(center=(recomputed_center-center).tolist(),scale=recomputed_scale-scale), ordered_byte_match=True)

def replay_files(*, D_path, D_sha256, point_path, point_sha256, center, scale, sampler_path):
    require(file_sha(sampler_path) == SAMPLER_SHA256, 'original sampler bytes')
    require(file_sha(point_path) == point_sha256, 'point file SHA256')
    D, A, o = read_D(D_path,D_sha256)
    with np.load(point_path,allow_pickle=False) as z:
        require(set(z.files) == {'partial','implant'}, 'original point container')
        partial = z['partial']  # Never read implant array.
    return replay_arrays(D,A,o,center,scale,partial)

def verify_row_provenance(replay, face_key, rows):
    rows = np.asarray(rows)
    require(rows.ndim == 1 and rows.dtype.kind in 'iu' and np.all((rows >= 0)&(rows < 8192)), 'original input row indices')
    require(np.array_equal(replay['face_key'][rows],face_key), 'exact input-row face keys')

def frozen_sampler_functions(path):
    """Artificial tests only: extract pure original functions, no project module import."""
    require(file_sha(path) == SAMPLER_SHA256, 'frozen sampler hash')
    tree = ast.parse(Path(path).read_bytes())
    names = {'surface','face_geometry','sample','frame'}
    nodes = [n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    require(len(nodes) == len(names), 'original functions found')
    class Reader:
        @staticmethod
        def shifted_neighbor(mask,axis,sign):
            a,b=[slice(None)]*3,[slice(None)]*3
            a[axis]=slice(None,-1) if sign==1 else slice(1,None)
            b[axis]=slice(1,None) if sign==1 else slice(None,-1)
            return tuple(a),tuple(b)
    scope=dict(np=np,itertools=itertools,raw=Reader,guard=lambda:None)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),scope)
    return {name:scope[name] for name in names}

"""Phase kernels for CPR-P1 RT205 materialization. Imported by a separate controller."""
import hashlib
import math

import numpy as np


CACHE_KEYS = ("H", "Q", "P0", "parent_id")
FEATURE_SHAPE = (16384, 40)
PARENT_IDS = np.repeat(np.arange(256, dtype=np.int64), 32)
CONTINUOUS = np.array([i for i in range(72) if i not in (11, 12)])


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(array):
    return hashlib.sha256(array.tobytes()).hexdigest()


def checked_cache(path, expected):
    with np.load(path, allow_pickle=False) as cache:
        require(set(cache.files) == set(CACHE_KEYS), "cache visible-member contract")
        result = {key: cache[key] for key in CACHE_KEYS}
    for key, shape in zip(CACHE_KEYS, ((256,384),(256,3),(8192,3),(8192,)), strict=True):
        a = result[key]
        dtype = np.int64 if key == "parent_id" else np.float32
        require(a.shape == shape and a.dtype == dtype and np.isfinite(a).all(), f"cache shape {key}")
        require(digest(a) == expected[key], f"cache member SHA256 {key}")
    require(np.array_equal(result["parent_id"], PARENT_IDS), "parent-major order")
    return result


def replay_S(cache, model, torch, fc, device):
    """Exactly one cached FC call. The controller checks module state and RNG pre/post."""
    feat = torch.from_numpy(cache["H"].copy())[None].to(device)
    coarse = torch.from_numpy(cache["Q"].copy())[None].to(device)
    with torch.no_grad():
        output = fc.replay_fc(model, feat, coarse)
    value = output[0].detach().cpu().contiguous().numpy()
    require(value.shape == (8192,3) and value.dtype == np.float32
            and np.isfinite(value).all(), "S FC result contract")
    return value


def fit_H(rows, *, svd, gap_relative, rank_relative):
    """Full FP64 singular spectrum with reduced output matrices."""
    h = np.asarray(rows, dtype=np.float64)
    require(h.shape == (210*256,384) and np.isfinite(h).all(), "RT-only PCA root shape")
    mean = h.mean(axis=0)
    centered = h - mean

    def solve():
        u, singular, vh = svd(centered, full_matrices=False, lapack_driver="gesdd")
        del u
        axes = np.argmax(np.abs(vh[:32]), axis=1)
        signs = np.where(vh[np.arange(32), axes] < 0, -1, 1)
        return singular, vh[:32] * signs[:,None]

    require(0 < gap_relative < 1 and 0 < rank_relative < 1, "frozen PCA numerical checks")
    s, basis = solve()
    gap = float(s[31]-s[32])
    require(np.isfinite(s).all() and s[31] > rank_relative*s[0], "FEATURE_HOLD rank")
    repeated = False
    if gap <= gap_relative*s[0]:
        repeated = True
        s2, basis2 = solve()
        require(np.array_equal(s, s2) and np.array_equal(centered@basis.T, centered@basis2.T),
                "FEATURE_HOLD repeated projection")
    return dict(H_mean=mean, H_basis=basis, singular=s, gap_32_33=gap, repeated_projection=repeated)


def h_features(raw, h, transform):
    require(raw.shape == FEATURE_SHAPE and h.shape == (256,384), "feature case contract")
    projection = (np.asarray(h,dtype=np.float64)-transform["H_mean"]) @ transform["H_basis"].T
    feat = np.column_stack((raw,projection[np.tile(PARENT_IDS,2)]))
    require(np.isfinite(feat).all(), "nonfinite feature")
    return feat


def fit_normalization(cases, expected_cases=210):
    """Stable source-streamed population mean and variance."""
    count = 0
    mean, m2 = np.zeros(70), np.zeros(70)
    count_cases = 0
    for feat in cases:
        require(feat.shape == (16384,72) and np.isfinite(feat).all(), "fit feature shape")
        x = feat[:,CONTINUOUS]
        center = x.mean(0)
        dx = x-center
        n = len(x)
        total = count+n
        delta = center-mean
        mean += delta*(n/total)
        m2 += np.einsum("ij,ij->j",dx,dx)+delta**2*(count*n/total)
        count = total
        count_cases += 1
    require(count_cases == expected_cases, "normalization case budget")
    scale = np.sqrt(m2/count)
    scale[scale <= 1e-8] = 1.
    return mean,scale


def normalize(feat, mean, scale):
    out = feat.astype(np.float32)
    z = ((feat[:,CONTINUOUS]-mean)/scale).astype(np.float32)
    clipped = np.count_nonzero(np.abs(z)>10,axis=0)
    out[:,CONTINUOUS] = np.clip(z,-10,10)
    return out,clipped


def audit_labels(ids, arrays):
    """Independent reduction of frozen distances and selections. No NN search."""
    require(ids.shape == (8192,) and ids.dtype.kind == "i" and ids[0] == 0
            and (np.diff(ids)>0).all() and ids[-1] < 16384, "FPS membership contract")
    a,d1,de,dj = [arrays[k] for k in ("a","d1","dE","dJ")]
    require(all(x.shape == (16384,) and np.isfinite(x).all() and (x>=0).all()
                for x in (a,d1,de,dj)), "distance contract")
    require(np.array_equal(d1,np.minimum(de,dj)), "E/J distance union")
    line = float(np.sort(a[8192:])[7782]+.5)
    require(line == float(arrays["line"]), "risk line")
    risky = a>line
    supported = d1<=3
    safe = risky&~supported
    far = a>20
    for key,value in dict(r=risky,b=supported,y=safe,far20=far,b_E=de<=3,b_J=dj<=3).items():
        require(np.array_equal(arrays[key],value), f"label {key}")
    outside = np.ones(16384,bool)
    outside[ids] = False
    counts = [safe[ids].sum(),(~risky&outside).sum(),(~far&outside).sum(),(~risky&~far&outside).sum()]
    require(np.array_equal(counts,arrays["counts"]), "opportunity counts")
    rb = np.array([((risky==r)&(supported==b)).sum() for r in (False,True) for b in (False,True)])
    require(np.array_equal(rb,arrays["rb"]), "risk/support cross-tab")
    return dict(Y=int(counts[0]),L=int(counts[1]),M=int(counts[2]),y_outside=int(counts[3]),
                r_positive=int(risky.sum()),r_negative=int((~risky).sum()),
                b_positive=int(supported.sum()),b_negative=int((~supported).sum()))


def rt_support(rows):
    require(len(rows) == 210 and len({r["case_id"] for r in rows}) == 210, "RT210 contract")
    keys = ("Y","L","M","r_positive","r_negative","b_positive","b_negative")
    by_source = {}
    for r in rows:
        sums = by_source.setdefault(r["source_id"],dict.fromkeys(keys,0))
        sums["cases"] = sums.get("cases",0)+1
        for k in keys:
            sums[k] += r[k]
    require(len(by_source) == 42 and all(x["cases"] == 5 for x in by_source.values()), "RT source grouping")
    counts = dict(YL=sum(x["Y"]>=20 and x["L"]>=20 for x in by_source.values()),
                  r=sum(min(x["r_positive"],x["r_negative"])>=20 for x in by_source.values()),
                  b=sum(min(x["b_positive"],x["b_negative"])>=20 for x in by_source.values()))
    required = {k:math.ceil(frac*82*len(rows)) for k,frac in (("Y",.90),("L",.95),("M",.99))}
    capacity = {k:sum(min(409,x[k]) for x in rows) for k in required}
    return dict(source_support=counts,necessary_cap=capacity,required_cap=required,
                source_counts=by_source,passed=all(x>=30 for x in counts.values())
                 and all(capacity[k]>=required[k] for k in required))

def reference_case(row, pilot, reader, metrics):
    """Use the audited A1/A2 rebuild on the bound supervision pair only."""
    return pilot.geometry(row, pilot.raw_reader(reader), pilot.load_source(metrics,"rt205_geometry"))


def visible_case(partial, cache, replay, *, frame, fps, timing):
    """Build visible features from the D-only projection and frozen two-donor output."""
    require(partial.shape==(8192,3) and partial.dtype==np.float32
            and np.isfinite(partial).all(), "D-only input")
    require(replay.shape==(8192,3) and replay.dtype==np.float32
            and np.isfinite(replay).all(), "bound S output")
    points=np.concatenate((cache["P0"],replay)).astype(np.float64)
    u,bones,ids=timing.geometry_features(points,partial,frame["scale"],np.asarray(frame["center"]),fps)
    x=timing.features(points,u,bones,cache["Q"],ids,frame["scale"])
    timing.verify_neighbors(x,u,bones,np.linspace(0,len(u)-1,24,dtype=np.int64))
    return dict(world=u,F=ids,G30_D10=x,H_parent=cache["H"])


def supervision_case(world, ids, reference, timing):
    """Read only F/world and the reference arrays inside the supervision phase."""
    a1,a2,tags=[reference[k] for k in ("A1","A2","A1_is_J")]
    require(len(a2)==4*len(a1) and tags.any() and (~tags).any(), "reference E/J partition")
    labels=timing.labels(world,a1,a2,tags,ids)
    alternative=timing.labels(world,a1,a2,tags,ids,reverse=True)
    for key,val in labels.items():
        if val.dtype.kind=="f":
            np.testing.assert_allclose(val,alternative[key],rtol=1e-12,atol=0)
        else:
            np.testing.assert_array_equal(val,alternative[key])
    audit_labels(ids,labels)
    return labels

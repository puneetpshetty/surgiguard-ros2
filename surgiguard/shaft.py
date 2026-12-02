"""Offline 3D capsule distance and interval audit; all geometry in SI units."""
from dataclasses import dataclass
import numpy as np


def _vec(x):
    a = np.asarray(x, dtype=float)
    if a.shape != (3,) or not np.all(np.isfinite(a)):
        raise ValueError('expected finite 3D vector')
    return a


def segment_distance(a, b, c, d):
    """Minimum Euclidean distance between two closed 3D segments."""
    a, b, c, d = map(_vec, (a, b, c, d))
    u, v, w = b-a, d-c, a-c
    uu, vv, uv = float(u@u), float(v@v), float(u@v)
    uw, vw = float(u@w), float(v@w)
    def clip(x): return float(np.clip(x, 0., 1.))
    candidates = [(s, clip((vw+s*uv)/vv) if vv else 0.) for s in (0.,1.)]
    candidates += [(clip((t*uv-uw)/uu) if uu else 0., t) for t in (0.,1.)]
    # Solve the unconstrained least-squares problem with SVD, including parallel cases.
    st = np.linalg.lstsq(np.column_stack((u,-v)), -w, rcond=None)[0]
    if np.all((st >= 0.) & (st <= 1.)):
        candidates.append(tuple(st))
    return min(float(np.linalg.norm(w+s*u-t*v)) for s,t in candidates)


def capsule_clearance(a,b,c,d,radius_a,radius_b):
    if not np.all(np.isfinite([radius_a,radius_b])) or min(radius_a,radius_b)<0:
        raise ValueError('invalid capsule radius')
    return segment_distance(a,b,c,d)-radius_a-radius_b


@dataclass(frozen=True)
class IntervalAudit:
    sampled_min: float
    lower_bound: float
    sample_count: int


def interval_audit(start, end, radius_a, radius_b, subdivisions=16, uncertainty=0.):
    """Bound minimum clearance for linearly moving capsule endpoints.

    start/end each hold [a,b,c,d]. A nonnegative uncertainty is a supplied
    total geometric error bound, not an estimated probability. A negative
    lower bound is possible contact, not necessarily observed collision.
    """
    x,y=np.asarray(start,float),np.asarray(end,float)
    if x.shape!=(4,3) or y.shape!=(4,3) or not np.all(np.isfinite([x,y])):
        raise ValueError('expected four finite 3D endpoints per frame')
    if not isinstance(subdivisions,(int,np.integer)) or subdivisions<1 or not np.isfinite(uncertainty) or uncertainty<0:
        raise ValueError('invalid subdivision count or uncertainty')
    delta=y-x
    movement=np.linalg.norm(delta,axis=1)
    lipschitz=max(movement[:2])+max(movement[2:])
    sampled=min(capsule_clearance(*(x+t*delta),radius_a,radius_b) for t in np.linspace(0.,1.,subdivisions+1))
    return IntervalAudit(sampled,sampled-lipschitz/(2*subdivisions)-uncertainty,subdivisions+1)

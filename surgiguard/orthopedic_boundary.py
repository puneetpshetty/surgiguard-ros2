"""Synthetic planar orthopedic boundary primitives, SI units."""
import math


def _vector(values):
    v = tuple(float(x) for x in values)
    if len(v) != 3 or not all(math.isfinite(x) for x in v):
        raise ValueError("expected finite Cartesian three-vector")
    return v


def plane_clearance(position_m, plane_point_m, inward_normal, *, tool_radius_m=0.):
    """Signed sphere-to-plane clearance; positive is the allowed half-space.

    The plane is infinite and static; the normal need not be unit length.
    This is geometric screening, not native collision or clinical safety.
    """
    p, q, n = map(_vector, (position_m, plane_point_m, inward_normal))
    if not math.isfinite(tool_radius_m) or tool_radius_m < 0:
        raise ValueError("invalid tool radius")
    scale = max(map(abs, n))
    if scale == 0:
        raise ValueError("zero normal")
    n = tuple(x / scale for x in n)
    norm = math.hypot(*n)
    d = math.fsum((a-b)*(c/norm) for a,b,c in zip(p,q,n)) - tool_radius_m
    if not math.isfinite(d):
        raise ValueError("nonfinite clearance")
    return d

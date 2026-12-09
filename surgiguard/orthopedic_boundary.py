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


def project_plane_velocity(position_m, velocity_m_s, plane_point_m, inward_normal,
                           *, dt_s, tool_radius_m=0.):
    """Limit outward normal speed to available clearance per sample.

    Preserve tangential and inward motion. Already penetrating tools may
    recover but cannot move farther outward. Static plane, constant velocity
    over one step; no native controller or clinical safety guarantee.
    """
    v = _vector(velocity_m_s)
    n = _vector(inward_normal)
    if not math.isfinite(dt_s) or dt_s <= 0:
        raise ValueError("invalid timestep")
    d = plane_clearance(position_m, plane_point_m, n,
                        tool_radius_m=tool_radius_m)
    scale = max(map(abs, n))
    n = tuple(x / scale for x in n)
    norm = math.hypot(*n)
    n = tuple(x / norm for x in n)
    vn = math.fsum(a*b for a,b in zip(v,n))
    if not math.isfinite(vn):
        raise ValueError("nonfinite normal velocity")
    lower = -max(0., d) / dt_s
    if vn >= lower:
        return v
    correction = lower - vn
    return _vector(a + correction*b for a,b in zip(v,n))

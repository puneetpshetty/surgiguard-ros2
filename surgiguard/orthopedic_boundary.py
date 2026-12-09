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


def project_plane_velocities(position_m, velocity_m_s, planes, *, dt_s,
                             tool_radius_m=0., max_iterations=200, tolerance_m_s=1e-10):
    """Dykstra projection onto simultaneous static half-space speed limits.

    Each plane is (point, inward normal). Zero velocity is feasible under
    the non-worsening penetration policy. Raise on nonconvergence rather
    than return an unchecked command. Offline synthetic geometry only.
    """
    v = _vector(velocity_m_s)
    p = _vector(position_m)
    if not math.isfinite(dt_s) or dt_s <= 0:
        raise ValueError("invalid timestep")
    if not math.isfinite(tool_radius_m) or tool_radius_m < 0:
        raise ValueError("invalid tool radius")
    if type(max_iterations) is not int or max_iterations < 1:
        raise ValueError("invalid iteration limit")
    if not math.isfinite(tolerance_m_s) or tolerance_m_s <= 0:
        raise ValueError("invalid tolerance")
    constraints = []
    for point, normal in planes:
        n = _vector(normal)
        d = plane_clearance(p, point, n, tool_radius_m=tool_radius_m)
        scale = max(map(abs, n))
        n = tuple(x / scale for x in n)
        norm = math.hypot(*n)
        constraints.append((tuple(x / norm for x in n), -max(0., d) / dt_s))
    corrections = [(0., 0., 0.) for _ in constraints]
    for _ in range(max_iterations):
        old = v
        for i, (n, lower) in enumerate(constraints):
            y = _vector(a+b for a,b in zip(v, corrections[i]))
            delta = max(0., lower - math.fsum(a*b for a,b in zip(y,n)))
            v = _vector(a+delta*b for a,b in zip(y,n))
            corrections[i] = _vector(a-b for a,b in zip(y,v))
        if (math.dist(old, v) <= tolerance_m_s and
                all(math.fsum(a*b for a,b in zip(v,n)) >= lower-tolerance_m_s
                    for n,lower in constraints)):
            return v
    raise RuntimeError("multi-plane projection did not converge")


def boundary_trajectory(*, initial_m=(.03,.03,0.), command_m_s=(-.04,-.03,.01),
                        dt_s=.01, steps=100, tool_radius_m=.005):
    """Matched constant-command corner experiment, sampled in SI units.

    Compare independent unconstrained and projected spherical tool paths.
    Static orthogonal planes; no native dynamics or clinical safety claim.
    """
    initial, command = map(_vector, (initial_m, command_m_s))
    if type(steps) is not int or steps < 1:
        raise ValueError("invalid step count")
    if not math.isfinite(dt_s) or dt_s <= 0:
        raise ValueError("invalid timestep")
    planes = (((0.,0.,0.), (1.,0.,0.)), ((0.,0.,0.), (0.,1.,0.)))
    def clearance(p):
        return min(plane_clearance(p, q, n, tool_radius_m=tool_radius_m)
                   for q,n in planes)
    raw = constrained = initial
    rows = []
    raw_min = projected_min = clearance(initial)
    squared_error = 0.
    for k in range(steps):
        velocity = project_plane_velocities(constrained, command, planes,
                    dt_s=dt_s, tool_radius_m=tool_radius_m)
        raw = _vector(a+dt_s*b for a,b in zip(raw,command))
        constrained = _vector(a+dt_s*b for a,b in zip(constrained,velocity))
        cr, cp = clearance(raw), clearance(constrained)
        raw_min, projected_min = min(raw_min,cr), min(projected_min,cp)
        distortion = math.dist(command, velocity)
        squared_error += distortion**2
        rows.append(((k+1)*dt_s, raw, constrained, velocity, cr, cp))
    return rows, dict(samples=steps, raw_min_clearance_m=raw_min,
                      projected_min_clearance_m=projected_min,
                      command_distortion_rmse_m_s=math.sqrt(squared_error/steps))


def boundary_evidence(*, source_sha, initial_m=(.03,.03,0.),
                      command_m_s=(-.04,-.03,.01), dt_s=.01,
                      steps=100, tool_radius_m=.005):
    """Serialize matched synthetic corner telemetry and metrics from one run."""
    import csv
    import io
    import json
    import re

    if not isinstance(source_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        raise ValueError("expected full lowercase source SHA")
    protocol = dict(initial_m=_vector(initial_m), command_m_s=_vector(command_m_s),
                    dt_s=dt_s, steps=steps, tool_radius_m=tool_radius_m)
    rows, metrics = boundary_trajectory(**protocol)
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["time_s", *[f"{kind}_{axis}_m" for kind in ("raw", "projected")
                                 for axis in "xyz"],
                     *[f"projected_v{axis}_m_s" for axis in "xyz"],
                     "raw_clearance_m", "projected_clearance_m"])
    for t, raw, projected, velocity, cr, cp in rows:
        row = (t, *raw, *projected, *velocity, cr, cp)
        if not all(math.isfinite(v) for v in row):
            raise ValueError("nonfinite telemetry")
        writer.writerow(row)
    summary = dict(schema_version=1, source_sha=source_sha,
                   provenance="caller_asserted", model="synthetic_orthogonal_corner",
                   protocol=protocol, metrics=metrics)
    return stream.getvalue(), json.dumps(summary, sort_keys=True, allow_nan=False) + "\n"

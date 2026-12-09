"""Synthetic unilateral Kelvin-Voigt indentation law, not biological tissue."""
from math import isfinite


def indentation_force(depth_m, velocity_m_s, *, stiffness_N_m=80., damping_N_s_m=.4):
    """Return compressive reaction magnitude in N; positive velocity indents.

    No adhesion, puncture, cutting, or coupling to the robot is modeled.
    """
    if not all(isfinite(x) for x in (depth_m, velocity_m_s, stiffness_N_m, damping_N_s_m)):
        raise ValueError("nonfinite indentation parameter")
    if stiffness_N_m <= 0 or damping_N_s_m < 0:
        raise ValueError("invalid surrogate coefficients")
    if depth_m <= 0:
        return 0.
    force = stiffness_N_m * depth_m + damping_N_s_m * velocity_m_s
    if not isfinite(force):
        raise ValueError("nonfinite reaction")
    return max(0., force)


def indentation_cycle(*, peak_depth_m=.002, speed_m_s=.01, steps=100,
                      stiffness_N_m=80., damping_N_s_m=.4):
    """Prescribed triangular indentation; return SI telemetry and signed work.

    Each interval uses midpoint quadrature with its own signed velocity,
    avoiding ambiguous velocity at the reversal. No native robot coupling.
    """
    if (not all(isfinite(x) and x > 0 for x in (peak_depth_m, speed_m_s))
            or type(steps) is not int or steps < 1):
        raise ValueError("invalid indentation trajectory")
    dx = peak_depth_m / steps
    dt = dx / speed_m_s
    if not isfinite(dt) or dt <= 0 or dx <= 0:
        raise ValueError("invalid trajectory resolution")
    rows = []
    work = 0.
    for phase, sign in (("loading", 1), ("unloading", -1)):
        for i in range(steps):
            depth = dx * (i + .5 if sign == 1 else steps - i - .5)
            velocity = sign * speed_m_s
            force = indentation_force(depth, velocity,
                                      stiffness_N_m=stiffness_N_m,
                                      damping_N_s_m=damping_N_s_m)
            work += force * sign * dx
            time = (len(rows) + .5) * dt
            if not isfinite(work) or not isfinite(time):
                raise ValueError("nonfinite trajectory telemetry")
            rows.append((phase, time, depth, velocity, force, work))
    return rows, work


def puncture_step(depth_m, velocity_m_s, *, punctured=False,
                  threshold_N=.12, resistance_N=.04,
                  stiffness_N_m=80., damping_N_s_m=.4):
    """Return (compressive reaction N, irreversible puncture flag).

    Synthetic single-site state, supplied by caller; no healing or native
    coupling. Threshold is evaluated on advancing contact only. After
    puncture, resistance is constant during advance and zero on withdrawal.
    """
    if (type(punctured) is not bool
            or not all(isfinite(x) for x in (threshold_N, resistance_N))
            or not 0 <= resistance_N < threshold_N):
        raise ValueError("invalid puncture parameters")
    elastic = indentation_force(depth_m, velocity_m_s,
                                stiffness_N_m=stiffness_N_m,
                                damping_N_s_m=damping_N_s_m)
    if depth_m <= 0:
        return 0., punctured
    if not punctured and velocity_m_s > 0 and elastic >= threshold_N:
        punctured = True
    if punctured:
        return (resistance_N if velocity_m_s > 0 else 0.), True
    return elastic, False


def puncture_cycle(*, peak_depth_m=.002, speed_m_s=.01, steps=100,
                   threshold_N=.12, resistance_N=.04,
                   stiffness_N_m=80., damping_N_s_m=.4):
    """Sample a triangular trajectory with persistent single-site state.

    Return (rows, event_index, signed_work_J). Rows extend indentation_cycle
    telemetry with a punctured flag. Event index is zero-based or None.
    Midpoint detection is sampled, not an exact crossing or fracture model.
    """
    trajectory, _ = indentation_cycle(
        peak_depth_m=peak_depth_m, speed_m_s=speed_m_s, steps=steps,
        stiffness_N_m=stiffness_N_m, damping_N_s_m=damping_N_s_m)
    dx = peak_depth_m / steps
    rows, event, state, work = [], None, False, 0.
    for phase, time, depth, velocity, _, _ in trajectory:
        force, new_state = puncture_step(
            depth, velocity, punctured=state, threshold_N=threshold_N,
            resistance_N=resistance_N, stiffness_N_m=stiffness_N_m,
            damping_N_s_m=damping_N_s_m)
        if new_state and not state:
            event = len(rows)
        state = new_state
        work += force * (dx if velocity > 0 else -dx)
        if not isfinite(work):
            raise ValueError("nonfinite puncture work")
        rows.append((phase, time, depth, velocity, force, work, state))
    return rows, event, work


def suture_tension(length_m, velocity_m_s, *, rest_length_m=.02,
                   stiffness_N_m=50., damping_N_s_m=.1):
    """Return tensile magnitude in N for a prescribed synthetic filament.

    Positive velocity increases length. Slack carries no force; shortening
    cannot produce compression. No knot, rupture, tissue or robot coupling.
    """
    if not all(isfinite(x) for x in (length_m, velocity_m_s, rest_length_m,
                                     stiffness_N_m, damping_N_s_m)):
        raise ValueError("nonfinite suture parameter")
    if length_m < 0 or rest_length_m <= 0 or stiffness_N_m <= 0 or damping_N_s_m < 0:
        raise ValueError("invalid suture parameter")
    if length_m <= rest_length_m:
        return 0.
    tension = stiffness_N_m * (length_m - rest_length_m) + damping_N_s_m * velocity_m_s
    if not isfinite(tension):
        raise ValueError("nonfinite suture tension")
    return max(0., tension)


def suture_cycle(*, start_length_m=.018, peak_length_m=.024,
                 speed_m_s=.01, steps=120, rest_length_m=.02,
                 stiffness_N_m=50., damping_N_s_m=.1):
    """Return midpoint tensile telemetry and net signed work in joules.

    Rows: phase, time_s, length_m, velocity_m_s, tension_N, work_J.
    Prescribed triangular length, not a native filament simulation.
    """
    if (not all(isfinite(x) for x in (start_length_m, peak_length_m, speed_m_s))
            or not 0 <= start_length_m < peak_length_m or speed_m_s <= 0
            or type(steps) is not int or steps < 1):
        raise ValueError("invalid suture trajectory")
    dx = (peak_length_m - start_length_m) / steps
    dt = dx / speed_m_s
    if dx <= 0 or dt <= 0 or not isfinite(dt):
        raise ValueError("invalid trajectory resolution")
    rows, work = [], 0.
    for phase, sign in (("loading", 1), ("unloading", -1)):
        for i in range(steps):
            length = start_length_m + dx * (i + .5 if sign > 0 else steps - i - .5)
            velocity = sign * speed_m_s
            force = suture_tension(length, velocity, rest_length_m=rest_length_m,
                                   stiffness_N_m=stiffness_N_m, damping_N_s_m=damping_N_s_m)
            work += force * sign * dx
            time = (len(rows) + .5) * dt
            if not isfinite(work) or not isfinite(time):
                raise ValueError("nonfinite suture telemetry")
            rows.append((phase, time, length, velocity, force, work))
    return rows, work


def suture_evidence(*, source_sha, start_length_m=.018, peak_length_m=.024,
                    speed_m_s=.01, steps=120, rest_length_m=.02,
                    stiffness_N_m=50., damping_N_s_m=.1):
    """Return deterministic CSV and JSON strings for an analytical cycle."""
    import csv
    import io
    import json
    import re
    if not isinstance(source_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        raise ValueError("expected full lowercase source SHA")
    protocol = dict(start_length_m=start_length_m, peak_length_m=peak_length_m,
                    speed_m_s=speed_m_s, steps=steps, rest_length_m=rest_length_m,
                    stiffness_N_m=stiffness_N_m, damping_N_s_m=damping_N_s_m)
    rows, work = suture_cycle(**protocol)
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("phase", "time_s", "length_m", "velocity_m_s", "tension_N", "work_J"))
    writer.writerows(rows)
    summary = dict(schema_version=1, evidence_type="synthetic_analytical",
                   source_sha=source_sha, protocol=protocol, sample_count=len(rows),
                   peak_tension_N=max(row[4] for row in rows),
                   net_work_J=work)
    return stream.getvalue(), json.dumps(summary, sort_keys=True, allow_nan=False) + "\n"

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

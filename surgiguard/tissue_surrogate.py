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

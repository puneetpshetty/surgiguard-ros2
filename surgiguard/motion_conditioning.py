"""Offline Cartesian velocity conditioning; SI units, no safety guarantee."""
import math


def condition_velocity(command_m_s, previous_m_s, *, dt_s, cutoff_hz, scale):
    """One causal first-order low-pass step followed by uniform motion scaling.

    previous_m_s is the unscaled filter state; return (state, scaled command).
    The caller owns initialization and must apply existing safety gates downstream.
    """
    command = tuple(float(v) for v in command_m_s)
    previous = tuple(float(v) for v in previous_m_s)
    if len(command) != 3 or len(previous) != 3:
        raise ValueError("expected three Cartesian velocity components")
    if not all(math.isfinite(v) for v in (*command, *previous, dt_s, cutoff_hz, scale)):
        raise ValueError("nonfinite input")
    if dt_s <= 0 or cutoff_hz <= 0 or not 0 <= scale <= 1:
        raise ValueError("invalid filter protocol")
    alpha = -math.expm1(-2 * math.pi * cutoff_hz * dt_s)
    state = tuple((1-alpha)*p + alpha*c for p, c in zip(previous, command))
    return state, tuple(scale*v for v in state)

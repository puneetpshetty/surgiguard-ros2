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


def sinusoidal_response(*, frequency_hz, dt_s, cutoff_hz, scale,
                        samples_per_cycle, settle_cycles=20, measure_cycles=5):
    """Estimate sampled steady-state gain and phase delay for unit X velocity.

    Frequency and timestep must define an integer cycle. Delay is phase delay
    in seconds, not group delay. Zero scaled output has undefined phase.
    """
    if not all(math.isfinite(v) for v in (frequency_hz, dt_s, cutoff_hz, scale)):
        raise ValueError("nonfinite protocol")
    if frequency_hz <= 0 or dt_s <= 0:
        raise ValueError("invalid frequency or timestep")
    for count, minimum in ((samples_per_cycle, 3), (settle_cycles, 0),
                           (measure_cycles, 1)):
        if type(count) is not int or count < minimum:
            raise ValueError("invalid cycle count")
    if not math.isclose(frequency_hz * dt_s * samples_per_cycle, 1.0,
                        rel_tol=1e-10, abs_tol=0.0):
        raise ValueError("protocol must sample complete cycles")
    state = (0., 0., 0.)
    sin_sum = cos_sum = 0.
    n = samples_per_cycle * measure_cycles
    for i in range(samples_per_cycle * settle_cycles + n):
        angle = 2 * math.pi * (i % samples_per_cycle) / samples_per_cycle
        s, c = math.sin(angle), math.cos(angle)
        state, output = condition_velocity((s, 0., 0.), state, dt_s=dt_s,
                                           cutoff_hz=cutoff_hz, scale=scale)
        if i >= samples_per_cycle * settle_cycles:
            sin_sum += state[0] * s
            cos_sum += state[0] * c
    gain = 2 * math.hypot(sin_sum, cos_sum) / n
    delay = -math.atan2(cos_sum, sin_sum) / (2 * math.pi * frequency_hz)
    return {"filter_gain": gain, "output_gain": scale * gain,
            "filter_phase_delay_s": delay,
            "output_phase_delay_s": delay if scale > 0 else None,
            "measurement_samples": n}

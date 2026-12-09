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


def mixed_motion_response(*, dt_s=.005, cutoff_hz=2., scale=.25,
                          voluntary_hz=1., tremor_hz=10.,
                          voluntary_m_s=.02, tremor_m_s=.004,
                          window_s=1., settle_windows=10, measure_windows=5,
                          _sample_callback=None):
    """Matched same-axis two-tone experiment with coherent projection.

    Report unscaled component gains and scaled tracking RMSE against the
    intended velocity. Synthetic inputs only; no native controller coupling.
    """
    values = (dt_s, cutoff_hz, scale, voluntary_hz, tremor_hz,
              voluntary_m_s, tremor_m_s, window_s)
    if not all(math.isfinite(v) for v in values):
        raise ValueError("nonfinite protocol")
    if not (dt_s > 0 and window_s > 0 and 0 < voluntary_hz < tremor_hz
            < .5 / dt_s and voluntary_m_s > 0 and tremor_m_s > 0):
        raise ValueError("invalid two-tone protocol")
    for count, minimum in ((settle_windows, 0), (measure_windows, 1)):
        if type(count) is not int or count < minimum:
            raise ValueError("invalid window count")
    n = round(window_s / dt_s)
    if n < 3 or not math.isclose(n * dt_s, window_s, rel_tol=1e-10):
        raise ValueError("nonintegral sample window")
    for hz in (voluntary_hz, tremor_hz):
        cycles = hz * window_s
        if round(cycles) < 1 or not math.isclose(cycles, round(cycles), rel_tol=1e-10):
            raise ValueError("noncoherent tone")
    state = (0., 0., 0.)
    projections = [0., 0., 0., 0.]
    raw_error = filtered_error = 0.
    total = n * measure_windows
    for i in range(n * settle_windows + total):
        t = (i % n) * dt_s
        a, b = (2 * math.pi * hz * t for hz in (voluntary_hz, tremor_hz))
        intended = voluntary_m_s * math.sin(a)
        noise = tremor_m_s * math.sin(b)
        state, output = condition_velocity((intended + noise, 0., 0.), state,
                                           dt_s=dt_s, cutoff_hz=cutoff_hz, scale=scale)
        if i >= n * settle_windows:
            for j, basis in enumerate((math.sin(a), math.cos(a), math.sin(b), math.cos(b))):
                projections[j] += state[0] * basis
            if _sample_callback is not None:
                _sample_callback((i * dt_s, intended, noise, state[0], output[0]))
            raw_error += (scale * noise) ** 2
            filtered_error += (output[0] - scale * intended) ** 2
    return {"voluntary_gain": 2 * math.hypot(*projections[:2]) / (total * voluntary_m_s),
            "tremor_gain": 2 * math.hypot(*projections[2:]) / (total * tremor_m_s),
            "raw_tracking_rmse_m_s": math.sqrt(raw_error / total),
            "filtered_tracking_rmse_m_s": math.sqrt(filtered_error / total),
            "measurement_samples": total}


def motion_evidence(*, source_sha, dt_s=.005, cutoff_hz=2., scale=.25,
                    voluntary_hz=1., tremor_hz=10., voluntary_m_s=.02,
                    tremor_m_s=.004, window_s=1., settle_windows=10,
                    measure_windows=5):
    """Return deterministic CSV and JSON from the same synthetic benchmark run."""
    import csv
    import io
    import json
    import re

    if not isinstance(source_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        raise ValueError("expected full lowercase source SHA")
    protocol = dict(dt_s=dt_s, cutoff_hz=cutoff_hz, scale=scale,
                    voluntary_hz=voluntary_hz, tremor_hz=tremor_hz,
                    voluntary_m_s=voluntary_m_s, tremor_m_s=tremor_m_s,
                    window_s=window_s, settle_windows=settle_windows,
                    measure_windows=measure_windows)
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("time_s", "intended_m_s", "tremor_m_s",
                     "filtered_unscaled_m_s", "output_m_s"))

    def record(row):
        if not all(math.isfinite(v) for v in row):
            raise ValueError("nonfinite telemetry")
        writer.writerow(row)

    metrics = mixed_motion_response(**protocol, _sample_callback=record)
    summary = dict(schema_version=1, source_sha=source_sha,
                   provenance="caller_asserted", model="synthetic_two_tone",
                   protocol=protocol, metrics=metrics)
    return stream.getvalue(), json.dumps(summary, sort_keys=True, allow_nan=False) + "\n"

"""Scalar simulated haptic cue; not a hardware interface or passivity guarantee."""
import math

def haptic_step(previous_N, contact_N, dt_s, *, gain=1., limit_N=.12, slew_N_s=.6):
    """Opposing scalar cue in newtons, with amplitude and slew bounds."""
    values=(previous_N,contact_N,dt_s,gain,limit_N,slew_N_s)
    if not all(math.isfinite(x) for x in values) or contact_N<0 or gain<0 or min(dt_s,limit_N,slew_N_s)<=0 or not -limit_N<=previous_N<=0:
        raise ValueError("invalid simulated haptic state")
    target=-min(limit_N,gain*contact_N)
    delta=max(-slew_N_s*dt_s,min(slew_N_s*dt_s,target-previous_N))
    return max(-limit_N,min(0.,previous_N+delta))

def trace_cue(contact_N, dt_s):
    """Replay measured normal magnitudes at physics rate, starting at zero."""
    previous = 0.
    result = []
    for force in contact_N:
        previous = haptic_step(previous, force, dt_s)
        result.append(previous)
    return result

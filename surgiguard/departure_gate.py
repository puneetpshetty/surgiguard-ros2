"""Observation-driven departure gate for a single transient obstruction.

This is a task-specific supervisory interlock, not a general motion planner.
It requires an observed departure and return of a known obstacle. It does
not use the simulation's future trajectory or dropout schedule.
"""
from dataclasses import dataclass
import numpy as np

@dataclass
class DepartureGate:
    excursion_m:float=.015
    return_m:float=.0025
    settle_s:float=.25
    max_age_s:float=.08
    anchor:object=None
    last_stamp:float=-1.
    displaced:bool=False
    stable_since:object=None
    opened:bool=False
    opened_at:object=None

    def update(self,t,estimate):
        """Consume a timestamped observation reconstructed from its estimate."""
        _,_,predicted,velocity,age=estimate
        stamp=float(t-age)
        p=np.asarray(predicted,float)-float(age)*np.asarray(velocity,float)
        if p.shape!=(2,3) or not np.isfinite(p).all() or not np.isfinite([t,age]).all() or age<0:
            raise ValueError("invalid obstacle observation")
        if self.opened:return True
        if age>self.max_age_s:
            self.stable_since=None
            return False
        if stamp<=self.last_stamp+1e-9:return False
        # A data gap cannot count as observed settling time.
        if stamp-self.last_stamp>.10:self.stable_since=None
        self.last_stamp=stamp
        if self.anchor is None:
            self.anchor=p.copy()
            return False
        displacement=float(np.linalg.norm(p[0]-self.anchor[0]))
        if displacement>=self.excursion_m:self.displaced=True
        if not self.displaced or displacement>self.return_m:
            self.stable_since=None
            return False
        if self.stable_since is None:self.stable_since=stamp
        if stamp-self.stable_since>=self.settle_s:
            self.opened=True;self.opened_at=float(t)
        return self.opened

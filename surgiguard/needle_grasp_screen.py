"""Planar, quasi-static synthetic pinch screen; not a physical grasp model."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class PinchResult:
    left_tangent_N: float
    right_tangent_N: float
    capacity_per_contact_N: float
    margin_N: float

    @property
    def feasible(self) -> bool:
        return self.margin_N >= 0.0


def screen_pinch(*, separation_m: float, normal_per_contact_N: float,
                 friction: float, tangential_load_N: float,
                 moment_Nm: float) -> PinchResult:
    """Resolve two opposing contacts at x=+/-separation/2.

    Positive contact reactions oppose the applied tangent load. The signed
    moment determines the reaction imbalance. Assumes equal prescribed
    normal forces, point contacts and no normal external load or dynamics.
    """
    values = (separation_m, normal_per_contact_N, friction,
              tangential_load_N, moment_Nm)
    if not all(isfinite(v) for v in values):
        raise ValueError("inputs must be finite")
    if separation_m <= 0 or normal_per_contact_N < 0 or friction < 0:
        raise ValueError("invalid contact parameters")
    imbalance = moment_Nm / separation_m
    left = tangential_load_N / 2 - imbalance
    right = tangential_load_N / 2 + imbalance
    capacity = friction * normal_per_contact_N
    margin = capacity - max(abs(left), abs(right))
    if not all(isfinite(v) for v in (left, right, capacity, margin)):
        raise ValueError("nonfinite derived contact reaction")
    return PinchResult(left, right, capacity, margin)

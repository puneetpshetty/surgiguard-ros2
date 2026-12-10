"""Ideal rectified stereo geometry; metres and pixels, synthetic only."""
import math


def _finite(values, count):
    v = tuple(float(x) for x in values)
    if len(v) != count or not all(math.isfinite(x) for x in v):
        raise ValueError("invalid finite vector")
    return v


def _intrinsics(fx, fy, cx, cy, baseline_m):
    fx, fy, cx, cy, b = _finite((fx, fy, cx, cy, baseline_m), 5)
    if min(fx, fy, b) <= 0:
        raise ValueError("positive focal lengths and baseline required")
    return fx, fy, cx, cy, b


def project_stereo(point_m, *, fx, fy, cx, cy, baseline_m):
    """Left camera frame, right camera translated +X, parallel optical axes."""
    fx, fy, cx, cy, b = _intrinsics(fx, fy, cx, cy, baseline_m)
    x, y, z = _finite(point_m, 3)
    if z <= 0:
        raise ValueError("point behind camera")
    v = fy * (y / z) + cy
    return _finite((fx * (x / z) + cx, v,
                    fx * ((x - b) / z) + cx, v), 4)


def reconstruct_stereo(left_uv, right_uv, *, fx, fy, cx, cy, baseline_m,
                       row_tolerance_px=0.0):
    """Reconstruct in left frame; reject nonpositive disparity or row mismatch."""
    fx, fy, cx, cy, b = _intrinsics(fx, fy, cx, cy, baseline_m)
    ul, vl = _finite(left_uv, 2)
    ur, vr = _finite(right_uv, 2)
    if not math.isfinite(row_tolerance_px) or row_tolerance_px < 0:
        raise ValueError("invalid row tolerance")
    disparity = ul - ur
    if not math.isfinite(disparity) or disparity <= 0 or abs(vl-vr) > row_tolerance_px:
        raise ValueError("invalid rectified correspondence")
    z = (fx / disparity) * b
    if not math.isfinite(z) or z <= 0:
        raise ValueError("invalid depth")
    return _finite(((ul-cx)/fx*z, (vl-cy)/fy*z, z), 3)

def depth_uncertainty(disparity_px, disparity_sigma_px, *, fx, baseline_m):
    """Return depth and first-order standard deviation in metres.

    Assumes fixed calibration and small disparity noise; not a confidence bound.
    """
    d, sigma, fx, b = _finite((disparity_px, disparity_sigma_px, fx, baseline_m), 4)
    if min(d, fx, b) <= 0 or sigma < 0:
        raise ValueError("invalid disparity uncertainty protocol")
    z = (fx / d) * b
    if z <= 0:
        raise ValueError("invalid depth")
    return _finite((z, z * (sigma / d)), 2)

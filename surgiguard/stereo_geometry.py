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


def tracking_benchmark(points_m, *, fx, fy, cx, cy, baseline_m,
                       disparity_sigma_px=0.5, seed=8600):
    """Matched synthetic tracking with right horizontal pixel noise only.

    Invalid noisy disparities are counted, not silently clipped. Error and
    predicted uncertainty summaries are conditional on accepted samples.
    No image matching, temporal estimator or clinical calibration.
    """
    import random
    fx, fy, cx, cy, b = _intrinsics(fx, fy, cx, cy, baseline_m)
    sigma, = _finite((disparity_sigma_px,), 1)
    if sigma < 0 or not isinstance(seed, int):
        raise ValueError("invalid noise protocol")
    points = [_finite(point, 3) for point in points_m]
    if not points:
        raise ValueError("empty tracking trajectory")
    k = dict(fx=fx, fy=fy, cx=cx, cy=cy, baseline_m=b)
    rng = random.Random(seed)
    rows = []
    for point in points:
        ul, vl, ur, vr = project_stereo(point, **k)
        d = ul - ur
        _, predicted = depth_uncertainty(d, sigma, fx=fx, baseline_m=b)
        noisy_ur = ur + rng.gauss(0., sigma)
        if not math.isfinite(noisy_ur):
            raise ValueError("nonfinite noisy pixel")
        estimate = None
        if ul > noisy_ur:
            estimate = reconstruct_stereo((ul, vl), (noisy_ur, vr), **k)
        rows.append(dict(truth_m=point, estimate_m=estimate,
                         disparity_px=ul-noisy_ur, predicted_depth_sigma_m=predicted))
    accepted = [r for r in rows if r["estimate_m"] is not None]
    def rms(values):
        return math.hypot(*values) / math.sqrt(len(values)) if values else None
    errors = [math.dist(r["truth_m"], r["estimate_m"]) for r in accepted]
    depth_errors = [r["estimate_m"][2]-r["truth_m"][2] for r in accepted]
    predicted = [r["predicted_depth_sigma_m"] for r in accepted]
    metrics = (rms(errors), rms(depth_errors), rms(predicted))
    if any(v is not None and not math.isfinite(v) for v in metrics):
        raise ValueError("nonfinite tracking metrics")
    return dict(samples=len(rows), accepted=len(accepted),
                rejected=len(rows)-len(accepted), position_rmse_m=metrics[0],
                depth_rmse_m=metrics[1], predicted_depth_rms_sigma_m=metrics[2],
                rows=rows)


def servo_velocity(current_m, target_m, *, gain_per_s, max_speed_m_s, dt_s):
    """Bounded Cartesian command in the same frame; None target holds position.

    Ideal sampled kinematics only; downstream safety gates remain required.
    """
    current = _finite(current_m, 3)
    gain, speed, dt = _finite((gain_per_s, max_speed_m_s, dt_s), 3)
    if gain < 0 or speed < 0 or dt <= 0:
        raise ValueError("invalid servo protocol")
    if target_m is None:
        return (0., 0., 0.)
    target = _finite(target_m, 3)
    error = _finite((t-c for t,c in zip(target,current)), 3)
    distance = math.hypot(*error)
    if not math.isfinite(distance):
        raise ValueError("nonfinite error norm")
    if distance == 0 or gain == 0 or speed == 0:
        return (0., 0., 0.)
    magnitude = min(speed, gain*distance, distance/dt)
    return _finite((magnitude*(e/distance) for e in error), 3)

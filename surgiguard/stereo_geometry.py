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


def servo_trajectory_benchmark(points_m, initial_m, *, fx, fy, cx, cy,
                               baseline_m, gain_per_s, max_speed_m_s, dt_s,
                               disparity_sigma_px=0.5, seed=8800,
                               dropout_indices=()):
    """Matched truth-guided and stereo-guided ideal sampled trajectories.

    Both paths start at the same position. Errors use post-step positions
    against the current sample's truth; missing observations hold only the
    stereo path. No native dynamics or downstream safety validation.
    """
    points = [_finite(p, 3) for p in points_m]
    initial = _finite(initial_m, 3)
    protocol = dict(gain_per_s=gain_per_s, max_speed_m_s=max_speed_m_s, dt_s=dt_s)
    servo_velocity(initial, None, **protocol)
    dt = float(dt_s)
    drops = tuple(dropout_indices)
    if any(type(i) is not int or not 0 <= i < len(points) for i in drops):
        raise ValueError("invalid dropout index")
    if len(set(drops)) != len(drops):
        raise ValueError("duplicate dropout index")
    drops = set(drops)
    tracking = tracking_benchmark(points, fx=fx, fy=fy, cx=cx, cy=cy,
                                  baseline_m=baseline_m,
                                  disparity_sigma_px=disparity_sigma_px, seed=seed)
    truth_pos = stereo_pos = initial
    rows = []
    for i, sample in enumerate(tracking["rows"]):
        target = sample["truth_m"]
        estimate = None if i in drops else sample["estimate_m"]
        truth_v = servo_velocity(truth_pos, target, **protocol)
        stereo_v = servo_velocity(stereo_pos, estimate, **protocol)
        truth_pos = _finite((p+dt*v for p,v in zip(truth_pos,truth_v)), 3)
        stereo_pos = _finite((p+dt*v for p,v in zip(stereo_pos,stereo_v)), 3)
        rows.append(dict(index=i, truth_m=target, estimate_m=estimate,
                         forced_dropout=i in drops, truth_position_m=truth_pos,
                         stereo_position_m=stereo_pos, stereo_velocity_m_s=stereo_v))
    def errors(key):
        values = [math.dist(r[key], r["truth_m"]) for r in rows]
        return _finite((math.hypot(*values)/math.sqrt(len(values)), values[-1]), 2)
    truth_rmse, truth_final = errors("truth_position_m")
    stereo_rmse, stereo_final = errors("stereo_position_m")
    return dict(rows=rows, samples=len(rows), forced_dropouts=len(drops),
                missing_samples=sum(r["estimate_m"] is None for r in rows),
                truth_rmse_m=truth_rmse, stereo_rmse_m=stereo_rmse,
                truth_final_error_m=truth_final, stereo_final_error_m=stereo_final)


def servo_evidence(points_m, initial_m, *, source_sha, fx, fy, cx, cy,
                   baseline_m, gain_per_s, max_speed_m_s, dt_s,
                   disparity_sigma_px=0.5, seed=8800, dropout_indices=()):
    """Return deterministic CSV telemetry and JSON summary from one synthetic run."""
    import csv
    import io
    import json
    import re
    if not isinstance(source_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        raise ValueError("full lowercase source SHA required")
    points = [_finite(p, 3) for p in points_m]
    initial = _finite(initial_m, 3)
    drops = tuple(dropout_indices)
    protocol = dict(fx=float(fx), fy=float(fy), cx=float(cx), cy=float(cy),
                    baseline_m=float(baseline_m), gain_per_s=float(gain_per_s),
                    max_speed_m_s=float(max_speed_m_s), dt_s=float(dt_s),
                    disparity_sigma_px=float(disparity_sigma_px), seed=seed,
                    dropout_indices=drops)
    result = servo_trajectory_benchmark(points, initial, **protocol)
    protocol["dropout_indices"] = sorted(drops)
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    vectors = ("truth_m", "estimate_m", "truth_position_m",
               "stereo_position_m", "stereo_velocity_m_s")
    writer.writerow(["index", "post_step_time_s", "forced_dropout", "missing"] +
                    [f"{key}_{axis}" for key in vectors for axis in "xyz"])
    for row in result["rows"]:
        time_s, = _finite(((row["index"] + 1) * protocol["dt_s"],), 1)
        values = [row["index"], time_s, int(row["forced_dropout"]),
                  int(row["estimate_m"] is None)]
        for key in vectors:
            values.extend(row[key] if row[key] is not None else ("", "", ""))
        writer.writerow(values)
    summary = {k: v for k, v in result.items() if k != "rows"}
    summary.update(source_sha=source_sha, evidence_type="synthetic_ideal_kinematics",
                   protocol=protocol, initial_m=initial)
    return stream.getvalue(), json.dumps(summary, sort_keys=True, allow_nan=False, indent=2) + "\n"

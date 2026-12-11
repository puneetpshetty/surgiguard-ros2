"""Descriptive benchmark metrics for independent synthetic experiments."""
import math
from collections.abc import Mapping

from .evidence_inventory import EXPERIMENTS, _valid_sha

# Each metric has a fixed summary path, SI unit and admissible numeric domain.
# These are schema checks, not performance acceptance thresholds.
SCHEMA = {
    "grasp": (
        ("open_peak_slip", ("metrics", "open", "peak_abs_slip_m"), "m", "nonnegative"),
        ("closed_peak_slip", ("metrics", "closed", "peak_abs_slip_m"), "m", "nonnegative"),
        ("closed_residual_slip", ("metrics", "closed", "residual_signed_slip_m"), "m", "signed"),
        ("closed_bilateral_contact", ("metrics", "closed", "bilateral_contact_fraction"), "1", "fraction"),
    ),
    "suture": (
        ("peak_tension", ("peak_tension_N",), "N", "nonnegative"),
        ("net_work", ("net_work_J",), "J", "signed"),
    ),
    "motion_conditioning": (
        ("voluntary_gain", ("metrics", "voluntary_gain"), "1", "nonnegative"),
        ("tremor_gain", ("metrics", "tremor_gain"), "1", "nonnegative"),
        ("raw_tracking_rmse", ("metrics", "raw_tracking_rmse_m_s"), "m/s", "nonnegative"),
        ("filtered_tracking_rmse", ("metrics", "filtered_tracking_rmse_m_s"), "m/s", "nonnegative"),
    ),
    "boundary": (
        ("raw_min_clearance", ("metrics", "raw_min_clearance_m"), "m", "signed"),
        ("projected_min_clearance", ("metrics", "projected_min_clearance_m"), "m", "signed"),
        ("command_distortion_rmse", ("metrics", "command_distortion_rmse_m_s"), "m/s", "nonnegative"),
    ),
    "stereo_servo": (
        ("truth_rmse", ("truth_rmse_m",), "m", "nonnegative"),
        ("stereo_rmse", ("stereo_rmse_m",), "m", "nonnegative"),
        ("truth_final_error", ("truth_final_error_m",), "m", "nonnegative"),
        ("stereo_final_error", ("stereo_final_error_m",), "m", "nonnegative"),
        ("missing_samples", ("missing_samples",), "count", "count"),
    ),
}


def _metric(summary, path, domain):
    value = summary
    for key in path:
        if not isinstance(value, Mapping):
            return "invalid", None
        if key not in value:
            return "missing", None
        value = value[key]
    if type(value) not in (int, float):
        return "invalid", None
    try:
        finite = math.isfinite(value)
    except OverflowError:
        finite = False
    if (not finite or (domain != "signed" and value < 0)
            or (domain == "fraction" and value > 1)
            or (domain == "count" and type(value) is not int)):
        return "invalid", None
    return "available", value


def benchmark_assessment(summaries, *, source_sha):
    """Report same-revision descriptive metrics; never assert an acceptance pass."""
    if not _valid_sha(source_sha):
        raise ValueError("full lowercase source SHA required")
    if not isinstance(summaries, Mapping) or set(summaries) - set(EXPERIMENTS):
        raise ValueError("invalid experiment summaries")
    rows = []
    for name in EXPERIMENTS:
        summary = summaries.get(name)
        revision = summary.get("source_sha") if isinstance(summary, Mapping) else None
        provenance = ("missing" if name not in summaries else
                      "invalid" if not _valid_sha(revision) else
                      "current_revision" if revision == source_sha else "other_revision")
        metrics = []
        for label, path, unit, domain in SCHEMA[name]:
            status, value = (_metric(summary, path, domain)
                             if provenance == "current_revision" else ("unavailable", None))
            metrics.append(dict(metric=label, unit=unit, status=status, value=value))
        rows.append(dict(experiment=name, provenance=provenance,
                         declared_source_sha=revision if _valid_sha(revision) else None,
                         metrics=metrics,
                         metric_status_counts={status: sum(m["status"] == status for m in metrics)
                                               for status in ("available", "missing", "invalid", "unavailable")},
                         metrics_complete=all(m["status"] == "available" for m in metrics)))
    return dict(source_sha=source_sha, scope="independent_synthetic_benchmarks",
                validation="not_assessed", rows=rows,
                metrics_complete=all(row["metrics_complete"] for row in rows))

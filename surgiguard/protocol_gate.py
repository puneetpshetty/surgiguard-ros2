"""Explicit completeness gate for independent synthetic validation evidence."""


def assess_completion(*, regression, junit, native, evidence, experimental, experiments):
    """Require execution, provenance and metric completeness, not clinical acceptance."""
    checks = {
        "regression_execution": regression.get("status") == "passed",
        "regression_evidence": junit.get("status") == "passed",
        "native_execution": native.get("status") == "passed",
        "native_integrity": evidence.get("status") == "matched_current_revision",
        "experiment_execution": all(
            experimental.get("execution", {}).get(name, {}).get("status") == "passed"
            for name in experiments),
        "experiment_provenance": (
            experimental.get("inventory", {}).get("counts", {}).get("current_revision")
            == len(experiments)),
        "benchmark_metrics": (
            experimental.get("benchmark_assessment", {}).get("metrics_complete") is True),
    }
    return dict(complete=all(checks.values()), checks=checks,
                blockers=[name for name, passed in checks.items() if not passed])

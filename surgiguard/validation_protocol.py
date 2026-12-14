"""Local, revision-scoped synthetic validation; no hosted CI or media upload."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from .evidence_inventory import _valid_sha
from .native_evidence import inspect_native_evidence
from .junit_evidence import inspect_junit
from .protocol_gate import assess_completion

REGRESSION = (
    "tests/test_modular_twin.py", "tests/test_needle_grasp_fixture.py",
    "tests/test_tissue_surrogate.py", "tests/test_motion_conditioning.py",
    "tests/test_orthopedic_boundary.py", "tests/test_stereo_geometry.py",
    "tests/test_evidence_inventory.py", "tests/test_artifact_integrity.py",
    "tests/test_native_evidence.py", "tests/test_validation_protocol.py",
    "tests/test_experiment_evidence.py",
    "tests/test_benchmark_assessment.py",
    "tests/test_junit_evidence.py",
    "tests/test_protocol_gate.py",
    "tests/test_coupled_benchmark.py",
    "tests/test_coupled_contact.py",
    "tests/test_staged_benchmark.py",
    "tests/test_native_staged.py",
    "tests/test_native_sweep.py",
    "tests/test_release_validation.py",
    "tests/test_articulated_grasp.py",
    "tests/test_grasp_contact.py",
    "tests/test_grasp_contact_audit.py",
)


def verify_checkout(root, source_sha):
    if not _valid_sha(source_sha):
        raise ValueError("full lowercase source SHA required")
    env = os.environ.copy()
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
        env.pop(name, None)
    env["GIT_NO_REPLACE_OBJECTS"] = "1"
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True, env=env).strip()
    if Path(git("rev-parse", "--show-toplevel")).resolve() != root.resolve():
        raise ValueError("repository root required")
    if git("rev-parse", "HEAD") != source_sha:
        raise ValueError("checkout revision mismatch")
    if git("status", "--porcelain", "--untracked-files=all", "--ignore-submodules=none"):
        raise ValueError("clean checkout required")


def _execute(argv, *, cwd, env, log, timeout):
    with log.open("wb") as stream:
        try:
            completed = subprocess.run(argv, cwd=cwd, env=env, stdout=stream,
                                       stderr=subprocess.STDOUT, timeout=timeout,
                                       check=False)
        except subprocess.TimeoutExpired:
            stream.write(f"\nExecution timed out after {timeout} seconds\n".encode("utf-8"))
            return dict(status="timeout", returncode=None)
        except OSError as exc:
            stream.write(f"Execution error: {exc}\n".encode("utf-8", errors="replace"))
            return dict(status="execution_error", returncode=None)
        if completed.returncode != 0:
            stream.write(f"\nExecution exited with return code {completed.returncode}\n".encode("utf-8"))
    return dict(status="passed" if completed.returncode == 0 else "failed",
                returncode=completed.returncode)


def run_protocol(root, output, *, source_sha, timeout=600):
    """Run independent targeted regression and nominal native simulation."""
    root, output = Path(root).resolve(), Path(output).resolve()
    if type(timeout) is not int or timeout <= 0:
        raise ValueError("positive integer timeout required")
    verify_checkout(root, source_sha)
    if output == root or root in output.parents or output in root.parents:
        raise ValueError("output must be outside the checkout")
    output.mkdir(parents=True, exist_ok=False)
    # The modular model has no external mesh assets; copy the exact model.
    (output / "models").mkdir()
    shutil.copyfile(root / "models/modular_dual.xml",
                    output / "models/modular_dual.xml")
    env = os.environ.copy()
    # Ignore inherited pytest debug tracing, which can create files in the checkout.
    env.pop("PYTEST_DEBUG", None)
    # Prevent inherited pytest version overrides from altering test behavior.
    env.pop("PYTEST_VERSION_OVERRIDE", None)
    # An inherited PYTHONHOME can redirect the interpreter away from its environment.
    env.pop("PYTHONHOME", None)
    # Prevent inherited warning policy from changing regression outcomes.
    env.pop("PYTHONWARNINGS", None)
    env["PYTHONPATH"] = str(root)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    # Flush subprocess diagnostics even when a timeout terminates the interpreter.
    env["PYTHONUNBUFFERED"] = "1"
    # Do not inherit optimized mode: it can remove Python assertions.
    env.pop("PYTHONOPTIMIZE", None)
    # Disable user-site packages and sitecustomize from the user site.
    env["PYTHONNOUSERSITE"] = "1"
    # Inherited pytest options can silently deselect targeted regression cases.
    env.pop("PYTEST_ADDOPTS", None)
    # Explicit plugin injection can also alter collection and outcomes.
    env.pop("PYTEST_PLUGINS", None)
    # Prevent installed third-party entry points from changing regression execution.
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    regression = _execute(
        [sys.executable, "-m", "pytest", "-q", "-o", "addopts=", "-p", "no:cacheprovider",
         *REGRESSION, "--basetemp", str(output / "pytest-temp"),
         "--junitxml", str(output / "regression.xml")],
        cwd=root, env=env, log=output / "regression.log", timeout=timeout)
    native = _execute(
        [sys.executable, "-m", "surgiguard.modular_twin", "--no-video",
         "--source-sha", source_sha], cwd=output, env=env,
        log=output / "native.log", timeout=timeout)
    from .evidence_inventory import EXPERIMENTS
    from .experiment_evidence import collect_experiments
    experiments_root = output / "experiments"
    experiments_root.mkdir()
    outcomes = {}
    for name in EXPERIMENTS:
        module = "surgiguard.needle_grasp_runner" if name == "grasp" else "surgiguard.experiment_evidence"
        command = [sys.executable, "-m", module]
        if name != "grasp":
            command.append(name)
        command.extend([str(experiments_root / name), "--source-sha", source_sha])
        outcomes[name] = _execute(command, cwd=output, env=env,
                                  log=output / f"{name}.log", timeout=timeout)
    # Reject evidence if execution changed the revision or dirtied the checkout.
    verify_checkout(root, source_sha)
    evidence = inspect_native_evidence(output / "results/modular_twin",
                                       source_sha=source_sha)
    junit = inspect_junit(output / "regression.xml")
    experimental = collect_experiments(experiments_root, source_sha=source_sha)
    experimental["execution"] = outcomes
    gate = assess_completion(regression=regression, junit=junit, native=native,
                             evidence=evidence, experimental=experimental,
                             experiments=EXPERIMENTS)
    result = dict(source_sha=source_sha, scope="targeted_synthetic_validation",
                  regression=regression, regression_evidence=junit,
                  native_execution=native,
                  native_evidence=evidence, experimental_evidence=experimental,
                  protocol_complete=gate["complete"], completion_gate=gate,
                  clinical_validation="not_assessed",
                  pending_checks=["full_regression", "experimental_native_integration",
                                  "video_review"])
    (output / "validation.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=600)
    args = parser.parse_args(argv)
    try:
        result = run_protocol(args.repo_root, args.output,
                              source_sha=args.source_sha, timeout=args.timeout)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["protocol_complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

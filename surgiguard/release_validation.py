"""Revision-scoped release evidence orchestration; simulation only."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

from .native_sweep import SCENARIOS, MODES, digest, run_sweep

CHECKS = ('regression_execution', 'regression_evidence', 'native_execution',
          'native_integrity', 'experiment_execution', 'experiment_provenance',
          'benchmark_metrics')


GRASP_CHECKS = (
    'far_no_contact',
    'far_open_negative_control',
    'far_closed_retention',
    'far_limited_retention',
    'near_open_no_bilateral_contact',
    'near_open_exercised',
    'near_closed_positive_contact',
    'near_loaded_retention',
    'near_limited_positive_contact',
    'near_raw_force_challenge',
    'far_guard_inactive',
    'near_guard_exercised',
    'near_limited_sample_force',
    'all_released',
)


def integrated_pass(report, source_sha):
    if not isinstance(report, dict) or report.get('source_sha') != source_sha:
        return False
    gate = report.get('completion_gate')
    if not isinstance(gate, dict) or not isinstance(gate.get('checks'), dict):
        return False
    return (report.get('protocol_complete') is True and gate.get('complete') is True
            and gate.get('blockers') == [] and set(gate['checks']) == set(CHECKS)
            and all(gate['checks'][key] is True for key in CHECKS))


def native_performance(report):
    """Separate complete traces, positive-contact qualification and scoped limits."""
    def mapping(value):
        return value if isinstance(value, dict) else {}

    cases = mapping(mapping(report).get('cases'))
    result = {}
    for name in SCENARIOS:
        case = mapping(cases.get(name))
        metrics = mapping(case.get('metrics'))
        raw, combined = (mapping(metrics.get(mode)) for mode in MODES)
        audited = case.get('status') == 'audited'
        contact = audited and all(m.get('contact_phase_observed') is True for m in (raw, combined))
        counters = ('native_force_exceedances', 'actual_boundary_violations')
        challenged = (audited and all(type(raw.get(k)) is int and raw[k] >= 0 for k in counters)
                      and any(raw[k] > 0 for k in counters))
        bounded = audited and all(type(combined.get(k)) is int and combined[k] == 0 for k in
                                  ('native_force_exceedances', 'actual_boundary_violations'))
        result[name] = dict(audited=audited, intended_contact=contact,
                            raw_challenge_observed=challenged, combined_sample_limits=bounded)
    return dict(cases=result, qualified=set(cases) == set(SCENARIOS)
                and all(set(mapping(mapping(cases.get(name)).get('metrics'))) == set(MODES)
                        for name in SCENARIOS)
                and all(all(c.values()) for c in result.values()))


def _read_json(path):
    def reject_constant(token):
        raise ValueError(f'nonfinite JSON constant: {token}')

    def finite_float(token):
        value = float(token)
        if not math.isfinite(value):
            raise ValueError(f'nonfinite JSON number: {token}')
        return value

    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f'duplicate JSON key: {key}')
            result[key] = value
        return result

    try:
        if not stat.S_ISREG(path.stat().st_mode):
            return None
        return json.loads(path.read_text(encoding='utf-8'), parse_constant=reject_constant,
                          parse_float=finite_float, object_pairs_hook=unique_object)
    except (OSError, ValueError, RecursionError, AttributeError, TypeError):
        return None


def isolated_env(root):
    env = os.environ.copy()
    for key in ('PYTEST_ADDOPTS', 'PYTEST_PLUGINS', 'PYTEST_DEBUG', 'PYTEST_VERSION_OVERRIDE',
                'PYTHONHOME', 'PYTHONOPTIMIZE', 'PYTHONWARNINGS', 'GIT_DIR', 'GIT_WORK_TREE',
                'GIT_INDEX_FILE', 'GIT_COMMON_DIR'):
        env.pop(key, None)
    env.update(PYTHONPATH=str(root), PYTHONDONTWRITEBYTECODE='1', PYTHONUNBUFFERED='1',
               PYTHONNOUSERSITE='1', PYTEST_DISABLE_PLUGIN_AUTOLOAD='1', GIT_NO_REPLACE_OBJECTS='1')
    return env


def grasp_evidence(output, root, source_sha):
    """Independently audit all six native grasp/contact traces, fail closed."""
    from .grasp_contact_audit import audit
    try:
        return audit(output, source_sha=source_sha, base_model=root/'models/modular_dual.xml')
    except (OSError, ValueError, KeyError, TypeError, OverflowError, RecursionError) as exc:
        return dict(source_sha=source_sha, trace_integrity='incomplete',
                    reason=str(exc), performance=dict(qualified=False),
                    release_ready=False, clinical_validation='not_assessed')


def grasp_checks(report, source_sha):
    integrity = (isinstance(report, dict) and report.get('source_sha') == source_sha
                 and report.get('trace_integrity') == 'audited')
    performance = report.get('performance') if integrity else None
    return dict(grasp_trace_integrity=integrity,
                grasp_sample_performance=isinstance(performance, dict)
                and performance.get('qualified') is True
                and performance.get('blockers') == []
                and isinstance(performance.get('checks'), dict)
                and set(performance['checks']) == set(GRASP_CHECKS)
                and all(performance['checks'][key] is True for key in GRASP_CHECKS))


def run_release(root, output, *, source_sha, timeout=1800, verify=None, execute=None, junit=None):
    if not isinstance(source_sha, str) or not re.fullmatch(r'[0-9a-f]{40}', source_sha):
        raise ValueError('full lowercase source SHA required')
    if type(timeout) is not int or timeout <= 0:
        raise ValueError('positive integer timeout required')
    root, output = Path(root).resolve(), Path(output).resolve()
    if root == output or root in output.parents or output in root.parents:
        raise ValueError('output must be outside the checkout')
    if verify is None or execute is None:
        from .validation_protocol import verify_checkout, _execute
        verify = verify if verify is not None else verify_checkout
        execute = execute if execute is not None else _execute
    if junit is None:
        from .junit_evidence import inspect_junit
        junit = inspect_junit
    verify(root, source_sha)
    output.mkdir(parents=True, exist_ok=False)
    env = isolated_env(root)
    jobs = {
        'full_regression': ['pytest', '-q', '-o', 'addopts=', '-p', 'no:cacheprovider',
                            'tests', '--basetemp', str(output/'pytest-temp'),
                            '--junitxml', str(output/'full.xml')],
        'integrated': ['surgiguard.validation_protocol', '--repo-root', str(root),
                       '--output', str(output/'integrated'), '--source-sha', source_sha,
                       '--timeout', str(timeout)],
        'native_sweep': ['surgiguard.native_sweep', str(output/'native'), '--source-sha', source_sha],
        'grasp_contact': ['surgiguard.grasp_contact', str(output/'grasp'), '--source-sha', source_sha,
                          '--model', str(root/'models/modular_dual.xml')],
    }
    # The integrated protocol has two initial jobs plus one per experiment.
    # Its outer timeout must not preempt the individual job budgets.
    from .evidence_inventory import EXPERIMENTS
    budgets = dict.fromkeys(jobs, timeout)
    budgets['integrated'] = timeout * (2 + len(EXPERIMENTS)) + 60
    outcomes = {}
    for name, args in jobs.items():
        try:
            outcomes[name] = execute([sys.executable, '-m', *args], cwd=root, env=env,
                                     log=output/f'{name}.log', timeout=budgets[name])
        except OSError as exc:
            outcomes[name] = dict(status='execution_error', returncode=None, reason=str(exc))
    # A successful execution must carry an actual zero exit code.
    for name, outcome in outcomes.items():
        if (not isinstance(outcome, dict) or outcome.get('status') not in
                ('passed', 'failed', 'timeout', 'execution_error')
                or (outcome.get('status') == 'passed' and
                    (type(outcome.get('returncode')) is not int or outcome['returncode'] != 0))):
            outcomes[name] = dict(status='execution_error', returncode=None,
                                  reason='invalid execution outcome')
    verify(root, source_sha)
    try:
        full = junit(output/'full.xml')
    except (OSError, ValueError, TypeError, KeyError, OverflowError, RecursionError) as exc:
        full = dict(status='incomplete', reason=str(exc))
    integrated = _read_json(output/'integrated/validation.json')
    try:
        sweep = run_sweep(output/'native', source_sha=source_sha, audit_only=True)
    except (OSError, ValueError, KeyError, TypeError, OverflowError, RecursionError) as exc:
        sweep = dict(source_sha=source_sha, cases={}, all_traces_audited=False,
                     all_contact_qualified=False, reason=str(exc))
    performance = native_performance(sweep)
    grasp = grasp_evidence(output/'grasp', root, source_sha)
    hashes = {}
    cases = sweep.get('cases') if isinstance(sweep, dict) else None
    cases = cases if isinstance(cases, dict) else {}
    for name in SCENARIOS:
        case = cases.get(name)
        if isinstance(case, dict) and case.get('status') == 'audited':
            try:
                hashes[name] = digest(output/'native'/name/'contact.xml')
            except OSError:
                continue
    sweep_flags = sweep if isinstance(sweep, dict) else {}
    complete_cases = set(cases) == set(SCENARIOS) and all(
        isinstance(case, dict) and case.get('status') == 'audited'
        and isinstance(case.get('metrics'), dict) and set(case['metrics']) == set(MODES)
        and all(isinstance(metric, dict) for metric in case['metrics'].values())
        for case in cases.values())
    checks = dict(full_regression=outcomes['full_regression']['status']=='passed' and isinstance(full, dict) and full.get('status')=='passed',
                  integrated_protocol=outcomes['integrated']['status']=='passed' and integrated_pass(integrated,source_sha),
                  native_execution=outcomes['native_sweep']['status']=='passed',
                  native_trace_integrity=complete_cases and sweep_flags.get('source_sha') == source_sha
                  and sweep_flags.get('all_traces_audited') is True,
                  native_matched_model=complete_cases and sweep_flags.get('source_sha') == source_sha
                  and len(hashes)==len(SCENARIOS) and len(set(hashes.values()))==1,
                  native_contact=complete_cases and sweep_flags.get('source_sha') == source_sha
                  and sweep_flags.get('all_contact_qualified') is True
                  and all(case['intended_contact'] for case in performance['cases'].values()),
                  native_sample_performance=outcomes['native_sweep']['status']=='passed'
                  and complete_cases and sweep_flags.get('source_sha') == source_sha
                  and len(hashes)==len(SCENARIOS) and len(set(hashes.values()))==1
                  and sweep_flags.get('all_traces_audited') is True
                  and sweep_flags.get('all_contact_qualified') is True
                  and performance['qualified'])
    checks.update(grasp_execution=outcomes['grasp_contact']['status']=='passed',
                  **grasp_checks(grasp, source_sha))
    checks['grasp_sample_performance'] = (checks['grasp_execution']
                                          and checks['grasp_sample_performance'])
    result = dict(source_sha=source_sha, execution=outcomes, full_regression_evidence=full,
                  grasp_audit=grasp, integrated_evidence=integrated,
                  checks=checks, native_audit=sweep, native_performance=performance, model_hashes=hashes,
                  automated_checks_complete=all(checks.values()),
                  blockers=[name for name, passed in checks.items() if not passed],
                  pending_manual_checks=['physical_grasp_integration','video_review','release_acceptance'],
                  release_ready=False, clinical_validation='not_assessed')
    # Audits also read checkout inputs; verify revision again before publication.
    verify(root, source_sha)
    # Serialize before opening the destination; publish only a complete report.
    payload = json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+'\n'
    temporary = output/'release_validation.json.tmp'
    # Only clean up a staging file that this invocation actually created.
    stream = temporary.open('x', encoding='utf-8')
    try:
        with stream:
            stream.write(payload)
        temporary.replace(output/'release_validation.json')
    except BaseException as exc:
        try:
            temporary.unlink(missing_ok=True)
        except OSError as cleanup_error:
            if hasattr(exc, 'add_note'):
                exc.add_note(f'staging cleanup failed: {cleanup_error}')
        raise
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo-root',type=Path,default=Path.cwd())
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--source-sha',required=True)
    p.add_argument('--timeout',type=int,default=1800)
    a = p.parse_args(argv)
    try:
        report = run_release(a.repo_root,a.output,source_sha=a.source_sha,timeout=a.timeout)
    except (ValueError,OSError,subprocess.CalledProcessError) as exc:
        p.error(str(exc))
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False))
    return 0 if report['automated_checks_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

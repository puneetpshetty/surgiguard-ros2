import json
from pathlib import Path
import subprocess
import sys

import pytest

from surgiguard import validation_protocol as protocol


def test_execute_status(tmp_path):
    result = protocol._execute([sys.executable, "-c", "print('ok')"],
        cwd=tmp_path, env=None, log=tmp_path / "run.log", timeout=10)
    assert result == {"status": "passed", "returncode": 0}
    assert "ok" in (tmp_path / "run.log").read_text()


def test_execute_failure(tmp_path):
    result = protocol._execute([sys.executable, "-c", "raise SystemExit(3)"],
        cwd=tmp_path, env=None, log=tmp_path / "run.log", timeout=10)
    assert result == {"status": "failed", "returncode": 3}


def test_execute_timeout(tmp_path):
    result = protocol._execute([sys.executable, "-c", "import time; time.sleep(5)"],
        cwd=tmp_path, env=None, log=tmp_path / "run.log", timeout=0.1)
    assert result == {"status": "timeout", "returncode": None}


def setup_root(tmp_path, monkeypatch):
    root = tmp_path / "checkout"
    (root / "models").mkdir(parents=True)
    (root / "models/modular_dual.xml").write_text("<mujoco/>")
    monkeypatch.setattr(protocol, "verify_checkout", lambda *args: None)
    return root


@pytest.mark.parametrize("regression,native,integrity,junit,complete", [
    ("passed", "passed", "matched_current_revision", "<testsuite><testcase/></testsuite>", True),
    ("failed", "passed", "matched_current_revision", "<testsuite><testcase/></testsuite>", False),
    ("passed", "failed", "matched_current_revision", "<testsuite><testcase/></testsuite>", False),
    ("passed", "passed", "missing_manifest", "<testsuite><testcase/></testsuite>", False),
    ("passed", "passed", "matched_current_revision", "<testsuites/>", False),
    ("passed", "passed", "matched_current_revision", "<testsuite><testcase><skipped/></testcase></testsuite>", False)])
def test_independent_outcomes(tmp_path, monkeypatch, regression, native, integrity, junit, complete):
    root = setup_root(tmp_path, monkeypatch)
    output = tmp_path / "evidence"
    calls = []
    def execute(argv, **kwargs):
        calls.append(argv)
        if "pytest" in argv:
            (output / "regression.xml").write_text(junit)
            status = regression
        elif "surgiguard.modular_twin" in argv:
            status = native
        else:
            folder = Path(argv[-3])
            folder.mkdir()
            from surgiguard.benchmark_assessment import SCHEMA
            summary = {"source_sha": "a"*40}
            for _, keys, _, _ in SCHEMA[folder.name]:
                target = summary
                for key in keys[:-1]:
                    target = target.setdefault(key, {})
                target[keys[-1]] = 0
            (folder / "summary.json").write_text(json.dumps(summary))
            (folder / "telemetry.csv").write_text("header\n1\n")
            status = "passed"
        return {"status": status, "returncode": 0 if status == "passed" else 1}
    monkeypatch.setattr(protocol, "_execute", execute)
    monkeypatch.setattr(protocol, "inspect_native_evidence",
                        lambda *a, **k: {"status": integrity})
    result = protocol.run_protocol(root, output, source_sha="a"*40)
    assert len(calls) == 7
    assert result["protocol_complete"] is complete
    assert result["completion_gate"]["complete"] is complete
    assert result["experimental_evidence"]["benchmark_assessment"]["metrics_complete"]
    assert result["clinical_validation"] == "not_assessed"
    assert result == json.loads((output / "validation.json").read_text())


def test_refuse_existing_output(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    output = tmp_path / "existing-evidence"
    output.mkdir()
    with pytest.raises(FileExistsError):
        protocol.run_protocol(root, output, source_sha="a"*40)


def test_refuse_checkout_output(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="outside"):
        protocol.run_protocol(root, root / "results", source_sha="a"*40)


def test_verify_invalid_revision(tmp_path):
    with pytest.raises(ValueError, match="full lowercase"):
        protocol.verify_checkout(tmp_path, "bad")


def test_recheck_checkout_after_execution(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    checks = []
    def verify(path, sha):
        checks.append((path, sha))
        if len(checks) == 2:
            raise ValueError("clean checkout required")
    monkeypatch.setattr(protocol, "verify_checkout", verify)
    monkeypatch.setattr(protocol, "_execute", lambda *a, **k: {"status": "passed", "returncode": 0})
    monkeypatch.setattr(protocol, "inspect_native_evidence", lambda *a, **k: {})
    monkeypatch.setattr(protocol, "inspect_junit", lambda *a, **k: {})
    output = tmp_path / "evidence"
    with pytest.raises(ValueError, match="clean checkout"):
        protocol.run_protocol(root, output, source_sha="a"*40)
    assert checks == [(root.resolve(), "a"*40)] * 2
    assert not (output / "validation.json").exists()


def test_evidence_inspected_after_all_execution(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    from surgiguard.evidence_inventory import EXPERIMENTS
    calls = []
    def execute(*args, **kwargs):
        calls.append("execute")
        return {"status": "passed", "returncode": 0}
    def inspect(*args, **kwargs):
        assert len(calls) == 2 + len(EXPERIMENTS)
        raise ValueError("final evidence inspection")
    monkeypatch.setattr(protocol, "_execute", execute)
    monkeypatch.setattr(protocol, "inspect_native_evidence", inspect)
    output = tmp_path / "evidence"
    with pytest.raises(ValueError, match="final evidence inspection"):
        protocol.run_protocol(root, output, source_sha="a"*40)
    assert not (output / "validation.json").exists()


def test_checkout_checks_submodule_dirtiness(tmp_path, monkeypatch):
    def git(argv, **kwargs):
        if argv[1:] == ["rev-parse", "--show-toplevel"]:
            return str(tmp_path)
        if argv[1:] == ["rev-parse", "HEAD"]:
            return "a" * 40
        assert argv[1:] == ["status", "--porcelain", "--untracked-files=all",
                            "--ignore-submodules=none"]
        return " M models/submodule"
    monkeypatch.setattr(protocol.subprocess, "check_output", git)
    with pytest.raises(ValueError, match="clean checkout required"):
        protocol.verify_checkout(tmp_path, "a" * 40)


def test_protocol_ignores_inherited_pytest_addopts(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    monkeypatch.setenv("PYTEST_ADDOPTS", "-k nonexistent")
    def execute(argv, **kwargs):
        assert "pytest" in argv
        assert "PYTEST_ADDOPTS" not in kwargs["env"]
        assert kwargs["env"]["PYTHONPATH"] == str(root.resolve())
        raise ValueError("regression environment checked")
    monkeypatch.setattr(protocol, "_execute", execute)
    with pytest.raises(ValueError, match="regression environment checked"):
        protocol.run_protocol(root, tmp_path / "evidence", source_sha="a" * 40)


def test_protocol_overrides_configured_pytest_addopts(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    def execute(argv, **kwargs):
        assert "pytest" in argv
        index = argv.index("-o")
        assert argv[index + 1] == "addopts="
        assert all(path in argv for path in protocol.REGRESSION)
        raise ValueError("regression configuration checked")
    monkeypatch.setattr(protocol, "_execute", execute)
    with pytest.raises(ValueError, match="regression configuration checked"):
        protocol.run_protocol(root, tmp_path / "evidence", source_sha="a" * 40)


def test_protocol_ignores_inherited_pytest_plugins(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    monkeypatch.setenv("PYTEST_PLUGINS", "nonexistent_validation_plugin")
    def execute(argv, **kwargs):
        assert "pytest" in argv
        assert "PYTEST_PLUGINS" not in kwargs["env"]
        assert kwargs["env"]["PYTHONPATH"] == str(root.resolve())
        raise ValueError("plugin environment checked")
    monkeypatch.setattr(protocol, "_execute", execute)
    with pytest.raises(ValueError, match="plugin environment checked"):
        protocol.run_protocol(root, tmp_path / "evidence", source_sha="a" * 40)


def test_protocol_disables_pytest_plugin_autoload(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "")
    def execute(argv, **kwargs):
        assert "pytest" in argv
        assert kwargs["env"]["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] == "1"
        assert kwargs["env"]["PYTHONPATH"] == str(root.resolve())
        raise ValueError("autoload isolation checked")
    monkeypatch.setattr(protocol, "_execute", execute)
    with pytest.raises(ValueError, match="autoload isolation checked"):
        protocol.run_protocol(root, tmp_path / "evidence", source_sha="a" * 40)


def test_protocol_disables_user_site(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    monkeypatch.setenv("PYTHONNOUSERSITE", "")
    def execute(argv, **kwargs):
        assert "pytest" in argv
        assert kwargs["env"]["PYTHONNOUSERSITE"] == "1"
        assert kwargs["env"]["PYTHONPATH"] == str(root.resolve())
        raise ValueError("user site isolation checked")
    monkeypatch.setattr(protocol, "_execute", execute)
    with pytest.raises(ValueError, match="user site isolation checked"):
        protocol.run_protocol(root, tmp_path / "evidence", source_sha="a" * 40)


def test_protocol_ignores_inherited_pythonhome(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    monkeypatch.setenv("PYTHONHOME", str(tmp_path / "invalid-python-home"))
    def execute(argv, **kwargs):
        assert "pytest" in argv
        assert "PYTHONHOME" not in kwargs["env"]
        assert kwargs["env"]["PYTHONPATH"] == str(root.resolve())
        raise ValueError("python home isolation checked")
    monkeypatch.setattr(protocol, "_execute", execute)
    with pytest.raises(ValueError, match="python home isolation checked"):
        protocol.run_protocol(root, tmp_path / "evidence", source_sha="a" * 40)


def test_protocol_preserves_python_assertions(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    monkeypatch.setenv("PYTHONOPTIMIZE", "2")
    def execute(argv, **kwargs):
        assert "pytest" in argv
        assert "PYTHONOPTIMIZE" not in kwargs["env"]
        assert kwargs["env"]["PYTHONPATH"] == str(root.resolve())
        raise ValueError("assertion environment checked")
    monkeypatch.setattr(protocol, "_execute", execute)
    with pytest.raises(ValueError, match="assertion environment checked"):
        protocol.run_protocol(root, tmp_path / "evidence", source_sha="a" * 40)


def test_execute_missing_executable_logs_error(tmp_path):
    log = tmp_path / "run.log"
    result = protocol._execute([str(tmp_path / "missing-executable")],
        cwd=tmp_path, env=None, log=log, timeout=10)
    assert result == {"status": "execution_error", "returncode": None}
    assert "Execution error:" in log.read_text(encoding="utf-8")
    assert "missing-executable" in log.read_text(encoding="utf-8")


def test_execute_timeout_logs_diagnostic(tmp_path, monkeypatch):
    log = tmp_path / "timeout.log"
    def expire(argv, **kwargs):
        kwargs["stdout"].write(b"partial output")
        raise subprocess.TimeoutExpired(argv, kwargs["timeout"])
    monkeypatch.setattr(protocol.subprocess, "run", expire)
    result = protocol._execute(["example"], cwd=tmp_path, env=None,
                               log=log, timeout=3)
    assert result == {"status": "timeout", "returncode": None}
    assert log.read_bytes() == b"partial output\nExecution timed out after 3 seconds\n"


def test_execute_nonzero_exit_logs_diagnostic(tmp_path):
    log = tmp_path / "failure.log"
    result = protocol._execute([sys.executable, "-c", "print('partial'); raise SystemExit(3)"],
                               cwd=tmp_path, env=None, log=log, timeout=10)
    assert result == {"status": "failed", "returncode": 3}
    assert "partial" in log.read_text(encoding="utf-8")
    assert "Execution exited with return code 3" in log.read_text(encoding="utf-8")


def test_protocol_enables_unbuffered_diagnostics(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    monkeypatch.setenv("PYTHONUNBUFFERED", "")
    def execute(argv, **kwargs):
        assert "pytest" in argv
        assert kwargs["env"]["PYTHONUNBUFFERED"] == "1"
        raise ValueError("unbuffered environment checked")
    monkeypatch.setattr(protocol, "_execute", execute)
    with pytest.raises(ValueError, match="unbuffered environment checked"):
        protocol.run_protocol(root, tmp_path / "evidence", source_sha="a" * 40)


def test_protocol_ignores_inherited_pytest_debug(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    monkeypatch.setenv("PYTEST_DEBUG", "1")
    def execute(argv, **kwargs):
        assert "pytest" in argv
        assert "PYTEST_DEBUG" not in kwargs["env"]
        raise ValueError("debug environment checked")
    monkeypatch.setattr(protocol, "_execute", execute)
    with pytest.raises(ValueError, match="debug environment checked"):
        protocol.run_protocol(root, tmp_path / "evidence", source_sha="a" * 40)


def test_protocol_uses_external_pytest_temp(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    output = tmp_path / "evidence"
    def execute(argv, **kwargs):
        assert "pytest" in argv
        assert Path(argv[argv.index("--basetemp") + 1]) == output / "pytest-temp"
        assert root not in (output / "pytest-temp").parents
        raise ValueError("temporary directory checked")
    monkeypatch.setattr(protocol, "_execute", execute)
    with pytest.raises(ValueError, match="temporary directory checked"):
        protocol.run_protocol(root, output, source_sha="a" * 40)


def test_refuse_ancestor_output(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="outside"):
        protocol.run_protocol(root, root.parent, source_sha="a" * 40)


def test_protocol_ignores_pytest_version_override(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    monkeypatch.setenv("PYTEST_VERSION_OVERRIDE", "0.0")
    def execute(argv, **kwargs):
        assert "pytest" in argv
        assert "PYTEST_VERSION_OVERRIDE" not in kwargs["env"]
        raise ValueError("version isolation checked")
    monkeypatch.setattr(protocol, "_execute", execute)
    with pytest.raises(ValueError, match="version isolation checked"):
        protocol.run_protocol(root, tmp_path / "evidence", source_sha="a" * 40)


def test_protocol_ignores_inherited_pythonwarnings(tmp_path, monkeypatch):
    root = setup_root(tmp_path, monkeypatch)
    monkeypatch.setenv("PYTHONWARNINGS", "ignore")
    def execute(argv, **kwargs):
        assert "pytest" in argv
        assert "PYTHONWARNINGS" not in kwargs["env"]
        raise ValueError("warning isolation checked")
    monkeypatch.setattr(protocol, "_execute", execute)
    with pytest.raises(ValueError, match="warning isolation checked"):
        protocol.run_protocol(root, tmp_path / "evidence", source_sha="a" * 40)


def test_checkout_ignores_git_overrides(tmp_path, monkeypatch):
    names = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")
    for name in names:
        monkeypatch.setenv(name, str(tmp_path / "unrelated"))
    calls = []
    def git(argv, **kwargs):
        assert all(name not in kwargs["env"] for name in names)
        calls.append(argv[1:])
        if argv[1:] == ["rev-parse", "--show-toplevel"]:
            return str(tmp_path)
        if argv[1:] == ["rev-parse", "HEAD"]:
            return "a" * 40
        return ""
    monkeypatch.setattr(protocol.subprocess, "check_output", git)
    protocol.verify_checkout(tmp_path, "a" * 40)
    assert len(calls) == 3


def test_checkout_disables_replacement_objects(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_NO_REPLACE_OBJECTS", "0")
    def git(argv, **kwargs):
        assert kwargs["env"]["GIT_NO_REPLACE_OBJECTS"] == "1"
        if argv[1:] == ["rev-parse", "--show-toplevel"]:
            return str(tmp_path)
        if argv[1:] == ["rev-parse", "HEAD"]:
            return "a" * 40
        return ""
    monkeypatch.setattr(protocol.subprocess, "check_output", git)
    protocol.verify_checkout(tmp_path, "a" * 40)

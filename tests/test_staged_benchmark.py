import csv
import hashlib
import json
import math

import pytest

from surgiguard.staged_benchmark import (MODES, PHASES, SCENARIOS, ZERO,
    command_step, main, run_scenario, run_suite, summarize)


@pytest.fixture(scope="module")
def suite():
    return run_suite()


@pytest.mark.parametrize("name", SCENARIOS)
def test_comparative_limits(suite, name):
    _, summary = suite
    raw = summary["metrics"][name]["raw"]
    geo = summary["metrics"][name]["geometric"]
    full = summary["metrics"][name]["combined"]
    assert raw["clearance_violations"] > 0
    assert geo["clearance_violations"] == 0 and geo["force_exceedances"] > 0
    assert full["clearance_violations"] == full["force_exceedances"] == full["tension_exceedances"] == 0
    assert full["peak_force_N"] <= .10 + 1e-9 and full["peak_tension_N"] <= .12 + 1e-9
    assert full["final_force_N"] == full["final_tension_N"] == 0
    assert full["tracking_rmse_m"] > raw["tracking_rmse_m"]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("name", SCENARIOS)
def test_matched_clock_dropout_and_speed(suite, name, mode):
    rows, _ = suite
    path = [r for r in rows if r["scenario"] == name and r["mode"] == mode]
    assert len(path) == 700
    assert [r["index"] for r in path] == list(range(700))
    assert [r["phase"] for r in path] == [phase for phase, n, _ in PHASES for _ in range(n)]
    assert [r["index"] for r in path if r["missing"]] == list(SCENARIOS[name][2])
    for i, row in enumerate(path):
        assert math.hypot(*(row[f"v{axis}_m_s"] for axis in "xyz")) <= .04 + 1e-12
        if row["missing"]:
            assert all(row[f"v{axis}_m_s"] == 0 and row[f"{axis}_m"] == path[i-1][f"{axis}_m"] for axis in "xyz")


@pytest.mark.parametrize("seed", [1, 2, 37, 99, 2026])
def test_seeded_combined_invariants(seed):
    for name in SCENARIOS:
        rows = [r for r in run_scenario(name, seed=seed) if r["mode"] == "combined"]
        assert min(r["clearance_m"] for r in rows) >= -1e-9
        assert max(r["force_N"] for r in rows) <= .10 + 1e-9
        assert max(r["tension_N"] for r in rows) <= .12 + 1e-9


def test_dropout_resets_state():
    assert command_step((.02,.02,.20), (.01,.02,.03), None, mode="combined", tremor=.009, phase="contact") == (ZERO, ZERO)


def test_reproducible_finite(suite):
    rows, summary = suite
    assert len(rows) == 8400
    assert (rows, summary) == run_suite()
    assert all(math.isfinite(v) for row in rows for v in row.values() if isinstance(v, float))


@pytest.mark.parametrize("name,seed", [("bad", 1), ("nominal", True), ("nominal", 1.5)])
def test_invalid_scenario(name, seed):
    with pytest.raises(ValueError):
        run_scenario(name, seed=seed)


def test_missing_evidence():
    with pytest.raises(ValueError):
        summarize([])


def test_cli_evidence(tmp_path):
    out = tmp_path / "evidence"
    assert main([str(out), "--source-sha", "a"*40]) == 0
    summary = json.loads((out / "summary.json").read_text())
    assert summary["source_sha"] == "a"*40
    assert summary["telemetry_sha256"] == hashlib.sha256((out / "telemetry.csv").read_bytes()).hexdigest()
    with (out / "telemetry.csv").open() as f:
        assert len(list(csv.DictReader(f))) == 8400
    with pytest.raises(FileExistsError):
        main([str(out), "--source-sha", "a"*40])

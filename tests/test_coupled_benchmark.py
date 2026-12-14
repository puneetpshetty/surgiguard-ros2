import csv
import json
import math

import pytest

from surgiguard.coupled_benchmark import MODES, main, run_benchmark


def test_matched_paths_and_boundary():
    rows, summary = run_benchmark()
    assert len(rows) == 600
    assert summary["missing_samples"] == 3
    assert summary["metrics"]["raw"]["min_clearance_m"] < 0
    assert summary["metrics"]["conditioned"]["min_clearance_m"] < 0
    assert summary["metrics"]["projected"]["min_clearance_m"] >= -1e-9
    assert summary["metrics"]["projected"]["negative_clearance_samples"] == 0
    assert all(m["max_speed_m_s"] <= .04 + 1e-12 for m in summary["metrics"].values())


@pytest.mark.parametrize("mode", MODES)
def test_dropout_holds_position(mode):
    rows, _ = run_benchmark()
    path = [row for row in rows if row["mode"] == mode]
    for i in (40, 41, 100):
        assert path[i]["missing"]
        assert all(path[i][f"v{axis}_m_s"] == 0 for axis in "xyz")
        assert all(path[i][f"{axis}_m"] == path[i-1][f"{axis}_m"] for axis in "xyz")


def test_deterministic_and_finite():
    rows, summary = run_benchmark(seed=15)
    assert (rows, summary) == run_benchmark(seed=15)
    assert rows != run_benchmark(seed=16)[0]
    assert all(math.isfinite(v) for row in rows for v in row.values() if isinstance(v, float))


@pytest.mark.parametrize("kwargs", [{"tremor_m_s": -1}, {"tremor_m_s": float("nan")},
                                    {"seed": True}, {"disparity_sigma_px": -1}])
def test_invalid_protocol(kwargs):
    with pytest.raises(ValueError):
        run_benchmark(**kwargs)


def test_cli_evidence(tmp_path):
    output = tmp_path / "evidence"
    assert main([str(output), "--source-sha", "a" * 40]) == 0
    summary = json.loads((output / "summary.json").read_text())
    assert summary["source_sha"] == "a" * 40
    assert summary["clinical_validation"] == "not_assessed"
    with (output / "telemetry.csv").open() as stream:
        assert len(list(csv.DictReader(stream))) == 600
    with pytest.raises(FileExistsError):
        main([str(output), "--source-sha", "a" * 40])

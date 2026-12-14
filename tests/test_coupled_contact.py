import csv
import json
import math

import pytest

from surgiguard.coupled_contact import limit_advance, main, run_benchmark


def test_matched_contact_and_pull():
    rows, summary = run_benchmark()
    assert len(rows) == 900
    a, b = (summary["metrics"][m] for m in ("unlimited", "limited"))
    assert a["force_exceedance_samples"] > 0 and a["tension_exceedance_samples"] > 0
    assert b["force_exceedance_samples"] == b["tension_exceedance_samples"] == 0
    assert b["peak_force_N"] <= .10 + 1e-9
    assert b["peak_tension_N"] <= .12 + 1e-9
    assert a["release_force_N"] == b["release_force_N"] == 0
    assert b["final_x_m"] < a["final_x_m"]


@pytest.mark.parametrize("mode", ["unlimited", "limited"])
def test_dropout_hold(mode):
    rows, _ = run_benchmark()
    path = [r for r in rows if r["mode"] == mode]
    for i in (60, 61, 300):
        assert path[i]["missing"]
        assert path[i]["vx_m_s"] == path[i]["vz_m_s"] == 0
        assert path[i]["x_m"] == path[i-1]["x_m"]
        assert path[i]["z_m"] == path[i-1]["z_m"]


@pytest.mark.parametrize("depth,v,expected", [(-.01,.02,.02), (.002,-.01,-.01),
    (.002,.01,0.), (.001,.03,(.1-.08)/1.2), (-.0001,.02,.02)])
def test_limiter(depth, v, expected):
    assert limit_advance(depth, v, .01, stiffness=80., damping=.4, limit=.1) == pytest.approx(expected)


@pytest.mark.parametrize("value", [-1., float("nan"), float("inf")])
def test_invalid_disturbance(value):
    with pytest.raises(ValueError):
        run_benchmark(disturbance_m_s=value)


def test_invalid_limiter():
    with pytest.raises(ValueError):
        limit_advance(0., .01, 0., stiffness=80., damping=.4, limit=.1)


def test_repeatability_and_finite():
    rows, summary = run_benchmark()
    assert (rows, summary) == run_benchmark()
    assert all(math.isfinite(v) for row in rows for v in row.values() if isinstance(v, float))


def test_cli(tmp_path):
    output = tmp_path / "evidence"
    assert main([str(output), "--source-sha", "a" * 40]) == 0
    assert json.loads((output / "summary.json").read_text())["source_sha"] == "a" * 40
    with (output / "telemetry.csv").open() as stream:
        assert len(list(csv.DictReader(stream))) == 900
    with pytest.raises(FileExistsError):
        main([str(output), "--source-sha", "a" * 40])

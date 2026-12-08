from surgiguard.force_sweep_queue import CASES, next_case
from surgiguard.needle_force_control import disturbance_load

def test_queue_order_and_completion(tmp_path):
    assert len(CASES)==7
    for name,load in CASES:
        assert next_case(tmp_path)==(name,load)
        assert abs(load)<=.12
        assert disturbance_load(2000,load)==load
        assert disturbance_load(2250,load)==0
        (tmp_path/(name+".json")).write_text("{}")
    assert next_case(tmp_path) is None


def test_paired_metrics_fresh_control(monkeypatch):
    import numpy as np
    from types import SimpleNamespace
    import surgiguard.force_sweep_queue as queue
    a = np.zeros((4500, 5))
    a[:, 0] = .002*np.arange(1, 4501)
    a[250:, 1:3] = .08
    loaded = a.copy()
    loaded[2000:2250, 2] += .04
    calls = []
    def fake_run(mj, model, **kwargs):
        calls.append(kwargs)
        return a
    monkeypatch.setattr(queue, "run", fake_run)
    model = SimpleNamespace(opt=SimpleNamespace(timestep=.002))
    control, metrics = queue.paired_metrics(None, model, loaded, .04)
    assert control is a
    assert calls == [{"disturbance": True, "pulse_load": 0.}]
    assert np.isclose(metrics["pulse_force_delta_rmse_N"], .04)
    _, zero = queue.paired_metrics(None, model, a, 0.)
    assert all(value == 0 for value in zero.values())
    assert len(calls) == 1

def test_benchmark_rows_preserve_missing_and_provenance(tmp_path):
    import json
    import pytest
    from surgiguard.force_sweep_queue import benchmark_rows, PAIR_KEYS
    assert all(r["status"] == "missing" for r in benchmark_rows(tmp_path))
    data = dict(case="zero", pulse_load_N=0., source_sha="abc")
    path = tmp_path / "zero.json"
    path.write_text(json.dumps(data))
    assert benchmark_rows(tmp_path)[0]["status"] == "unpaired"
    data.update(matched_control_source_sha="abc")
    data.update({key: 0. for key in PAIR_KEYS})
    path.write_text(json.dumps(data))
    rows = benchmark_rows(tmp_path)
    assert rows[0]["status"] == "paired"
    assert rows[0]["source_sha"] == "abc"
    assert rows[1]["status"] == "missing"
    data[PAIR_KEYS[0]] = -1.
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="invalid paired metrics"):
        benchmark_rows(tmp_path)


def test_benchmark_svg_missing_and_zero(tmp_path):
    import xml.etree.ElementTree as ET
    from surgiguard.force_sweep_queue import benchmark_rows, benchmark_svg, PAIR_KEYS
    rows = benchmark_rows(tmp_path)
    rows[0].update(status="paired", **{k: 0. for k in PAIR_KEYS})
    root = ET.fromstring(benchmark_svg(rows))
    ns = {"s": "http://www.w3.org/2000/svg"}
    bars = root.findall(".//s:rect", ns)[1:]
    assert len(bars) == 4
    assert all(float(bar.attrib["width"]) == 0 for bar in bars)
    assert benchmark_svg(rows).count(">missing<") == 24


def test_benchmark_csv_preserves_evidence(tmp_path):
    import csv
    import io
    from surgiguard.force_sweep_queue import benchmark_rows, benchmark_csv, PAIR_KEYS
    rows = benchmark_rows(tmp_path)
    rows[0].update(status="paired", source_sha="abc", **{k: 0. for k in PAIR_KEYS})
    rows[1]["status"] = "unpaired"
    parsed = list(csv.DictReader(io.StringIO(benchmark_csv(rows))))
    assert len(parsed) == 7
    assert parsed[0]["source_sha"] == "abc"
    assert all(float(parsed[0][k]) == 0 for k in PAIR_KEYS)
    assert parsed[1]["status"] == "unpaired"
    assert parsed[2]["status"] == "missing"
    assert all(r[k] == "" for r in parsed[1:] for k in PAIR_KEYS)


def test_unpaired_source_provenance(tmp_path):
    import csv
    import io
    import json
    from surgiguard.force_sweep_queue import benchmark_rows, benchmark_csv, PAIR_KEYS
    (tmp_path / "zero.json").write_text(json.dumps(dict(case="zero", pulse_load_N=0., source_sha="old-revision", matched_control_source_sha="other-revision")))
    rows = benchmark_rows(tmp_path)
    assert rows[0]["status"] == "unpaired"
    assert rows[0]["source_sha"] == "old-revision"
    parsed = list(csv.DictReader(io.StringIO(benchmark_csv(rows))))
    assert parsed[0]["source_sha"] == "old-revision"
    assert all(parsed[0][key] == "" for key in PAIR_KEYS)
    assert parsed[1]["source_sha"] == ""

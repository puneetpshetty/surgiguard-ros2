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

import pytest
from surgiguard.tissue_surrogate import indentation_force


@pytest.mark.parametrize("depth,velocity,expected", [
    (-.001, .01, 0.), (0., .01, 0.), (.001, 0., .08),
    (.001, .01, .084), (.001, -.01, .076), (.001, -1., 0.),
])
def test_indentation(depth, velocity, expected):
    assert indentation_force(depth, velocity) == pytest.approx(expected)


@pytest.mark.parametrize("kwargs", [
    {"stiffness_N_m": 0.}, {"damping_N_s_m": -1.},
    {"stiffness_N_m": float("inf")},
])
def test_invalid_coefficients(kwargs):
    with pytest.raises(ValueError):
        indentation_force(.001, 0., **kwargs)


def test_nonfinite_depth():
    with pytest.raises(ValueError):
        indentation_force(float("nan"), 0.)


from surgiguard.tissue_surrogate import indentation_cycle


def test_elastic_cycle_zero_net_work():
    rows, work = indentation_cycle(damping_N_s_m=0., steps=20)
    assert len(rows) == 40
    assert work == pytest.approx(0., abs=1e-15)
    assert rows[19][5] == pytest.approx(.5 * 80 * .002**2)
    assert rows[0][0] == "loading"
    assert rows[-1][0] == "unloading"


def test_damped_cycle_positive_work():
    rows, work = indentation_cycle(steps=100)
    assert work > 0
    assert all(r[4] >= 0 for r in rows)
    assert all(a[1] < b[1] for a, b in zip(rows, rows[1:]))
    assert rows[0][3] == .01
    assert rows[-1][3] == -.01
    assert rows[-1][5] == work


@pytest.mark.parametrize("kwargs", [
    {"peak_depth_m": 0.}, {"speed_m_s": float("inf")},
    {"steps": 0}, {"steps": True}, {"damping_N_s_m": -1.},
])
def test_invalid_cycle(kwargs):
    with pytest.raises(ValueError):
        indentation_cycle(**kwargs)


from surgiguard.tissue_surrogate import puncture_step


def test_puncture_transition_and_persistence():
    force, state = puncture_step(.001, .01)
    assert force == pytest.approx(.084)
    assert state is False
    force, state = puncture_step(.002, .01, punctured=state)
    assert force == pytest.approx(.04)
    assert state is True
    assert puncture_step(.001, -.01, punctured=state) == (0., True)
    assert puncture_step(-.001, -.01, punctured=state) == (0., True)
    assert puncture_step(.001, .01, punctured=state) == (.04, True)


def test_no_puncture_without_advance():
    assert puncture_step(.002, 0.) == (.16, False)
    assert puncture_step(0., 1.) == (0., False)


def test_exact_threshold():
    assert puncture_step(.001, .01, threshold_N=.125,
                         stiffness_N_m=125., damping_N_s_m=0.) == (.04, True)


@pytest.mark.parametrize("kwargs", [
    {"threshold_N": 0.}, {"resistance_N": -.01},
    {"resistance_N": .12}, {"threshold_N": float("nan")},
    {"punctured": 1}, {"stiffness_N_m": -1.},
])
def test_invalid_puncture(kwargs):
    with pytest.raises(ValueError):
        puncture_step(.001, .01, **kwargs)


from surgiguard.tissue_surrogate import puncture_cycle


def test_sampled_puncture_event():
    rows, event, work = puncture_cycle(steps=100)
    assert event == 72
    assert len(rows) == 200
    assert not any(r[6] for r in rows[:event])
    assert all(r[6] for r in rows[event:])
    assert rows[event][4] == pytest.approx(.04)
    assert all(r[4] == 0. for r in rows[100:])
    assert work == pytest.approx(sum(r[4] * .00002 for r in rows[:100]))
    assert rows[-1][5] == work


def test_no_event_matches_indentation():
    rows, event, work = puncture_cycle(threshold_N=1.)
    baseline, expected = indentation_cycle()
    assert event is None
    assert [r[:6] for r in rows] == baseline
    assert work == expected


@pytest.mark.parametrize("kwargs", [
    {"steps": 0}, {"threshold_N": float("nan")}, {"resistance_N": -.01},
])
def test_invalid_puncture_cycle(kwargs):
    with pytest.raises(ValueError):
        puncture_cycle(**kwargs)


from surgiguard.tissue_surrogate import suture_tension


@pytest.mark.parametrize("length,velocity,expected", [
    (.019, .01, 0.), (.02, .01, 0.), (.022, 0., .1),
    (.022, .01, .101), (.022, -.01, .099), (.022, -2., 0.),
])
def test_suture_tension(length, velocity, expected):
    assert suture_tension(length, velocity) == pytest.approx(expected)


@pytest.mark.parametrize("kwargs", [
    {"rest_length_m": 0.}, {"stiffness_N_m": -1.},
    {"damping_N_s_m": -1.}, {"rest_length_m": float("nan")},
])
def test_invalid_suture_coefficients(kwargs):
    with pytest.raises(ValueError):
        suture_tension(.022, 0., **kwargs)


@pytest.mark.parametrize("length,velocity", [
    (-.01, 0.), (.022, float("inf")),
])
def test_invalid_suture_state(length, velocity):
    with pytest.raises(ValueError):
        suture_tension(length, velocity)


from surgiguard.tissue_surrogate import suture_cycle


def test_suture_elastic_cycle():
    rows, work = suture_cycle(damping_N_s_m=0.)
    assert len(rows) == 240
    assert rows[119][5] == pytest.approx(.5 * 50 * .004**2)
    assert work == pytest.approx(0., abs=1e-15)
    assert rows[0][4] == rows[-1][4] == 0.


def test_suture_damped_cycle():
    rows, work = suture_cycle()
    assert work > 0
    assert rows[-1][5] == work
    assert all(r[4] >= 0 for r in rows)
    assert all(a[1] < b[1] for a, b in zip(rows, rows[1:]))
    assert rows[119][3] == .01 and rows[120][3] == -.01


def test_suture_entirely_slack():
    rows, work = suture_cycle(peak_length_m=.019)
    assert work == 0.
    assert all(r[4] == 0. for r in rows)


@pytest.mark.parametrize("kwargs", [
    {"start_length_m": -.01}, {"peak_length_m": .018},
    {"speed_m_s": 0.}, {"steps": True}, {"steps": 0},
    {"rest_length_m": float("nan")},
])
def test_invalid_suture_cycle(kwargs):
    with pytest.raises(ValueError):
        suture_cycle(**kwargs)


from surgiguard.tissue_surrogate import suture_evidence


def test_suture_evidence_roundtrip():
    import csv
    import io
    import json
    sha = "a" * 40
    csv_text, metadata = suture_evidence(source_sha=sha, steps=12)
    rows, work = suture_cycle(steps=12)
    parsed = list(csv.DictReader(io.StringIO(csv_text)))
    summary = json.loads(metadata)
    assert len(parsed) == summary["sample_count"] == 24
    assert summary["source_sha"] == sha
    assert summary["protocol"]["steps"] == 12
    assert summary["evidence_type"] == "synthetic_analytical"
    assert summary["net_work_J"] == work
    assert summary["peak_tension_N"] == max(r[4] for r in rows)
    for actual, expected in zip(parsed, rows):
        assert actual["phase"] == expected[0]
        assert tuple(float(actual[k]) for k in
                     ("time_s", "length_m", "velocity_m_s", "tension_N", "work_J")) == expected[1:]
    assert suture_evidence(source_sha=sha, steps=12) == (csv_text, metadata)


@pytest.mark.parametrize("sha", ["", "a" * 39, "g" * 40, None])
def test_suture_evidence_invalid_sha(sha):
    with pytest.raises(ValueError):
        suture_evidence(source_sha=sha)


def test_suture_evidence_invalid_protocol():
    with pytest.raises(ValueError):
        suture_evidence(source_sha="a" * 40, steps=0)

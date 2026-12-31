import numpy as np
import pytest
from surgiguard.needle_mount import contact_model, measure

@pytest.mark.parametrize("offset,expected", [((0.,0.,.006),True),((0.,0.,.15),False)])
def test_mount(tmp_path,offset,expected):
    pytest.importorskip("mujoco")
    mj,m=contact_model(tmp_path/"mount.xml",offset)
    assert m.nq == 17 and m.nu == 16
    trace,c=measure(mj,m)
    assert trace.shape == (2000,8)
    assert c.shape == (100,4)
    assert np.isfinite(c).all()
    assert bool(np.any(c[:,2]>0)) == expected
    if expected:
        assert np.ptp(c[:,3]) > 1e-6
    assert np.max(np.abs(c[:,3])) < .016


def test_robot_only_loader_rejects_passive_mount(tmp_path):
    pytest.importorskip('mujoco')
    from surgiguard.modular_twin import setup
    path=tmp_path/'mount.xml'
    mj,m=contact_model(path)
    assert np.array_equal(m.actuator_trnid[:,0],np.arange(16))
    with pytest.raises(ValueError,match='unexpected modular model layout'):
        setup(path)


@pytest.mark.parametrize("normal", [np.nan, -np.inf, np.inf, -1., 2.])
def test_measure_normal_force_validation(monkeypatch, normal):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    def contact_force(model, data, index, wrench):
        wrench[0]=normal
    mj=SimpleNamespace(mj_name2id=lambda *args: 3,
                       mjtObj=SimpleNamespace(mjOBJ_GEOM=0),
                       mj_contactForce=contact_force)
    data=SimpleNamespace(ncon=1, contact=[SimpleNamespace(geom1=3, geom2=4)],
                         time=.002, qpos=[0.])
    def run(model_api, model, frame, observe_every):
        frame(data)
        trace=np.zeros((1,8)); trace[0,0]=data.time; trace[0,7]=data.ncon
        return trace
    monkeypatch.setattr(needle_mount, "run_mount", run)
    if not np.isfinite(normal):
        with pytest.raises(RuntimeError, match="nonfinite contact normal force"):
            measure(mj, None, physics_rate=True)
    else:
        _, contacts=measure(mj, None, physics_rate=True)
        assert contacts[0,2]==max(0.,normal)


def test_measure_rejects_missing_contact_geometry(monkeypatch):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    mj=SimpleNamespace(mj_name2id=lambda *args: -1,
                       mjtObj=SimpleNamespace(mjOBJ_GEOM=0))
    def unexpected_run(*args, **kwargs):
        pytest.fail("simulation started without contact surrogate")
    monkeypatch.setattr(needle_mount, "run_mount", unexpected_run)
    with pytest.raises(RuntimeError, match="missing contact surrogate geometry"):
        measure(mj, None, physics_rate=True)


def test_measure_rejects_missing_contact_samples(monkeypatch):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    mj=SimpleNamespace(mj_name2id=lambda *args: 3,
                       mjtObj=SimpleNamespace(mjOBJ_GEOM=0))
    monkeypatch.setattr(needle_mount, "run_mount", lambda *args, **kwargs: np.zeros((1,8)))
    with pytest.raises(RuntimeError, match="missing contact telemetry samples"):
        measure(mj, None, physics_rate=True)


def test_run_mount_rejects_missing_tip_site(monkeypatch):
    from types import SimpleNamespace
    from surgiguard.needle_mount import run_mount
    data=SimpleNamespace(qpos=np.zeros(17), mocap_pos=np.zeros((2,3)))
    mj=SimpleNamespace(MjData=lambda model: data, mj_forward=lambda *args: None,
                       mj_name2id=lambda *args: -1,
                       mjtObj=SimpleNamespace(mjOBJ_SITE=0))
    with pytest.raises(RuntimeError, match="missing needle tip site"):
        run_mount(mj, SimpleNamespace(opt=SimpleNamespace(timestep=.002)))


def test_contact_model_rejects_missing_tip_site(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    data=SimpleNamespace(qpos=np.zeros(16), mocap_pos=np.zeros((2,3)))
    mj=SimpleNamespace(MjData=lambda model: data, mj_forward=lambda *args: None,
                       mj_name2id=lambda *args: -1,
                       mjtObj=SimpleNamespace(mjOBJ_SITE=0))
    monkeypatch.setattr(needle_mount, "build", lambda path: None)
    monkeypatch.setattr(needle_mount, "setup", lambda path: (mj, None))
    with pytest.raises(RuntimeError, match="missing needle tip site"):
        contact_model(tmp_path/"mount.xml")


@pytest.mark.parametrize("stride", [0, -1, True, 1.5])
def test_run_mount_rejects_invalid_observation_stride(stride):
    from surgiguard.needle_mount import run_mount
    with pytest.raises(ValueError, match="observe_every must be a positive integer"):
        run_mount(None, None, observe_every=stride)


@pytest.mark.parametrize("dt", [0., -0.002, np.nan, np.inf])
def test_run_mount_rejects_invalid_timestep(dt):
    from types import SimpleNamespace
    from surgiguard.needle_mount import run_mount
    model=SimpleNamespace(opt=SimpleNamespace(timestep=dt))
    with pytest.raises(ValueError, match="mount timestep must be finite and positive"):
        run_mount(None, model)


@pytest.mark.parametrize("bad", [np.nan, np.inf, -np.inf])
def test_contact_model_rejects_nonfinite_tip(monkeypatch, tmp_path, bad):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    data=SimpleNamespace(qpos=np.zeros(16), mocap_pos=np.zeros((2,3)),
                         site_xpos=np.array([[bad, 0., 0.]]))
    mj=SimpleNamespace(MjData=lambda model: data, mj_forward=lambda *args: None,
                       mj_name2id=lambda *args: 0,
                       mjtObj=SimpleNamespace(mjOBJ_SITE=0))
    monkeypatch.setattr(needle_mount, "build", lambda path: None)
    monkeypatch.setattr(needle_mount, "setup", lambda path: (mj, None))
    with pytest.raises(RuntimeError, match="nonfinite needle tip position"):
        contact_model(tmp_path/"mount.xml")


@pytest.mark.parametrize("bad", [np.nan, np.inf, -np.inf])
def test_run_mount_rejects_nonfinite_initial_tip(bad):
    from types import SimpleNamespace
    from surgiguard.needle_mount import run_mount
    data=SimpleNamespace(qpos=np.zeros(17), mocap_pos=np.zeros((2,3)),
                         site_xpos=np.array([[bad, 0., 0.]]))
    mj=SimpleNamespace(MjData=lambda model: data, mj_forward=lambda *args: None,
                       mj_name2id=lambda *args: 0,
                       mjtObj=SimpleNamespace(mjOBJ_SITE=0))
    with pytest.raises(RuntimeError, match="nonfinite initial needle tip position"):
        run_mount(mj, SimpleNamespace(opt=SimpleNamespace(timestep=.002)))


@pytest.mark.parametrize("physics_rate,rows", [(True, 2), (False, 40)])
def test_measure_rejects_partial_contact_samples(monkeypatch, physics_rate, rows):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    mj=SimpleNamespace(mj_name2id=lambda *args: 3,
                       mjtObj=SimpleNamespace(mjOBJ_GEOM=0))
    data=SimpleNamespace(ncon=0, time=.002, qpos=[0.])
    def run(model_api, model, frame, observe_every):
        frame(data)
        return np.zeros((rows,8))
    monkeypatch.setattr(needle_mount, "run_mount", run)
    with pytest.raises(RuntimeError, match="incomplete contact telemetry samples"):
        measure(mj, None, physics_rate=physics_rate)


@pytest.mark.parametrize("physics_rate", [True, False])
@pytest.mark.parametrize("shift", [0., .002])
def test_measure_contact_timestamp_alignment(monkeypatch, physics_rate, shift):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    mj=SimpleNamespace(mj_name2id=lambda *args: 3,
                       mjtObj=SimpleNamespace(mjOBJ_GEOM=0))
    def run(model_api, model, frame, observe_every):
        trace=np.zeros((40,8))
        trace[:,0]=np.arange(1,41)*.002
        for t in trace[observe_every-1::observe_every,0]:
            frame(SimpleNamespace(ncon=0, time=t+shift, qpos=[0.]))
        return trace
    monkeypatch.setattr(needle_mount, "run_mount", run)
    if shift:
        with pytest.raises(RuntimeError, match="contact telemetry timestamps do not match trajectory"):
            measure(mj, None, physics_rate=physics_rate)
    else:
        trace, contacts=measure(mj, None, physics_rate=physics_rate)
        stride=1 if physics_rate else 20
        np.testing.assert_allclose(contacts[:,0], trace[stride-1::stride,0])


@pytest.mark.parametrize("offset,expected", [((0.,0.,.006), True), ((0.,0.,.15), False)])
def test_native_mount_sampling_parity(tmp_path, offset, expected):
    pytest.importorskip("mujoco")
    mj,m=contact_model(tmp_path/"parity.xml", offset)
    dense_trace,dense=measure(mj,m,physics_rate=True)
    sparse_trace,sparse=measure(mj,m)
    assert dense.shape == (2000,4)
    assert sparse.shape == (100,4)
    np.testing.assert_allclose(dense_trace,sparse_trace,rtol=0.,atol=1e-9)
    np.testing.assert_allclose(dense[19::20],sparse,rtol=0.,atol=1e-9)
    from surgiguard.needle_mount import validate_contact_control
    validate_contact_control(dense, expected)
    validate_contact_control(sparse, expected)


@pytest.mark.parametrize("physics_rate", [True, False])
@pytest.mark.parametrize("total", [0, 1, 2])
def test_measure_surrogate_count_consistency(monkeypatch, physics_rate, total):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    mj=SimpleNamespace(mj_name2id=lambda *args: 3,
                       mjtObj=SimpleNamespace(mjOBJ_GEOM=0),
                       mj_contactForce=lambda *args: None)
    def run(model_api, model, frame, observe_every):
        trace=np.zeros((40,8))
        trace[:,0]=np.arange(1,41)*.002
        trace[:,7]=total
        for t in trace[observe_every-1::observe_every,0]:
            frame(SimpleNamespace(ncon=1, time=t, qpos=[0.],
                                  contact=[SimpleNamespace(geom1=3, geom2=4)]))
        return trace
    monkeypatch.setattr(needle_mount, "run_mount", run)
    if total == 0:
        with pytest.raises(RuntimeError, match="surrogate contact count exceeds total"):
            measure(mj, None, physics_rate=physics_rate)
    else:
        _, contacts=measure(mj, None, physics_rate=physics_rate)
        assert np.all(contacts[:,1] == 1)


@pytest.mark.parametrize("physics_rate", [True, False])
@pytest.mark.parametrize("total", [-1., .5, np.nan, np.inf, 0., 2.])
def test_measure_total_count_validity(monkeypatch, physics_rate, total):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    mj=SimpleNamespace(mj_name2id=lambda *args: 3,
                       mjtObj=SimpleNamespace(mjOBJ_GEOM=0))
    def run(model_api, model, frame, observe_every):
        trace=np.zeros((40,8))
        trace[:,0]=np.arange(1,41)*.002
        trace[:,7]=total
        for t in trace[observe_every-1::observe_every,0]:
            frame(SimpleNamespace(ncon=0, time=t, qpos=[0.]))
        return trace
    monkeypatch.setattr(needle_mount, "run_mount", run)
    if not np.isfinite(total) or total < 0 or total != np.floor(total):
        with pytest.raises(RuntimeError, match="invalid total trajectory contact count"):
            measure(mj, None, physics_rate=physics_rate)
    else:
        _, contacts=measure(mj, None, physics_rate=physics_rate)
        assert np.all(contacts[:,1] == 0)


@pytest.mark.parametrize("total", [-1., .5, np.nan, np.inf, 0., 2.])
def test_measure_validates_unsampled_total_counts(monkeypatch, total):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    mj=SimpleNamespace(mj_name2id=lambda *args: 3,
                       mjtObj=SimpleNamespace(mjOBJ_GEOM=0))
    def run(model_api, model, frame, observe_every):
        trace=np.zeros((40,8))
        trace[:,0]=np.arange(1,41)*.002
        trace[0,7]=total
        for t in trace[observe_every-1::observe_every,0]:
            frame(SimpleNamespace(ncon=0, time=t, qpos=[0.]))
        return trace
    monkeypatch.setattr(needle_mount, "run_mount", run)
    if not np.isfinite(total) or total < 0 or total != np.floor(total):
        with pytest.raises(RuntimeError, match="invalid total trajectory contact count"):
            measure(mj, None)
    else:
        trace, contacts=measure(mj, None)
        assert trace[0,7] == total
        assert contacts.shape == (2,4)


@pytest.mark.parametrize("bad_time", [0., .004, .006, np.nan, np.inf])
def test_measure_rejects_invalid_unsampled_timestamps(monkeypatch, bad_time):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    mj=SimpleNamespace(mj_name2id=lambda *args: 3,
                       mjtObj=SimpleNamespace(mjOBJ_GEOM=0))
    def run(model_api, model, frame, observe_every):
        trace=np.zeros((40,8))
        trace[:,0]=np.arange(1,41)*.002
        trace[1,0]=bad_time
        for t in trace[observe_every-1::observe_every,0]:
            frame(SimpleNamespace(ncon=0, time=t, qpos=[0.]))
        return trace
    monkeypatch.setattr(needle_mount, "run_mount", run)
    if bad_time == .004:
        trace, contacts=measure(mj, None)
        assert contacts.shape == (2,4)
    else:
        with pytest.raises(RuntimeError, match="invalid trajectory timestamps"):
            measure(mj, None)


@pytest.mark.parametrize("column", [1, 4, 6])
@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf, .01])
def test_measure_validates_unsampled_positions(monkeypatch, column, value):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    mj=SimpleNamespace(mj_name2id=lambda *args: 3,
                       mjtObj=SimpleNamespace(mjOBJ_GEOM=0))
    def run(model_api, model, frame, observe_every):
        trace=np.zeros((40,8))
        trace[:,0]=np.arange(1,41)*.002
        trace[0,column]=value
        for t in trace[observe_every-1::observe_every,0]:
            frame(SimpleNamespace(ncon=0, time=t, qpos=[0.]))
        return trace
    monkeypatch.setattr(needle_mount, "run_mount", run)
    if not np.isfinite(value):
        with pytest.raises(RuntimeError, match="nonfinite trajectory positions"):
            measure(mj, None)
    else:
        trace, contacts=measure(mj, None)
        assert trace[0,column] == value
        assert contacts.shape == (2,4)


@pytest.mark.parametrize("shape", [(40,), (40,7), (40,9), (40,8)])
def test_measure_trajectory_layout(monkeypatch, shape):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    mj=SimpleNamespace(mj_name2id=lambda *args: 3,
                       mjtObj=SimpleNamespace(mjOBJ_GEOM=0))
    def run(model_api, model, frame, observe_every):
        trace=np.zeros(shape)
        times=np.arange(1,41)*.002
        if shape == (40,8):
            trace[:,0]=times
        for t in times[observe_every-1::observe_every]:
            frame(SimpleNamespace(ncon=0, time=t, qpos=[0.]))
        return trace
    monkeypatch.setattr(needle_mount, "run_mount", run)
    if shape != (40,8):
        with pytest.raises(RuntimeError, match="invalid mount trajectory layout"):
            measure(mj, None)
    else:
        trace, contacts=measure(mj, None)
        assert trace.shape == (40,8)
        assert contacts.shape == (2,4)


@pytest.mark.parametrize("first_time", [-.002, 0., .002])
def test_measure_requires_positive_first_timestamp(monkeypatch, first_time):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    mj=SimpleNamespace(mj_name2id=lambda *args: 3,
                       mjtObj=SimpleNamespace(mjOBJ_GEOM=0))
    def run(model_api, model, frame, observe_every):
        trace=np.zeros((40,8))
        trace[:,0]=np.arange(1,41)*.002
        trace[0,0]=first_time
        for t in trace[observe_every-1::observe_every,0]:
            frame(SimpleNamespace(ncon=0, time=t, qpos=[0.]))
        return trace
    monkeypatch.setattr(needle_mount, "run_mount", run)
    if first_time <= 0:
        with pytest.raises(RuntimeError, match="invalid trajectory timestamps"):
            measure(mj, None)
    else:
        trace, contacts=measure(mj, None)
        assert trace[0,0] == first_time
        assert contacts.shape == (2,4)


@pytest.mark.parametrize("physics_rate", [True, False])
def test_measure_preserves_falsey_frame_callback_cadence(monkeypatch, physics_rate):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    mj=SimpleNamespace(mj_name2id=lambda *args: 3,
                       mjtObj=SimpleNamespace(mjOBJ_GEOM=0))
    class Frame:
        def __init__(self):
            self.times=[]
        def __bool__(self):
            return False
        def __call__(self, data):
            self.times.append(data.time)
    callback=Frame()
    def run(model_api, model, frame, observe_every):
        trace=np.zeros((40,8))
        trace[:,0]=np.arange(1,41)*.002
        for t in trace[observe_every-1::observe_every,0]:
            frame(SimpleNamespace(ncon=0, time=t, qpos=[0.]))
        return trace
    monkeypatch.setattr(needle_mount, "run_mount", run)
    trace, contacts=measure(mj, None, callback, physics_rate=physics_rate)
    np.testing.assert_array_equal(callback.times, trace[19::20,0])
    assert len(contacts) == (40 if physics_rate else 2)


@pytest.mark.parametrize("offset", [0.006, [0., 0.], [[0., 0., .006]],
                                    [0., 0., 0., 0.], [0., np.nan, 0.],
                                    [0., 0., np.inf]])
def test_contact_model_rejects_invalid_offset_before_build(monkeypatch, tmp_path, offset):
    from surgiguard import needle_mount
    def unexpected_build(path):
        pytest.fail("invalid offset reached model generation")
    monkeypatch.setattr(needle_mount, "build", unexpected_build)
    with pytest.raises(ValueError, match="mount offset must be a finite Cartesian three-vector"):
        contact_model(tmp_path / "mount.xml", offset)


@pytest.mark.parametrize("rows", [39, 40, 41])
def test_measure_requires_complete_decimation_interval(monkeypatch, rows):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    mj=SimpleNamespace(mj_name2id=lambda *args: 3,
                       mjtObj=SimpleNamespace(mjOBJ_GEOM=0))
    def run(model_api, model, frame, observe_every):
        trace=np.zeros((rows,8))
        trace[:,0]=np.arange(1,rows+1)*.002
        for t in trace[observe_every-1::observe_every,0]:
            frame(SimpleNamespace(ncon=0, time=t, qpos=[0.]))
        return trace
    monkeypatch.setattr(needle_mount, "run_mount", run)
    if rows % 20:
        with pytest.raises(RuntimeError, match="incomplete mount observation interval"):
            measure(mj, None)
    else:
        trace, contacts=measure(mj, None)
        assert contacts.shape == (2,4)


@pytest.mark.parametrize("clock_scale", [0., 1., 2.])
def test_run_mount_checks_native_clock(monkeypatch, clock_scale):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    dt=.002
    def data(model):
        return SimpleNamespace(qpos=np.zeros(17), qvel=np.zeros(17),
                               mocap_pos=np.zeros((2,3)), site_xpos=np.zeros((1,3)),
                               ctrl=np.zeros(16), qfrc_bias=np.zeros(17),
                               qfrc_passive=np.zeros(17), ncon=0, time=0.)
    def step(model, d):
        d.time += dt*clock_scale
    mj=SimpleNamespace(MjData=data, mj_forward=lambda *args: None,
                       mj_step=step, mj_name2id=lambda *args: 0,
                       mjtObj=SimpleNamespace(mjOBJ_SITE=0))
    model=SimpleNamespace(opt=SimpleNamespace(timestep=dt),
                          actuator_ctrlrange=np.tile([-1.,1.], (16,1)))
    monkeypatch.setattr(needle_mount, "cartesian_target", lambda start,t: start)
    monkeypatch.setattr(needle_mount, "solve_tip", lambda *args: np.zeros(16))
    if clock_scale != 1.:
        with pytest.raises(RuntimeError, match="mount simulation clock diverged"):
            needle_mount.run_mount(mj,model)
    else:
        times=[]
        trace=needle_mount.run_mount(mj,model,lambda d: times.append(d.time))
        np.testing.assert_array_equal(trace[19::20,0],times)
        np.testing.assert_allclose(trace[:,0],np.arange(1,2001)*dt,rtol=0.,atol=1e-9)


@pytest.mark.parametrize("bad", [np.nan, np.inf, -np.inf])
def test_run_mount_rejects_nonfinite_ik_before_step(monkeypatch, bad):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    def data(model):
        return SimpleNamespace(qpos=np.zeros(17), mocap_pos=np.zeros((2,3)),
                               site_xpos=np.zeros((1,3)))
    def unexpected_step(*args):
        pytest.fail("invalid IK target reached physics step")
    mj=SimpleNamespace(MjData=data, mj_forward=lambda *args: None,
                       mj_step=unexpected_step, mj_name2id=lambda *args: 0,
                       mjtObj=SimpleNamespace(mjOBJ_SITE=0))
    model=SimpleNamespace(opt=SimpleNamespace(timestep=.002))
    monkeypatch.setattr(needle_mount, "cartesian_target", lambda start,t: start)
    target=np.zeros(16)
    target[15]=bad
    monkeypatch.setattr(needle_mount, "solve_tip", lambda *args: target)
    with pytest.raises(RuntimeError, match="nonfinite mount IK target"):
        needle_mount.run_mount(mj,model)


@pytest.mark.parametrize("bias", [np.nan, np.inf, -np.inf, 10., -10.])
def test_run_mount_validates_command_before_clipping(monkeypatch, bias):
    from types import SimpleNamespace
    from surgiguard import needle_mount
    dt=.002
    def data(model):
        d=SimpleNamespace(qpos=np.zeros(17), qvel=np.zeros(17),
                          mocap_pos=np.zeros((2,3)), site_xpos=np.zeros((1,3)),
                          ctrl=np.zeros(16), qfrc_bias=np.zeros(17),
                          qfrc_passive=np.zeros(17), ncon=0, time=0.)
        d.qfrc_bias[15]=bias
        return d
    def step(model, d):
        assert np.isfinite(bias), "invalid command reached physics"
        assert d.ctrl[15] == np.clip(bias, -1., 1.)
        d.time += dt
    mj=SimpleNamespace(MjData=data, mj_forward=lambda *args: None,
                       mj_step=step, mj_name2id=lambda *args: 0,
                       mjtObj=SimpleNamespace(mjOBJ_SITE=0))
    model=SimpleNamespace(opt=SimpleNamespace(timestep=dt),
                          actuator_ctrlrange=np.tile([-1.,1.], (16,1)))
    monkeypatch.setattr(needle_mount, "cartesian_target", lambda start,t: start)
    monkeypatch.setattr(needle_mount, "solve_tip", lambda *args: np.zeros(16))
    if not np.isfinite(bias):
        with pytest.raises(RuntimeError, match="nonfinite mount controller command"):
            needle_mount.run_mount(mj,model)
    else:
        assert needle_mount.run_mount(mj,model).shape == (2000,8)


@pytest.mark.parametrize("force,expected", [(0.,False),(1.,True),(0.,True),(1.,False)])
def test_validate_contact_control(force, expected):
    from surgiguard.needle_mount import validate_contact_control
    contacts=np.zeros((2,4))
    contacts[:,0]=[.04,.08]
    contacts[1,2]=force
    contacts[1,1]=int(force > 0)
    if bool(force > 0) == expected:
        validate_contact_control(contacts, expected)
    else:
        with pytest.raises(RuntimeError, match="contact control failed"):
            validate_contact_control(contacts, expected)


@pytest.mark.parametrize("contacts", [np.empty((0,4)), np.zeros((2,3)), np.zeros(4)])
def test_contact_control_rejects_invalid_layout(contacts):
    from surgiguard.needle_mount import validate_contact_control
    with pytest.raises(RuntimeError, match="invalid contact control layout"):
        validate_contact_control(contacts, False)


@pytest.mark.parametrize("force", [np.nan, np.inf, -np.inf, -1.])
@pytest.mark.parametrize("expected", [True, False])
def test_contact_control_rejects_invalid_force(force, expected):
    from surgiguard.needle_mount import validate_contact_control
    contacts=np.zeros((2,4))
    contacts[0,2]=1.
    contacts[1,2]=force
    with pytest.raises(RuntimeError, match="invalid contact control telemetry"):
        validate_contact_control(contacts, expected)


@pytest.mark.parametrize("count,force,valid", [(-1.,0.,False),(.5,0.,False),(0.,1.,False),(1.,0.,True),(1.,1.,True),(0.,0.,True)])
def test_contact_control_count_consistency(count, force, valid):
    from surgiguard.needle_mount import validate_contact_control
    contacts=np.array([[.04,count,force,0.]])
    if valid:
        validate_contact_control(contacts, force > 0)
    else:
        with pytest.raises(RuntimeError, match="invalid contact control count"):
            validate_contact_control(contacts, force > 0)


@pytest.mark.parametrize("times,valid", [([0.,.04],False), ([-.04,.04],False), ([.04,.04],False), ([.08,.04],False), ([.04,.08],True)])
@pytest.mark.parametrize("expected", [True,False])
def test_contact_control_timestamp_order(times, valid, expected):
    from surgiguard.needle_mount import validate_contact_control
    contacts=np.zeros((2,4))
    contacts[:,0]=times
    contacts[1,1:3]=int(expected)
    if valid:
        validate_contact_control(contacts, expected)
    else:
        with pytest.raises(RuntimeError, match="invalid contact control timestamps"):
            validate_contact_control(contacts, expected)


@pytest.mark.parametrize("qualified", [False, True])
@pytest.mark.parametrize("stale_summary", [False, True])
def test_mount_main_qualifies_before_publishing_evidence(monkeypatch, tmp_path, qualified, stale_summary):
    import subprocess
    from types import SimpleNamespace
    from surgiguard import needle_mount
    monkeypatch.chdir(tmp_path)
    if stale_summary:
        previous = tmp_path / "results" / "needle_mount" / "summary.json"
        previous.parent.mkdir(parents=True)
        previous.write_text("{}")
        for name in ("contact.csv", "trace.csv"):
            (previous.parent / name).write_text("stale")
        old_media = tmp_path / "media" / "needle_mount"
        old_media.mkdir(parents=True)
        (old_media / "v0.42.1_needle_mount.mp4").write_bytes(b"stale video")
        (old_media / "unrelated.txt").write_text("preserve")
    camera=SimpleNamespace(lookat=np.zeros(3))
    renderer=SimpleNamespace(close=lambda: None)
    mj=SimpleNamespace(MjvCamera=lambda: camera, mjv_defaultCamera=lambda c: None,
                       Renderer=lambda *args, **kwargs: renderer)
    proc=SimpleNamespace(stdin=SimpleNamespace(close=lambda: None), wait=lambda timeout: 0)
    from pathlib import Path
    def popen(args, **kwargs):
        assert kwargs["bufsize"] == 0
        assert kwargs["stdin"] == subprocess.PIPE
        Path(args[-1]).write_bytes(b"mock video")
        return proc
    monkeypatch.setattr(subprocess, "Popen", popen)
    monkeypatch.setattr(needle_mount, "contact_model", lambda path: (mj, None))
    monkeypatch.setattr(needle_mount, "measure", lambda *args: (
        np.zeros((1,8)), np.array([[.04,float(qualified),float(qualified),0.]])))
    if qualified:
        needle_mount.main()
    else:
        with pytest.raises(RuntimeError, match="positive contact control failed"):
            needle_mount.main()
    for name in ("contact.csv", "trace.csv", "summary.json"):
        assert (tmp_path / "results" / "needle_mount" / name).exists() == qualified
    media = tmp_path / "media" / "needle_mount"
    expected = (["v0.42.1_needle_mount.mp4"] if qualified else []) + (["unrelated.txt"] if stale_summary else [])
    assert sorted(p.name for p in media.iterdir()) == sorted(expected)
    if qualified:
        assert (media / "v0.42.1_needle_mount.mp4").read_bytes() == b"mock video"
    if stale_summary:
        assert (media / "unrelated.txt").read_text() == "preserve"


@pytest.mark.parametrize("fail_write", [False, True])
def test_mount_summary_publication_is_atomic(monkeypatch, tmp_path, fail_write):
    import json
    import subprocess
    from pathlib import Path
    from types import SimpleNamespace
    from surgiguard import needle_mount
    monkeypatch.chdir(tmp_path)
    camera=SimpleNamespace(lookat=np.zeros(3))
    mj=SimpleNamespace(MjvCamera=lambda: camera, mjv_defaultCamera=lambda c: None,
                       Renderer=lambda *args, **kwargs: SimpleNamespace(close=lambda: None))
    proc=SimpleNamespace(stdin=SimpleNamespace(close=lambda: None), wait=lambda timeout: 0)
    def popen(args, **kwargs):
        Path(args[-1]).write_bytes(b"mock video")
        return proc
    monkeypatch.setattr(subprocess, "Popen", popen)
    monkeypatch.setattr(needle_mount, "contact_model", lambda path: (mj, None))
    monkeypatch.setattr(needle_mount, "measure", lambda *args: (
        np.zeros((1,8)), np.array([[.04,1.,1.,0.]])))
    out=tmp_path/"results"/"needle_mount"
    original=Path.write_text
    def write_text(path, data, *args, **kwargs):
        if path.name == "summary.json":
            assert not (out/"summary.json").exists()
            if fail_write:
                original(path, "{", *args, **kwargs)
                raise OSError("injected summary write failure")
        return original(path, data, *args, **kwargs)
    monkeypatch.setattr(Path, "write_text", write_text)
    if fail_write:
        with pytest.raises(OSError, match="injected summary write failure"):
            needle_mount.main()
        assert not (out/"summary.json").exists()
    else:
        needle_mount.main()
        assert json.loads((out/"summary.json").read_text())["contact_frames"] == 1
    for name in ("contact.csv", "trace.csv"):
        assert (out/name).exists() == (not fail_write)
    video = tmp_path/"media"/"needle_mount"/"v0.42.1_needle_mount.mp4"
    assert video.exists() == (not fail_write)
    assert not any(p.is_dir() for p in out.iterdir())


def test_mount_closes_renderer_when_encoder_start_fails(monkeypatch, tmp_path):
    import subprocess
    from types import SimpleNamespace
    from surgiguard import needle_mount
    monkeypatch.chdir(tmp_path)
    closed=[]
    camera=SimpleNamespace(lookat=np.zeros(3))
    mj=SimpleNamespace(MjvCamera=lambda: camera, mjv_defaultCamera=lambda c: None,
                       Renderer=lambda *args, **kwargs: SimpleNamespace(close=lambda: closed.append(True)))
    monkeypatch.setattr(needle_mount, "contact_model", lambda path: (mj, None))
    def fail(*args, **kwargs):
        raise OSError("encoder unavailable")
    monkeypatch.setattr(subprocess, "Popen", fail)
    with pytest.raises(OSError, match="encoder unavailable"):
        needle_mount.main()
    assert closed == [True]
    assert not list((tmp_path/"media"/"needle_mount").iterdir())
    assert not (tmp_path/"results"/"needle_mount"/"summary.json").exists()


@pytest.mark.parametrize("failure", ["renderer", "stdin"])
def test_mount_reaps_encoder_on_cleanup_failure(monkeypatch, tmp_path, failure):
    import subprocess
    from types import SimpleNamespace
    from surgiguard import needle_mount
    monkeypatch.chdir(tmp_path)
    calls=[]
    def cleanup(name):
        calls.append(name)
        if name == failure:
            raise OSError("injected cleanup failure")
    camera=SimpleNamespace(lookat=np.zeros(3))
    mj=SimpleNamespace(MjvCamera=lambda: camera, mjv_defaultCamera=lambda c: None,
                       Renderer=lambda *args, **kwargs: SimpleNamespace(close=lambda: cleanup("renderer")))
    proc=SimpleNamespace(stdin=SimpleNamespace(close=lambda: cleanup("stdin")),
                         wait=lambda timeout: calls.append("wait") or 0)
    monkeypatch.setattr(subprocess, "Popen", lambda *args, **kwargs: proc)
    monkeypatch.setattr(needle_mount, "contact_model", lambda path: (mj, None))
    monkeypatch.setattr(needle_mount, "measure", lambda *args: (
        np.zeros((1,8)), np.array([[.04,1.,1.,0.]])))
    with pytest.raises(OSError, match="injected cleanup failure"):
        needle_mount.main()
    assert calls == ["renderer", "stdin", "wait"]
    assert not list((tmp_path/"media"/"needle_mount").iterdir())
    assert not (tmp_path/"results"/"needle_mount"/"summary.json").exists()


@pytest.mark.parametrize("hang", [False, True])
def test_mount_encoder_shutdown_timeout(monkeypatch, tmp_path, hang):
    import subprocess
    from pathlib import Path
    from types import SimpleNamespace
    from surgiguard import needle_mount
    monkeypatch.chdir(tmp_path)
    calls=[]
    def wait(timeout):
        calls.append(timeout)
        if hang and timeout == 30:
            raise subprocess.TimeoutExpired("ffmpeg", timeout)
        return 0
    proc=SimpleNamespace(stdin=SimpleNamespace(close=lambda: None),
                         wait=wait, kill=lambda: calls.append("kill"))
    camera=SimpleNamespace(lookat=np.zeros(3))
    mj=SimpleNamespace(MjvCamera=lambda: camera, mjv_defaultCamera=lambda c: None,
                       Renderer=lambda *args, **kwargs: SimpleNamespace(close=lambda: None))
    def popen(args, **kwargs):
        Path(args[-1]).write_bytes(b"mock video")
        return proc
    monkeypatch.setattr(subprocess, "Popen", popen)
    monkeypatch.setattr(needle_mount, "contact_model", lambda path: (mj, None))
    monkeypatch.setattr(needle_mount, "measure", lambda *args: (
        np.zeros((1,8)), np.array([[.04,1.,1.,0.]])))
    if hang:
        with pytest.raises(RuntimeError, match="mount encoder shutdown timed out"):
            needle_mount.main()
        assert calls == [30, "kill", 10]
    else:
        needle_mount.main()
        assert calls == [30]
    for name in ("contact.csv", "trace.csv", "summary.json"):
        assert (tmp_path/"results"/"needle_mount"/name).exists() == (not hang)
    assert bool(list((tmp_path/"media"/"needle_mount").iterdir())) == (not hang)


@pytest.mark.parametrize("counts,valid", [([0],False),([2,0],False),([None],False),([4],True),([2,2],True),([1,3],True),([5],False),([True],False)])
def test_mount_encoder_frame_write(counts, valid):
    from types import SimpleNamespace
    from surgiguard.needle_mount import write_encoder_frame
    calls = []
    results = iter(counts)
    def write(payload):
        calls.append(bytes(payload))
        return next(results)
    stream = SimpleNamespace(write=write)
    if valid:
        write_encoder_frame(stream, b"abcd")
    else:
        with pytest.raises(RuntimeError, match="incomplete mount encoder frame write"):
            write_encoder_frame(stream, b"abcd")
    assert calls == [b"abcd"] + ([b"abcd"[counts[0]:]] if len(counts) > 1 else [])


def test_mount_encoder_retries_interrupted_write():
    from types import SimpleNamespace
    from surgiguard.needle_mount import write_encoder_frame
    calls = []
    def write(payload):
        calls.append(bytes(payload))
        if len(calls) == 2:
            raise InterruptedError("injected interruption")
        return 2
    write_encoder_frame(SimpleNamespace(write=write), b"abcd")
    assert calls == [b"abcd", b"cd", b"cd"]


def test_mount_encoder_repeated_interruptions_fail():
    from types import SimpleNamespace
    from surgiguard.needle_mount import write_encoder_frame
    calls = []
    def write(payload):
        calls.append(bytes(payload))
        raise InterruptedError("injected interruption")
    with pytest.raises(InterruptedError):
        write_encoder_frame(SimpleNamespace(write=write), b"abcd")
    assert calls == [b"abcd", b"abcd"]


def test_mount_encoder_exit_race_still_reaps():
    import subprocess
    from types import SimpleNamespace
    from surgiguard.needle_mount import wait_encoder
    calls = []

    def wait(timeout):
        calls.append(timeout)
        if timeout == 30:
            raise subprocess.TimeoutExpired("ffmpeg", timeout)
        return 0

    def kill():
        raise ProcessLookupError("encoder already exited")

    with pytest.raises(RuntimeError, match="mount encoder shutdown timed out"):
        wait_encoder(SimpleNamespace(wait=wait, kill=kill))
    assert calls == [30, 10]



def test_mount_encoder_reap_timeout_is_explicit():
    import subprocess
    from types import SimpleNamespace
    from surgiguard.needle_mount import wait_encoder
    calls = []

    def wait(timeout):
        calls.append(timeout)
        raise subprocess.TimeoutExpired("ffmpeg", timeout)

    with pytest.raises(RuntimeError, match="could not be reaped") as error:
        wait_encoder(SimpleNamespace(wait=wait, kill=lambda: calls.append("kill")))
    assert isinstance(error.value.__cause__, subprocess.TimeoutExpired)
    assert calls == [30, "kill", 10]


@pytest.mark.parametrize("count", [2, 4])
def test_mount_encoder_rejects_late_returning_write(monkeypatch, count):
    import time
    from types import SimpleNamespace
    from surgiguard.needle_mount import write_encoder_frame
    clock = iter([0., 0., 31.])
    monkeypatch.setattr(time, "monotonic", lambda: next(clock))
    calls = []
    def write(payload):
        calls.append(bytes(payload))
        return count
    with pytest.raises(RuntimeError, match="frame write timed out"):
        write_encoder_frame(SimpleNamespace(write=write), b"abcd")
    assert calls == [b"abcd"]



def test_mount_encoder_rejects_empty_frame():
    from types import SimpleNamespace
    from surgiguard.needle_mount import write_encoder_frame
    calls = []
    with pytest.raises(RuntimeError, match="empty mount encoder frame"):
        write_encoder_frame(SimpleNamespace(write=lambda payload: calls.append(payload)), b"")
    assert calls == []


@pytest.mark.parametrize("strided", [False, True])
def test_mount_encoder_counts_bytes_not_elements(strided):
    from array import array
    from types import SimpleNamespace
    from surgiguard.needle_mount import write_encoder_frame
    data = array("H", [1, 2, 3, 4])
    payload = memoryview(data)[::2] if strided else memoryview(data)
    calls = []
    def write(chunk):
        calls.append(bytes(chunk))
        return min(3, len(chunk))
    stream = SimpleNamespace(write=write)
    if strided:
        with pytest.raises(RuntimeError, match="noncontiguous mount encoder frame"):
            write_encoder_frame(stream, payload)
        assert not calls
    else:
        write_encoder_frame(stream, payload)
        expected = data.tobytes()
        assert calls == [expected[i:] for i in range(0, len(expected), 3)]



@pytest.mark.parametrize("blocked", [False, True])
def test_mount_posix_pipe_deadline(blocked):
    import os
    from surgiguard.needle_mount import write_mount_pipe_frame
    if os.name != "posix":
        pytest.skip("POSIX nonblocking pipe")
    reader, writer = os.pipe()
    try:
        with os.fdopen(writer, "wb", buffering=0) as stream:
            if blocked:
                os.set_blocking(writer, False)
                while True:
                    try:
                        os.write(writer, b"x" * 4096)
                    except BlockingIOError:
                        break
                os.set_blocking(writer, True)
                with pytest.raises(RuntimeError, match="frame write timed out"):
                    write_mount_pipe_frame(stream, b"abcd", timeout=.05)
            else:
                write_mount_pipe_frame(stream, b"abcd", timeout=1)
                assert os.read(reader, 4) == b"abcd"
            assert os.get_blocking(writer)
    finally:
        os.close(reader)


@pytest.mark.parametrize("expire", [False, True])
def test_mount_posix_interrupted_readiness(monkeypatch, expire):
    import os
    import select
    import time
    from surgiguard.needle_mount import write_mount_pipe_frame
    if os.name != "posix":
        pytest.skip("POSIX nonblocking pipe")
    reader, writer = os.pipe()
    calls = []
    clock = [0.]
    monkeypatch.setattr(time, "monotonic", lambda: clock[0])
    def readiness(readers, writers, errors, budget):
        calls.append(budget)
        if len(calls) == 1:
            clock[0] = 2. if expire else .25
            raise InterruptedError("injected readiness interruption")
        return [], writers, []
    monkeypatch.setattr(select, "select", readiness)
    try:
        with os.fdopen(writer, "wb", buffering=0) as stream:
            if expire:
                with pytest.raises(RuntimeError, match="frame write timed out"):
                    write_mount_pipe_frame(stream, b"abcd", timeout=1)
                assert calls == [1.]
                os.set_blocking(reader, False)
                with pytest.raises(BlockingIOError):
                    os.read(reader, 4)
            else:
                write_mount_pipe_frame(stream, b"abcd", timeout=1)
                assert calls == [1., .75]
                assert os.read(reader, 4) == b"abcd"
            assert os.get_blocking(writer)
    finally:
        os.close(reader)


def test_mount_posix_late_readiness_does_not_write(monkeypatch):
    import os
    import select
    import time
    from surgiguard.needle_mount import write_mount_pipe_frame
    if os.name != "posix":
        pytest.skip("POSIX nonblocking pipe")
    reader, writer = os.pipe()
    clock = [0.]
    monkeypatch.setattr(time, "monotonic", lambda: clock[0])
    def readiness(readers, writers, errors, budget):
        clock[0] = 1.
        return [], writers, []
    monkeypatch.setattr(select, "select", readiness)
    try:
        with os.fdopen(writer, "wb", buffering=0) as stream:
            with pytest.raises(RuntimeError, match="frame write timed out"):
                write_mount_pipe_frame(stream, b"abcd", timeout=1)
            assert os.get_blocking(writer)
            os.set_blocking(reader, False)
            with pytest.raises(BlockingIOError):
                os.read(reader, 4)
    finally:
        os.close(reader)


@pytest.mark.parametrize("timeout", [0., -1., float("nan"), float("inf")])
def test_mount_pipe_rejects_invalid_timeout(timeout):
    from types import SimpleNamespace
    from surgiguard.needle_mount import write_mount_pipe_frame
    calls = []
    with pytest.raises(ValueError, match="finite and positive"):
        write_mount_pipe_frame(SimpleNamespace(write=lambda data: calls.append(data)), b"abcd", timeout=timeout)
    assert not calls


def test_mount_fallback_honors_requested_timeout(monkeypatch):
    import time
    from types import SimpleNamespace
    from surgiguard.needle_mount import write_mount_pipe_frame
    clock = iter([0., 0., .5])
    monkeypatch.setattr(time, "monotonic", lambda: next(clock))
    with pytest.raises(RuntimeError, match="frame write timed out"):
        write_mount_pipe_frame(SimpleNamespace(write=lambda data: len(data)), b"abcd", timeout=.25)


@pytest.mark.parametrize("timeout", [0., -1., float("nan"), float("inf"), -float("inf")])
def test_mount_direct_encoder_rejects_invalid_timeout(timeout):
    from types import SimpleNamespace
    from surgiguard.needle_mount import write_encoder_frame
    calls = []
    with pytest.raises(ValueError, match="finite and positive"):
        write_encoder_frame(SimpleNamespace(write=lambda data: calls.append(data)), b"abcd", timeout=timeout)
    assert not calls



@pytest.mark.parametrize("blocked", [False, True])
@pytest.mark.parametrize("no_progress", [None, 0])
def test_mount_windows_nonblocking_poll(monkeypatch, blocked, no_progress):
    import os
    import time
    from types import SimpleNamespace
    from surgiguard.needle_mount import write_windows_pipe_frame
    clock = [0.]
    modes = []
    calls = []
    monkeypatch.setattr(os, "get_blocking", lambda fd: True)
    monkeypatch.setattr(os, "set_blocking", lambda fd, mode: modes.append(mode))
    monkeypatch.setattr(time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(time, "sleep", lambda delay: clock.__setitem__(0, clock[0] + delay))
    def write(fd, data):
        assert fd == 42
        calls.append(bytes(data))
        if blocked or len(calls) == 1:
            return no_progress
        return min(2, len(data))
    monkeypatch.setattr(os, "write", write)
    stream = SimpleNamespace(fileno=lambda: 42)
    if blocked:
        with pytest.raises(RuntimeError, match="frame write timed out"):
            write_windows_pipe_frame(stream, b"abcd", timeout=.01)
        assert calls == [b"abcd", b"abcd"]
    else:
        write_windows_pipe_frame(stream, b"abcd", timeout=.02)
        assert calls == [b"abcd", b"abcd", b"cd"]
    assert modes == [False, True]


def test_mount_windows_native_pipe_saturation_recovery():
    import os
    import sys
    from surgiguard.needle_mount import write_mount_pipe_frame
    if os.name != "nt" or sys.version_info < (3, 12):
        pytest.skip("Windows Python 3.12+ anonymous pipe")
    reader, writer = os.pipe()
    try:
        with os.fdopen(writer, "wb", buffering=0) as stream:
            os.set_blocking(writer, False)
            filled = 0
            while filled < 1024 * 1024:
                try:
                    count = os.write(writer, b"x" * 4096)
                except BlockingIOError:
                    break
                if count == 0:
                    break
                filled += count
            assert 0 < filled < 1024 * 1024
            os.set_blocking(writer, True)
            with pytest.raises(RuntimeError, match="frame write timed out"):
                write_mount_pipe_frame(stream, b"abcd", timeout=.05)
            assert os.get_blocking(writer)
            os.set_blocking(reader, False)
            drained = bytearray()
            while len(drained) < filled:
                chunk = os.read(reader, min(4096, filled - len(drained)))
                assert chunk
                drained.extend(chunk)
            assert drained == b"x" * filled
            write_mount_pipe_frame(stream, b"abcd", timeout=1)
            assert os.read(reader, 4) == b"abcd"
            assert os.get_blocking(writer)
    finally:
        os.close(reader)


def test_mount_legacy_windows_raw_pipe_fails_closed(monkeypatch):
    import io
    import os
    import sys
    from surgiguard import needle_mount
    calls = []
    with io.FileIO(os.devnull, "wb") as stream:
        with monkeypatch.context() as patch:
            patch.setattr(os, "name", "nt")
            patch.setattr(sys, "version_info", (3, 11))
            patch.setattr(needle_mount, "write_encoder_frame", lambda *a, **kw: calls.append("sync"))
            patch.setattr(needle_mount, "write_windows_pipe_frame", lambda *a, **kw: calls.append("poll"))
            with pytest.raises(RuntimeError, match="requires Python 3.12"):
                needle_mount.write_mount_pipe_frame(stream, b"abcd")
    assert not calls


@pytest.mark.parametrize("platform,version,rejected", [("nt", (3, 11), True), ("nt", (3, 12), False), ("posix", (3, 11), False)])
def test_mount_encoder_runtime_preflight(monkeypatch, platform, version, rejected):
    import os
    import sys
    from surgiguard import needle_mount
    with monkeypatch.context() as patch:
        patch.setattr(os, "name", platform)
        patch.setattr(sys, "version_info", version)
        if rejected:
            with pytest.raises(RuntimeError, match="requires Python 3.12"):
                needle_mount.validate_mount_encoder_runtime()
        else:
            needle_mount.validate_mount_encoder_runtime()


def test_mount_preflight_precedes_model_setup(monkeypatch, tmp_path):
    from surgiguard import needle_mount
    monkeypatch.chdir(tmp_path)
    out = tmp_path / "results" / "needle_mount"
    out.mkdir(parents=True)
    summary = out / "summary.json"
    summary.write_text("stale")
    def reject():
        raise RuntimeError("unsupported encoder runtime")
    monkeypatch.setattr(needle_mount, "validate_mount_encoder_runtime", reject)
    monkeypatch.setattr(needle_mount, "contact_model", lambda *a: pytest.fail("model setup before preflight"))
    with pytest.raises(RuntimeError, match="unsupported encoder runtime"):
        needle_mount.main()
    assert not summary.exists()


def test_windows_native_workflow_includes_mount_regressions():
    from pathlib import Path
    import shlex
    workflow = Path(__file__).resolve().parents[1] / '.github/workflows/windows-native.yml'
    commands = [shlex.split(line.strip()[len('run: '):])
                for line in workflow.read_text(encoding='utf-8').splitlines()
                if line.strip().startswith('run: python -m pytest ')]
    assert len(commands) == 1
    assert 'tests/test_needle_mount.py' in commands[0]
    assert '--junitxml=windows-regression.xml' in commands[0]

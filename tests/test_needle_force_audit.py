import numpy as np
import pytest
from surgiguard.needle_force_audit import metrics
from surgiguard.needle_mount import contact_model, measure

def test_metrics():
    c=np.array([[.002,1,2,.001],[.004,0,0,0]])
    a=metrics(c,.002)
    assert a["normal_force_time_integral_Ns"]==pytest.approx(.004)
    assert a["peak_spring_load_N"]==pytest.approx(.08)
    with pytest.raises(ValueError): metrics(c,.003)

@pytest.mark.parametrize("offset,positive", [((0,0,.006),True),((0,0,.15),False)])
def test_physics_rate(tmp_path,offset,positive):
    pytest.importorskip("mujoco")
    mj,m=contact_model(tmp_path/"mount.xml",offset)
    frames=[]
    trace,c=measure(mj,m,lambda d: frames.append(d.time),physics_rate=True)
    assert c.shape==(2000,4) and len(frames)==100
    a=metrics(c,m.opt.timestep)
    assert (a["peak_force_N"]>0)==positive
    assert a["peak_displacement_m"]<.016
    _,old=measure(mj,m)
    np.testing.assert_allclose(c[19::20],old)

@pytest.mark.parametrize("count,force", [(-1,0),(.5,0),(0,1)])
def test_invalid_contact_counts(count,force):
    c=np.array([[.002,count,force,0],[.004,0,0,0]])
    with pytest.raises(ValueError,match="invalid contact count"):
        metrics(c,.002)

@pytest.mark.parametrize("force,displacement,dt", [(1e308,0,2.),(0,1e308,.002)])
def test_nonfinite_derived_metrics(force,displacement,dt):
    c=np.array([[dt,1,force,displacement],[2*dt,1,force,displacement]])
    with pytest.raises(ValueError,match="nonfinite derived contact metrics"):
        metrics(c,dt)


def test_nonfinite_contact_duration():
    dt=1e308
    c=np.array([[-dt,1,0,0],[0,1,0,0]])
    with pytest.raises(ValueError,match="nonfinite derived contact metrics"):
        metrics(c,dt)


@pytest.mark.parametrize("second_time", [1e-12, 0.0])
def test_contact_time_must_advance(second_time):
    c=np.array([[1e-12,1,1,0],[second_time,1,1,0]])
    with pytest.raises(ValueError,match="invalid time or force"):
        metrics(c,1e-12)


@pytest.mark.parametrize("step", [1e-13, 5e-11])
def test_small_timestep_rejects_large_relative_error(step):
    c=np.array([[0,1,1,0],[step,1,1,0]])
    with pytest.raises(ValueError,match="invalid time or force"):
        metrics(c,1e-12)


def test_small_timestep_accepts_consistent_samples():
    c=np.array([[0,1,1,0],[1e-12,1,1,0]])
    assert metrics(c,1e-12)["samples"]==2


def test_unsigned_timestamp_wraparound_rejected():
    c=np.array([[255,1,1,0],[0,1,1,0]],dtype=np.uint8)
    with pytest.raises(ValueError,match="invalid time or force"):
        metrics(c,1.)


def test_unsigned_advancing_timestamps_accepted():
    c=np.array([[1,1,1,0],[2,1,1,0]],dtype=np.uint8)
    assert metrics(c,1.)["samples"]==2


@pytest.mark.parametrize("dtype", [np.int8, np.int16])
def test_signed_minimum_displacement_magnitude(dtype):
    minimum=np.iinfo(dtype).min
    c=np.array([[1,1,1,minimum],[2,1,1,0]],dtype=dtype)
    a=metrics(c,1.)
    assert a["peak_displacement_m"]==float(-int(minimum))
    assert a["peak_spring_load_N"]==80.*(-int(minimum))


def test_complex_contact_trace_rejected():
    c=np.array([[1,1,1,1j],[2,1,1,0]])
    with pytest.raises(ValueError,match="invalid contact trace dtype"):
        metrics(c,1.)


@pytest.mark.parametrize("dt", [True, "1", 1+0j, np.array([1.]), np.array([1., 1.])])
def test_invalid_timestep_representation(dt):
    c=np.array([[1,1,1,0],[2,1,1,0]])
    with pytest.raises(ValueError,match="invalid contact timestep"):
        metrics(c,dt)


def test_numpy_scalar_timestep_accepted():
    c=np.array([[1,1,1,0],[2,1,1,0]])
    assert metrics(c,np.float64(1.))["samples"]==2

import numpy as np
import pytest

from surgiguard.dynamic_dual import obstacle_at,sphere_aabb_gap,setup,gaps,move_obstacle,forecast,experiment,summarize
from surgiguard.dual_articulated import home
from surgiguard.predictive_dual import HOME_PAIR


def test_sphere_aabb_gap():
    assert sphere_aabb_gap([[0,0,0]],[[1,1,1]],[3,0,0],.5)==pytest.approx(1.5)
    assert sphere_aabb_gap([[0,0,0]],[[1,1,1]],[0,0,0],.5)==pytest.approx(-.5)
    with pytest.raises(ValueError):
        sphere_aabb_gap([[0,0,0]],[[-1,1,1]],[0,0,0],.5)


def test_obstacle_path():
    np.testing.assert_allclose(obstacle_at(0),obstacle_at(4))
    assert obstacle_at(2)[1]==pytest.approx(0)
    assert obstacle_at(0,"offset")[1]<0
    with pytest.raises(ValueError):
        obstacle_at(0,"unknown")


def test_native_mocap_and_prediction_isolation():
    pytest.importorskip("mujoco")
    mj,m,groups,obstacle = setup()
    d = home(mj,m)
    move_obstacle(d,0.,"crossing")
    mj.mj_forward(m,d)
    assert min(gaps(mj,m,d,groups,obstacle))>0
    before = d.mocap_pos.copy()
    scratch = mj.MjData(m)
    assert np.isfinite(forecast(mj,m,d,scratch,groups,obstacle,HOME_PAIR,"crossing",True,steps=10))
    np.testing.assert_array_equal(d.mocap_pos,before)
    assert d.time==0


def test_native_contact_mask():
    pytest.importorskip("mujoco")
    from surgiguard.dynamic_dual import obstacle_contacts
    mj,m,groups,obstacle = setup()
    d = home(mj,m)
    gid = mj.mj_name2id(m,mj.mjtObj.mjOBJ_GEOM,"a_wrist_pitch_link")
    d.mocap_pos[0] = d.geom_xpos[gid]
    mj.mj_forward(m,d)
    assert obstacle_contacts(mj,m,d,obstacle)[0]>0
    assert gaps(mj,m,d,groups,obstacle)[1]<0


def test_native_short_paired_telemetry():
    pytest.importorskip("mujoco")
    x = experiment(duration=.06)
    assert x.shape==(2,30,56)
    np.testing.assert_allclose(x[0,:,11:28],x[1,:,11:28],atol=1e-10)
    assert summarize(x)["obstacle_aware"]["samples"]==30

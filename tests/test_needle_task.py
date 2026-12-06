import numpy as np
import pytest
from surgiguard.needle_task import arc,build,run
from surgiguard.modular_twin import setup

def test_arc():
    p=np.array([arc(t) for t in np.linspace(0,np.pi,17)])
    assert np.allclose(np.linalg.norm(p-[0,0,.012],axis=1),.012)

def test_native_needle(tmp_path):
    pytest.importorskip("mujoco")
    p=tmp_path/"needle.xml";build(p);mj,m=setup(p)
    x=run(mj,m)
    assert x.shape==(2000,8) and np.isfinite(x).all()
    assert np.ptp(x[:,4:7],axis=0).max()>.005
    assert np.sqrt(np.mean(np.sum((x[:,1:4]-x[:,4:7])**2,axis=1)))<.005


def test_cartesian_reference():
    from surgiguard.needle_task import cartesian_target
    start=np.array([.1,.2,.3])
    assert np.allclose(cartesian_target(start,0),start)
    assert np.allclose(cartesian_target(start,4),start)
    assert np.allclose(cartesian_target(start,2)-start,[0,0,.006])

def test_native_cartesian(tmp_path):
    pytest.importorskip("mujoco")
    p=tmp_path/"needle.xml";build(p);mj,m=setup(p)
    x=run(mj,m,cartesian=True)
    assert x.shape==(2000,8) and np.isfinite(x).all()
    assert np.ptp(x[:,4:7],axis=0).max()>.003
    assert np.sqrt(np.mean(np.sum((x[:,1:4]-x[:,4:7])**2,axis=1)))<.005

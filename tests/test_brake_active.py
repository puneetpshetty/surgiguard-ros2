from types import SimpleNamespace
from pathlib import Path
import numpy as np
import pytest
from surgiguard.brake_active import command_and_step, summarize, fixtures, trial


@pytest.mark.parametrize('mode,expected',[('active',[-.12,.015,3.]),('passive',[0.,0.,0.])])
def test_command_reaches_step(mode,expected):
    data=SimpleNamespace(qfrc_bias=np.array([0.,0.,4.]),qfrc_passive=np.zeros(3),qvel=np.array([1.,-.1,0.]),ctrl=np.ones(3),actuator_force=np.zeros(3))
    model=SimpleNamespace(actuator_ctrlrange=np.array([[-.12,.12],[-.12,.12],[-3.,3.]]))
    def step(m,d):
        np.testing.assert_allclose(d.ctrl,expected);d.actuator_force[:]=d.ctrl
    engine=SimpleNamespace(mj_forward=lambda m,d:None,mj_step=step)
    u,f,requested,applied=command_and_step(model,data,engine,True,mode)
    np.testing.assert_allclose(u,expected);np.testing.assert_allclose(f,expected)
    assert requested and applied==(mode=='active')


def test_dwell_and_missing_samples():
    x=np.zeros((201,15));x[:,0]=np.arange(201)*.002;x[:150,4]=.1
    assert summarize(x,[.1,0,0],.02,.002)['settled']
    x[190,5]=.02
    assert not summarize(x,[.1,0,0],.02,.002)['settled']
    with pytest.raises(ValueError):summarize(np.delete(x,100,axis=0),[.1,0,0],.02,.002)


def test_cross_axis_travel():
    x=np.zeros((3,15));x[:,0]=[0,.002,.004];x[1,2]=.03
    r=summarize(x,[.1,0,0],0,.002)
    assert r['travel']==[0.,.03,0.] and not r['exceeds']


def test_fixture_count():
    f=list(fixtures());assert len(f)==84 and sum(x[0]=='coupled' for x in f)==12


def test_native_active_differs():
    pytest.importorskip('mujoco')
    xml=Path('models/gimbal.xml').read_text();v=[.3,-.3,.01];pose=[0.,0.,.105]
    passive,p=trial(xml,v,.02,pose,'passive');active,a=trial(xml,v,.02,pose,'active')
    assert np.all(passive[:,7:13]==0) and np.any(np.abs(active[:,7:10])>1e-6)
    assert np.any(np.abs(active[:,10:13])>1e-6)
    assert not np.allclose(passive[:,1:7],active[:,1:7])
    assert p['applied_saturated_steps']==0

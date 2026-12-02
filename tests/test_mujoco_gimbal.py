"""Optional native engine verification; executed only when MuJoCo is installed."""
from pathlib import Path
import numpy as np
import pytest
from surgiguard.rcm import tip,jacobian
mj=pytest.importorskip('mujoco')

@pytest.fixture
def model():
    return mj.MjModel.from_xml_path(str(Path(__file__).resolve().parents[1]/'models'/'gimbal.xml'))

def test_kinematics(model):
    data=mj.MjData(model)
    assert model.nq==model.nv==model.nu==3
    site=mj.mj_name2id(model,mj.mjtObj.mjOBJ_SITE,'tip')
    for q in (np.array([0.,0.,.105]),np.array([.4,-.3,.12]),np.array([-.6,.2,.07])):
        data.qpos[:]=q
        mj.mj_forward(model,data)
        np.testing.assert_allclose(data.site_xpos[site],tip(q),atol=1e-10)
        j=np.zeros((3,model.nv));jr=np.zeros_like(j)
        mj.mj_jacSite(model,data,j,jr,site)
        np.testing.assert_allclose(j,jacobian(q),atol=1e-9)

def test_gravity_hold_and_actuation(model):
    data=mj.MjData(model);data.qpos[:]=[.1,-.1,.105]
    initial=data.qpos.copy()
    for _ in range(100):
        mj.mj_forward(model,data)
        data.ctrl[:]=np.clip(data.qfrc_bias-data.qfrc_passive,model.actuator_ctrlrange[:,0],model.actuator_ctrlrange[:,1])
        mj.mj_step(model,data)
    np.testing.assert_allclose(data.qpos,initial,atol=1e-6)
    for _ in range(20):
        mj.mj_forward(model,data)
        data.ctrl[:]=np.clip(data.qfrc_bias-data.qfrc_passive+[.02,0.,0.],model.actuator_ctrlrange[:,0],model.actuator_ctrlrange[:,1])
        mj.mj_step(model,data)
    assert data.qpos[0]>initial[0]+1e-4
    assert np.all(np.isfinite(data.qpos))

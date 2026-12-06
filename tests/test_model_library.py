import numpy as np
import pytest
from surgiguard.model_library import create_model,evaluate,mass_audit,summarize_workspace,TOOLS
from surgiguard.modular_twin import setup,export_urdf,parity,experiment

@pytest.mark.parametrize("tools",[("grasper","grasper"),("needle_driver","grasper"),("dissector","needle_driver")])
def test_native_model_audits(tmp_path,tools):
    pytest.importorskip("mujoco");pytest.importorskip("scipy")
    model=tmp_path/"model.xml";urdf=tmp_path/"model.urdf"
    create_model(model,*tools);mj,m=setup(model);export_urdf(mj,m,urdf)
    assert m.nq==16
    assert parity(mj,m,urdf,16)["max_site_position_error_m"]<1e-8
    mass=mass_audit(mj,m,urdf)
    assert mass["max_mass_error_kg"]<1e-9
    assert mass["max_inertia_tensor_error_kg_m2"]<1e-9
    rows,a=evaluate(mj,m,16)
    assert len(rows)==32 and a["max_position_jacobian_fd_error"]<1e-7
    assert a["max_rcm_line_error_m"]<1e-8
    assert a["minimum_mass_matrix_eigenvalue"]>0
    assert set(summarize_workspace(rows))=={"a","b"}
    x=experiment(mj,m)
    assert x.shape==(2000,66) and np.isfinite(x).all()

def test_invalid_tool(tmp_path):
    with pytest.raises(KeyError):create_model(tmp_path/"bad.xml","unknown","grasper")

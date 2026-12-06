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

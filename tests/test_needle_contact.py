
import numpy as np
import pytest
from surgiguard.needle_contact import contact_model,measure

@pytest.mark.parametrize("offset,expected", [((0.,0.,.006),True),((0.,0.,.15),False)])
def test_selective_contact(tmp_path,offset,expected):
    pytest.importorskip("mujoco")
    mj,m=contact_model(tmp_path/"contact.xml",offset)
    trace,c=measure(mj,m)
    assert trace.shape==(2000,8)
    assert c.shape==(100,3)
    assert np.isfinite(c).all()
    assert bool(np.any(c[:,2]>0)) == expected

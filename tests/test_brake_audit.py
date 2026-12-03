import numpy as np
import pytest
from surgiguard.brake_audit import audit

def trace():
    x=np.zeros((201,8));x[:,0]=np.arange(201)*.002
    return x

def test_quiet():
    assert audit(trace(),.02)["settled"]

def test_late_motion():
    x=trace();x[-10,5]=.01
    assert not audit(x,0)["settled"]

def test_cross_axis():
    x=trace();x[20,2]=.03
    assert audit(x,0)["travel"][1]==.03

def test_delay():
    assert not audit(trace(),.35)["settled"]

def test_invalid():
    x=trace();x[3,0]=0
    with pytest.raises(ValueError):audit(x,0)

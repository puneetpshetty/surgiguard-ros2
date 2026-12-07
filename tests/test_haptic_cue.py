import pytest
from surgiguard.haptic_cue import haptic_step

def test_haptic_bounds_and_release():
    cue=0.
    for _ in range(200):
        new=haptic_step(cue,.5,.002)
        assert -.12<=new<=0
        assert abs(new-cue)<=.0012+1e-12
        cue=new
    assert cue==pytest.approx(-.12)
    for _ in range(200):
        cue=haptic_step(cue,0,.002)
    assert cue==0

@pytest.mark.parametrize("args",[(0,-1,.002),(0,float("nan"),.002),(0,0,0),(.01,0,.002),(-.13,0,.002)])
def test_haptic_invalid(args):
    with pytest.raises(ValueError):
        haptic_step(*args)

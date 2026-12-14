import numpy as np
import pytest

from surgiguard.native_staged import inhibit_advance, run_native, substeps, summarize, task_position


@pytest.mark.parametrize('dt,n',[(.002,5),(.01,1),(.001,10)])
def test_clock(dt,n):
    assert substeps(dt) == n


@pytest.mark.parametrize('dt',[0.,-.002,.003,float('nan'),.02])
def test_invalid_clock(dt):
    with pytest.raises(ValueError):
        substeps(dt)


def test_frame_translation():
    assert np.allclose(task_position([1.001,2.,3.],[1.,2.,3.]),[.021,.025,.198])


@pytest.mark.parametrize('p,h',[([0,0],[0,0,0]),([0,0,0],[0,0,float('nan')])])
def test_bad_frame(p,h):
    with pytest.raises(ValueError):
        task_position(p,h)


@pytest.mark.parametrize('mode,force,z,expected',[('raw',.2,.01,.01),('combined',.09,.01,.01),('combined',.10,.01,0.),('combined',.2,-.01,-.01)])
def test_feedback(mode,force,z,expected):
    assert np.allclose(inhibit_advance([.01,.02,z],force,mode),[.01,.02,expected])


@pytest.mark.parametrize('force',[-1.,float('nan')])
def test_bad_force(force):
    with pytest.raises(ValueError):
        inhibit_advance([0,0,0],force,'combined')


def test_summary():
    a = dict(native_force_N=.11,clearance_m=-.001,analytical_tension_N=.04,tracking_error_m=.003,actual_speed_m_s=.01,missing=False,feedback_hold=True)
    b = dict(a,native_force_N=0.,clearance_m=.001,missing=True,feedback_hold=False)
    s = summarize([a,b])
    assert s['physics_samples'] == 2
    assert s['native_force_exceedances'] == s['positive_contact_samples'] == s['actual_boundary_violations'] == s['dropout_physics_samples'] == s['feedback_hold_samples'] == 1
    assert s['tip_rmse_m'] == pytest.approx(.003)


def test_empty_summary():
    with pytest.raises(ValueError):
        summarize([])


@pytest.mark.parametrize('mode',['raw','combined'])
def test_native_smoke(tmp_path,mode):
    pytest.importorskip('mujoco')
    from surgiguard.needle_mount import contact_model
    mj,m = contact_model(tmp_path/'model.xml')
    rows = run_native(mj,m,mode=mode,ticks=65)
    assert len(rows) == 65*substeps(m.opt.timestep)
    assert rows[-1]['time_s'] == pytest.approx(.65)
    assert sum(r['missing'] for r in rows) == 2*substeps(m.opt.timestep)
    assert all(r['native_force_N'] >= 0 for r in rows)

@pytest.mark.parametrize('phase,force,observed,in_phase',[
    ('contact',0.,False,False),('approach',.05,True,False),
    ('contact',.05,True,True)])
def test_contact_evidence(phase,force,observed,in_phase):
    row = dict(phase=phase,native_force_N=force,clearance_m=.001,
        analytical_tension_N=0.,tracking_error_m=.003,
        actual_speed_m_s=.01,missing=False,feedback_hold=False)
    result = summarize([row])
    assert result['contact_observed'] is observed
    assert result['contact_phase_observed'] is in_phase
    assert result['contact_phase_positive_samples'] == int(in_phase)

import numpy as np
import pytest
from surgiguard.dual_rcm import clearance, interval_lower, supervise, run, metrics, fixture, KINDS

def test_interval_bound():
    rng=np.random.default_rng(17)
    for _ in range(30):
        piv,q,_=fixture('crossing',0)
        end=q+rng.uniform(-.02,.02,(2,3));end[:,2]=q[:,2]+rng.uniform(-.001,.001,2)
        lower=interval_lower(q,end,piv)
        assert lower<=min(clearance(q+s*(end-q),piv) for s in np.linspace(0,1,101))+1e-12

def test_pass():
    piv,q,_=fixture('parallel',0)
    d=supervise(q,q,piv,.025)
    assert d.status=='pass' and d.scale==1

def test_unresolved():
    piv,q,_=fixture('crossing',0);piv[:]=0
    d=supervise(q,q,piv,.025)
    assert d.status=='unresolved' and d.scale==0

def test_bad_rate():
    piv,q,_=fixture('crossing',0);end=q.copy();end[0,0]+=.1
    with pytest.raises(ValueError):supervise(q,end,piv,.025)

@pytest.mark.parametrize('kind',KINDS)
def test_supervised_clearance(kind):
    rows=run(kind,'supervised',1)
    assert metrics(rows)['contact']==0
    assert all(r['lower']>=.002-1e-12 and r['status']!='unresolved' for r in rows)

def test_baseline_contact():
    assert metrics(run('crossing','baseline',0))['contact']==1

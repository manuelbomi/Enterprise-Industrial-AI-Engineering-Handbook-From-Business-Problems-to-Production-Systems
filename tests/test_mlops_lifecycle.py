import pytest
from projects.mlops.lifecycle import Evidence, psi, decision_cost, promotion_reasons

def test_psi():
    assert psi([50,30,20],[50,30,20]) == 0
    assert psi([50,30,20],[30,30,40]) > .2
    with pytest.raises(ValueError): psi([0,0],[1,2])
    with pytest.raises(ValueError): psi([1,float("nan")],[1,2])

def test_cost():
    assert decision_cost([0,1,1,0],[1,1,0,0]) == 550
    with pytest.raises(ValueError): decision_cost([None],[0])

def test_promotion():
    assert not promotion_reasons(Evidence("v2",1000,800,70,.005,120,True,True))
    assert "approval missing" in promotion_reasons(Evidence("v2",1000,800,70,.005,120,True,False))
    assert "invalid metrics" in promotion_reasons(Evidence("v2",1000,float("nan"),70,.005,120,True,True))
    assert "insufficient outcomes" in promotion_reasons(Evidence("v2",1000,800,70,.005,10,True,True))

from surgiguard.force_sweep_queue import CASES, next_case
from surgiguard.needle_force_control import disturbance_load

def test_queue_order_and_completion(tmp_path):
    assert len(CASES)==7
    for name,load in CASES:
        assert next_case(tmp_path)==(name,load)
        assert abs(load)<=.12
        assert disturbance_load(2000,load)==load
        assert disturbance_load(2250,load)==0
        (tmp_path/(name+".json")).write_text("{}")
    assert next_case(tmp_path) is None

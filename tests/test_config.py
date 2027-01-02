import pytest

from stucksense.config import SimConfig, load_config


def test_load_debug_config():
    cfg = load_config("configs/sim_debug.yaml")
    assert isinstance(cfg, SimConfig)
    assert cfg.n_robots == 100 and cfg.delay_min == 1 and cfg.delay_max == 10


def test_unknown_key_raises(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text("map_path: x.map\nn_robots: 1\ntypo_key: 3\n")
    with pytest.raises(TypeError):
        load_config(p)


def test_invalid_values_raise():
    with pytest.raises(ValueError):
        SimConfig(map_path="x.map", n_robots=1, p_delay=1.5)
    with pytest.raises(ValueError):
        SimConfig(map_path="x.map", n_robots=1, delay_min=5, delay_max=2)

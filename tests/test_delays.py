import numpy as np

from stucksense.env.delays import draw_delays, keyed_uniform

IDS = np.arange(100)


def test_same_key_same_result():
    a = draw_delays(7, IDS, 42, 0.3, 1, 10)
    b = draw_delays(7, IDS, 42, 0.3, 1, 10)
    np.testing.assert_array_equal(a, b)
    # a robot's draw does not depend on which other robots are in the batch
    assert draw_delays(7, IDS[5:6], 42, 0.3, 1, 10)[0] == a[5]


def test_different_keys_differ():
    base = keyed_uniform(7, IDS, 42, 0)
    assert not np.array_equal(base, keyed_uniform(8, IDS, 42, 0))  # seed
    assert not np.array_equal(base, keyed_uniform(7, IDS, 43, 0))  # tick
    assert not np.array_equal(base, keyed_uniform(7, IDS, 42, 1))  # stream
    assert len(np.unique(base)) == len(IDS)  # robots differ


def test_rate_and_duration_range():
    p = 0.03
    ids = np.arange(1000)
    d = np.concatenate([draw_delays(0, ids, t, p, 1, 10) for t in range(100)])  # 100k draws
    rate = (d > 0).mean()
    assert abs(rate - p) < 4 * np.sqrt(p * (1 - p) / d.size)  # within 4 sigma
    started = d[d > 0]
    assert started.min() == 1 and started.max() == 10
    counts = np.bincount(started, minlength=11)[1:]
    assert counts.min() > 0.7 * counts.mean()  # roughly uniform


def test_uniform_mean():
    u = keyed_uniform(3, np.arange(100_000), 0, 0)
    assert 0.0 <= u.min() and u.max() < 1.0
    assert abs(u.mean() - 0.5) < 0.01

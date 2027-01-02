"""Keyed delay model (DESIGN.md §2, Delay).

Every draw is a pure function of ``(seed, robot_id, tick)``, so a forked run, or a run
with different interventions, sees exactly the same delays. We hash the key with
SplitMix64 instead of building one ``np.random.default_rng`` per robot per tick: same
determinism, vectorized over robots, ~100x faster.
"""

import numpy as np

_GOLDEN = np.uint64(0x9E3779B97F4A7C15)
_M1 = np.uint64(0xBF58476D1CE4E5B9)
_M2 = np.uint64(0x94D049BB133111EB)


def _mix(x: np.ndarray) -> np.ndarray:
    """SplitMix64 finalizer: a well-mixed 64-bit hash of a uint64 array."""
    x = (x ^ (x >> np.uint64(30))) * _M1
    x = (x ^ (x >> np.uint64(27))) * _M2
    return x ^ (x >> np.uint64(31))


def keyed_uniform(seed: int, robot_ids: np.ndarray, tick: int, stream: int) -> np.ndarray:
    """Uniform [0, 1) floats, one per robot, determined only by the key.

    ``stream`` separates independent draws for the same key (0 = start, 1 = duration).
    """
    with np.errstate(over="ignore"):  # uint64 multiply wraps mod 2**64 by design
        h = _mix(np.full(len(robot_ids), seed, dtype=np.uint64) * _GOLDEN + np.uint64(stream))
        h = _mix(h ^ np.asarray(robot_ids, dtype=np.uint64))
        h = _mix(h ^ (np.uint64(tick) * _GOLDEN))
    return (h >> np.uint64(11)).astype(np.float64) * 2.0**-53


def draw_delays(
    seed: int, robot_ids: np.ndarray, tick: int, p_delay: float, delay_min: int, delay_max: int
) -> np.ndarray:
    """Delay durations (ticks) that start at ``tick`` for the given robots; 0 = no delay.

    A delay starts with probability ``p_delay``; its duration is uniform on
    ``[delay_min, delay_max]`` inclusive.
    """
    starts = keyed_uniform(seed, robot_ids, tick, 0) < p_delay
    span = delay_max - delay_min + 1
    durations = delay_min + (keyed_uniform(seed, robot_ids, tick, 1) * span).astype(np.int64)
    return np.where(starts, durations, 0)

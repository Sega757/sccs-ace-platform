import math

import pytest

from sccs_core.arbiter import (
    STATE_FACADE,
    STATE_FAST_PATH,
    STATE_PAUSE,
    MetaArbiter,
    calculate_dcu_variance,
    calculate_shannon_entropy,
)


def test_entropy_uniform_is_log2_n():
    assert calculate_shannon_entropy([0.25] * 4) == pytest.approx(2.0)


def test_entropy_ignores_zero_probabilities():
    assert calculate_shannon_entropy([1.0, 0.0, 0.0]) == pytest.approx(0.0)


def test_entropy_rejects_negative():
    with pytest.raises(ValueError):
        calculate_shannon_entropy([0.5, -0.1])


def test_dcu_aligned_vectors_is_zero():
    assert calculate_dcu_variance([[1, 0], [2, 0], [5, 0]]) == pytest.approx(0.0)


def test_dcu_opposite_vectors_is_one():
    assert calculate_dcu_variance([[1, 0], [-1, 0]]) == pytest.approx(1.0)


def test_dcu_accepts_none_and_empty():
    assert calculate_dcu_variance(None) == 0.0
    assert calculate_dcu_variance([]) == 0.0


def test_arbiter_paths():
    arb = MetaArbiter()
    assert arb.evaluate_state([0.9, 0.1])[0] == STATE_FAST_PATH
    high_entropy = [1 / 8] * 8  # H = 3 > 2.2
    assert arb.evaluate_state(high_entropy)[0] == STATE_PAUSE
    assert arb.evaluate_state([0.9, 0.1], prm_score=0.5)[0] == STATE_PAUSE
    state, _, dcu = arb.evaluate_state([0.9, 0.1], embeddings=[[1, 0], [-1, 0]])
    assert state == STATE_FACADE and math.isclose(dcu, 1.0)

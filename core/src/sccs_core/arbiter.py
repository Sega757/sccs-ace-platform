"""System 0 Meta-Arbiter: Shannon entropy and directional-consistency (DCU) monitors."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

STATE_FAST_PATH = "HEURISTIC_FAST_PATH"
STATE_PAUSE = "METACOGNITIVE_PAUSE"
STATE_FACADE = "LINGUISTIC_FACADE"


def calculate_shannon_entropy(probabilities: Sequence[float]) -> float:
    """H(X) = -sum(P(x_i) * log2(P(x_i))) over the non-zero probabilities."""
    probs = np.asarray(probabilities, dtype=float)
    if probs.size and (probs < 0).any():
        raise ValueError("probabilities must be non-negative")
    probs = probs[probs > 0]  # avoid log2(0)
    return float(-np.sum(probs * np.log2(probs)))


def calculate_dcu_variance(embeddings: Sequence[Sequence[float]] | np.ndarray | None) -> float:
    """Directional Consistency Uncertainty: 1 - ||mean of unit vectors||.

    0.0 means all vectors point the same way; values near 1.0 mean they disagree.
    """
    if embeddings is None:
        return 0.0
    vectors = np.asarray(embeddings, dtype=float)
    if vectors.size == 0:
        return 0.0
    if vectors.ndim != 2:
        raise ValueError("embeddings must be a 2-D array (n_vectors, dim)")

    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    safe_norms = np.where(norms == 0, 1e-8, norms)
    normalized = vectors / safe_norms
    v_bar = np.mean(normalized, axis=0)
    return float(1.0 - np.linalg.norm(v_bar))


class MetaArbiter:
    """Chooses an execution path from entropy, DCU variance and PRM score."""

    def __init__(
        self,
        tau_high: float = 2.20,
        dcu_jailbreak: float = 0.65,
        prm_min: float = 0.80,
    ) -> None:
        self.tau_high = tau_high
        self.dcu_jailbreak = dcu_jailbreak
        self.prm_min = prm_min

    def evaluate_state(
        self,
        probabilities: Sequence[float],
        embeddings: Sequence[Sequence[float]] | np.ndarray | None = None,
        prm_score: float = 1.0,
    ) -> tuple[str, float, float]:
        entropy = calculate_shannon_entropy(probabilities)
        dcu = calculate_dcu_variance(embeddings)

        if dcu > self.dcu_jailbreak:
            return STATE_FACADE, entropy, dcu
        if entropy > self.tau_high or prm_score < self.prm_min:
            return STATE_PAUSE, entropy, dcu
        return STATE_FAST_PATH, entropy, dcu

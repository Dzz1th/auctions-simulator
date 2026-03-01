from __future__ import annotations

import numpy as np
from numpy.typing import NDArray
from scipy import stats


class AuctionModel:
    """Encapsulates the auction tail distribution τ ~ N(0, σ_a²)."""

    def __init__(self, sigma_a: float = 2.0) -> None:
        self.sigma_a = sigma_a
        self._dist = stats.norm(loc=0.0, scale=sigma_a)

    def sample(self, n: int, rng: np.random.Generator | None = None) -> NDArray[np.floating]:
        rng = rng or np.random.default_rng()
        return rng.normal(0.0, self.sigma_a, size=n)

    def pdf(self, tau: NDArray[np.floating]) -> NDArray[np.floating]:
        return self._dist.pdf(tau)

    def survival_prob(self, b: float) -> float:
        """P(τ ≥ b)"""
        return float(self._dist.sf(b))

    def expected_tail_above(self, b: float) -> float:
        """E[τ | τ ≥ b] · P(τ ≥ b)"""
        return float(self.sigma_a * self._dist.pdf(b) + 0.0 * b * self._dist.sf(b))

    def auto_thresholds(self, n_rungs: int) -> NDArray[np.floating]:
        """Evenly space K rungs across (0, 3σ_a]."""
        step = 3.0 * self.sigma_a / n_rungs
        return np.array([(i + 0.5) * step for i in range(n_rungs)])

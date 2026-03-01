from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

from auction_optimizer.models.auction_model import AuctionModel
from auction_optimizer.models.return_models import ReturnModel
from auction_optimizer.models.volatility_models import VolatilityModel


class MonteCarloEngine:
    def __init__(
        self,
        auction: AuctionModel,
        ret_model: ReturnModel,
        vol_model: VolatilityModel,
        thresholds: NDArray[np.floating],
        n_sims: int = 50_000,
        seed: int | None = None,
    ) -> None:
        self.auction = auction
        self.ret_model = ret_model
        self.vol_model = vol_model
        self.thresholds = np.asarray(thresholds, dtype=float)
        self.n_sims = n_sims
        self.rng = np.random.default_rng(seed)

    def run(self) -> dict:
        n = self.n_sims
        K = len(self.thresholds)

        taus = self._sample_with_antithetic(n)
        mu_vals = self.ret_model.mu(taus)
        vol_vals = self.vol_model.vol(taus)
        returns = mu_vals + vol_vals * self.rng.standard_normal(len(taus))

        # X_i = 1{tau >= b_i} * R  —  shape (n_total, K)
        fills = taus[:, None] >= self.thresholds[None, :]  # (n, K)
        X = fills.astype(float) * returns[:, None]

        m = X.mean(axis=0)
        Sigma = np.cov(X, rowvar=False, ddof=1)
        if Sigma.ndim == 0:
            Sigma = Sigma.reshape(1, 1)

        se_m = X.std(axis=0, ddof=1) / np.sqrt(len(taus))
        se_cov = self._cov_standard_errors(X, Sigma)

        return {
            "mean_vector": m,
            "cov_matrix": Sigma,
            "se_mean": se_m,
            "se_cov": se_cov,
            "taus": taus,
            "returns": returns,
            "fills": fills,
            "X": X,
        }

    def _sample_with_antithetic(self, n: int) -> NDArray[np.floating]:
        half = n // 2
        z = self.rng.normal(0.0, self.auction.sigma_a, size=half)
        return np.concatenate([z, -z])

    def _cov_standard_errors(
        self, X: NDArray[np.floating], Sigma: NDArray[np.floating]
    ) -> NDArray[np.floating]:
        n = X.shape[0]
        K = X.shape[1]
        se = np.zeros((K, K))
        for i in range(K):
            for j in range(i, K):
                cross = X[:, i] * X[:, j]
                var_cross = np.var(cross, ddof=1) / n
                se[i, j] = np.sqrt(var_cross)
                se[j, i] = se[i, j]
        return se

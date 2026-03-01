from __future__ import annotations

import numpy as np
from numpy.typing import NDArray


def compute_moments_from_scenarios(
    scenarios: list[dict],
    thresholds: NDArray[np.floating],
) -> dict:
    """Analytically compute mean vector and covariance matrix from discrete scenarios.

    Each scenario: {"tau": float, "probability": float, "mu": float, "vol": float}

    For rung i at threshold bᵢ, the synthetic asset is Xᵢ = 𝟙{τ ≥ bᵢ} · R.
    E[Xᵢ]     = Σₖ pₖ · μₖ · 𝟙{τₖ ≥ bᵢ}
    E[XᵢXⱼ]   = Σₖ pₖ · (μₖ² + vₖ²) · 𝟙{τₖ ≥ max(bᵢ, bⱼ)}
    Cov(Xᵢ,Xⱼ) = E[XᵢXⱼ] - E[Xᵢ]·E[Xⱼ]
    """
    taus = np.array([s["tau"] for s in scenarios])
    probs = np.array([s["probability"] for s in scenarios])
    mus = np.array([s["mu"] for s in scenarios])
    vols = np.array([s["vol"] for s in scenarios])

    probs = probs / probs.sum()

    K = len(thresholds)
    S = len(scenarios)

    # fills[k, i] = 1 if scenario k fills rung i (tau_k >= b_i)
    fills = taus[:, None] >= thresholds[None, :]  # (S, K)

    # E[Xᵢ] = Σₖ pₖ · μₖ · fills[k,i]
    m = (probs[:, None] * mus[:, None] * fills).sum(axis=0)

    # E[XᵢXⱼ] = Σₖ pₖ · (μₖ² + vₖ²) · fills[k,i] · fills[k,j]
    second_moment_weight = probs * (mus**2 + vols**2)  # (S,)
    # For each pair (i,j), we need fills[k,i] AND fills[k,j], which given
    # ordered thresholds equals fills at max(bᵢ, bⱼ) — but computing via
    # outer product of fills is cleaner for arbitrary thresholds.
    EXX = np.zeros((K, K))
    for k in range(S):
        f = fills[k].astype(float)  # (K,)
        EXX += second_moment_weight[k] * np.outer(f, f)

    Sigma = EXX - np.outer(m, m)

    return {
        "mean_vector": m,
        "cov_matrix": Sigma,
    }


def simulate_from_scenarios(
    scenarios: list[dict],
    thresholds: NDArray[np.floating],
    weights: NDArray[np.floating],
    n_sims: int = 50_000,
    seed: int | None = None,
) -> dict:
    """Monte Carlo sampling from user-defined discrete scenarios for PnL analysis."""
    rng = np.random.default_rng(seed)

    taus = np.array([s["tau"] for s in scenarios])
    probs = np.array([s["probability"] for s in scenarios])
    mus = np.array([s["mu"] for s in scenarios])
    vols = np.array([s["vol"] for s in scenarios])

    probs = probs / probs.sum()

    # Sample scenario indices according to probabilities
    indices = rng.choice(len(scenarios), size=n_sims, p=probs)

    sampled_taus = taus[indices]
    sampled_mus = mus[indices]
    sampled_vols = vols[indices]

    # Draw returns: R ~ N(μₖ, vₖ²)
    returns = sampled_mus + sampled_vols * rng.standard_normal(n_sims)

    # Fills and rung payoffs
    K = len(thresholds)
    fills = sampled_taus[:, None] >= thresholds[None, :]  # (n_sims, K)
    X = fills.astype(float) * returns[:, None]  # (n_sims, K)

    w = np.asarray(weights)
    pnl = X @ w

    return {
        "taus": sampled_taus,
        "returns": returns,
        "pnl": pnl,
        "X": X,
        "fills": fills,
    }


def auto_thresholds_from_scenarios(
    scenarios: list[dict],
    n_rungs: int | None = None,
) -> NDArray[np.floating]:
    """Derive thresholds from scenario tau values.

    Places thresholds at midpoints between consecutive positive tau values,
    plus one below the smallest positive tau. If n_rungs is given and less than
    the natural count, selects evenly spaced subset.
    """
    positive_taus = sorted(set(s["tau"] for s in scenarios if s["tau"] > 0))

    if not positive_taus:
        return np.array([0.5])

    thresholds = []
    # First threshold: half of the smallest positive tau
    thresholds.append(positive_taus[0] / 2.0)
    # Midpoints between consecutive tau values
    for i in range(len(positive_taus) - 1):
        thresholds.append((positive_taus[i] + positive_taus[i + 1]) / 2.0)

    thresholds = np.array(thresholds)

    if n_rungs is not None and n_rungs < len(thresholds):
        idx = np.linspace(0, len(thresholds) - 1, n_rungs, dtype=int)
        thresholds = thresholds[idx]

    return thresholds

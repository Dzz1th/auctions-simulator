from __future__ import annotations

import numpy as np
from numpy.typing import NDArray
from scipy import stats


def compute_pnl_stats(pnl: NDArray[np.floating]) -> dict:
    if len(pnl) == 0:
        return {}
    mu = float(np.mean(pnl))
    sigma = float(np.std(pnl, ddof=1))
    skew = float(stats.skew(pnl))
    kurt = float(stats.kurtosis(pnl))
    win_rate = float(np.mean(pnl > 0))
    percentiles = {
        "p1": float(np.percentile(pnl, 1)),
        "p5": float(np.percentile(pnl, 5)),
        "p25": float(np.percentile(pnl, 25)),
        "p50": float(np.percentile(pnl, 50)),
        "p75": float(np.percentile(pnl, 75)),
        "p95": float(np.percentile(pnl, 95)),
        "p99": float(np.percentile(pnl, 99)),
    }

    sorted_pnl = np.sort(pnl)
    n5 = max(1, int(0.05 * len(pnl)))
    var_5 = float(sorted_pnl[n5 - 1])
    cvar_5 = float(sorted_pnl[:n5].mean())

    return {
        "mean": mu,
        "std": sigma,
        "skewness": skew,
        "kurtosis": kurt,
        "win_rate": win_rate,
        "var_5": var_5,
        "cvar_5": cvar_5,
        "percentiles": percentiles,
    }


def compute_pnl_distribution(
    weights: NDArray[np.floating],
    mc_result: dict,
) -> dict:
    w = np.asarray(weights)
    X = mc_result["X"]
    pnl = X @ w
    return {
        "pnl": pnl,
        "stats": compute_pnl_stats(pnl),
    }

from __future__ import annotations

import numpy as np

from auction_optimizer.models.auction_model import AuctionModel
from auction_optimizer.models.return_models import get_return_model
from auction_optimizer.models.volatility_models import get_volatility_model
from auction_optimizer.engine.monte_carlo import MonteCarloEngine
from auction_optimizer.engine.solver import solve


def run_sensitivity(
    base_config: dict,
    sweep_param: str,
    sweep_values: list[float],
) -> list[dict]:
    results = []
    for val in sweep_values:
        cfg = _apply_sweep(base_config, sweep_param, val)
        try:
            auction = AuctionModel(sigma_a=cfg["sigma_a"])
            ret_cls = get_return_model(cfg["mu_model"])
            ret_model = ret_cls(**cfg["mu_params"])
            vol_cls = get_volatility_model(cfg["vol_model"])
            vol_model = vol_cls(**cfg["vol_params"])

            thresholds = cfg.get("thresholds")
            if thresholds is None:
                thresholds = auction.auto_thresholds(cfg["n_rungs"])
            else:
                thresholds = np.array(thresholds)

            mc = MonteCarloEngine(
                auction, ret_model, vol_model, thresholds, n_sims=cfg.get("n_sims", 50000)
            )
            mc_out = mc.run()
            sol = solve(mc_out["mean_vector"], mc_out["cov_matrix"])

            results.append({
                "param_value": val,
                "sharpe": sol["sharpe"],
                "expected_return": sol["expected_return"],
                "std_dev": sol["std_dev"],
                "weights": sol["weights"],
            })
        except Exception as e:
            results.append({
                "param_value": val,
                "error": str(e),
            })
    return results


def _apply_sweep(base: dict, param: str, value: float) -> dict:
    cfg = {
        "sigma_a": base["sigma_a"],
        "mu_model": base["mu_model"],
        "mu_params": dict(base["mu_params"]),
        "vol_model": base["vol_model"],
        "vol_params": dict(base["vol_params"]),
        "n_rungs": base["n_rungs"],
        "n_sims": base.get("n_sims", 50000),
        "thresholds": base.get("thresholds"),
    }
    if param == "sigma_a":
        cfg["sigma_a"] = value
        cfg["thresholds"] = None  # re-auto
    elif param == "alpha":
        cfg["mu_params"]["alpha"] = value
    elif param == "sigma_r":
        cfg["vol_params"]["sigma_r"] = value
    elif param == "delta":
        cfg["vol_params"]["delta"] = value
    elif param == "n_rungs":
        cfg["n_rungs"] = int(value)
        cfg["thresholds"] = None
    else:
        raise ValueError(f"Unknown sweep param: {param}")
    return cfg

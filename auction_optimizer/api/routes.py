from __future__ import annotations

import numpy as np
from fastapi import APIRouter

from auction_optimizer.api.schemas import (
    OptimizeRequest,
    OptimizeResponse,
    SensitivityRequest,
    SensitivityItem,
    SimulateRequest,
    CurvesRequest,
    CustomOptimizeRequest,
)
from auction_optimizer.models.auction_model import AuctionModel
from auction_optimizer.models.return_models import get_return_model
from auction_optimizer.models.volatility_models import get_volatility_model
from auction_optimizer.engine.monte_carlo import MonteCarloEngine
from auction_optimizer.engine.solver import solve
from auction_optimizer.engine.analytics import compute_pnl_stats
from auction_optimizer.engine.sensitivity import run_sensitivity
from auction_optimizer.engine.custom_scenario import (
    compute_moments_from_scenarios,
    simulate_from_scenarios,
    auto_thresholds_from_scenarios,
)

router = APIRouter(prefix="/api")


def _build_models(req):
    auction = AuctionModel(sigma_a=req.sigma_a)
    ret_cls = get_return_model(req.mu_model)
    ret_model = ret_cls(**req.mu_params)
    vol_cls = get_volatility_model(req.vol_model)
    vol_model = vol_cls(**req.vol_params)
    return auction, ret_model, vol_model


def _get_thresholds(req, auction):
    if req.thresholds is not None:
        return np.array(req.thresholds)
    return auction.auto_thresholds(req.n_rungs)


@router.post("/optimize", response_model=OptimizeResponse)
def optimize(req: OptimizeRequest):
    auction, ret_model, vol_model = _build_models(req)
    thresholds = _get_thresholds(req, auction)

    mc = MonteCarloEngine(auction, ret_model, vol_model, thresholds, n_sims=req.n_sims)
    mc_out = mc.run()
    sol = solve(mc_out["mean_vector"], mc_out["cov_matrix"])

    w = np.array(sol["weights"])
    pnl = mc_out["X"] @ w
    pnl_stats = compute_pnl_stats(pnl)

    return OptimizeResponse(
        weights=sol["weights"],
        thresholds=thresholds.tolist(),
        sharpe=sol["sharpe"],
        expected_return=sol["expected_return"],
        std_dev=sol["std_dev"],
        mean_vector=mc_out["mean_vector"].tolist(),
        cov_matrix=mc_out["cov_matrix"].tolist(),
        kkt=sol["kkt"],
        pnl_stats=pnl_stats,
    )


@router.post("/sensitivity", response_model=list[SensitivityItem])
def sensitivity(req: SensitivityRequest):
    base_config = {
        "sigma_a": req.sigma_a,
        "mu_model": req.mu_model,
        "mu_params": req.mu_params,
        "vol_model": req.vol_model,
        "vol_params": req.vol_params,
        "n_rungs": req.n_rungs,
        "n_sims": req.n_sims,
        "thresholds": req.thresholds,
    }
    results = run_sensitivity(base_config, req.sweep_param, req.sweep_values)
    return results


@router.post("/simulate")
def simulate(req: SimulateRequest):
    auction, ret_model, vol_model = _build_models(req)
    thresholds = _get_thresholds(req, auction)

    mc = MonteCarloEngine(auction, ret_model, vol_model, thresholds, n_sims=req.n_sims)
    mc_out = mc.run()

    weights = req.weights
    if weights is None:
        sol = solve(mc_out["mean_vector"], mc_out["cov_matrix"])
        weights = sol["weights"]

    w = np.array(weights)
    pnl = mc_out["X"] @ w
    pnl_stats = compute_pnl_stats(pnl)

    n_sample = min(5000, len(mc_out["taus"]))
    idx = np.linspace(0, len(mc_out["taus"]) - 1, n_sample, dtype=int)

    return {
        "taus": mc_out["taus"][idx].tolist(),
        "returns": mc_out["returns"][idx].tolist(),
        "pnl": pnl[idx].tolist(),
        "pnl_all": pnl.tolist(),
        "pnl_stats": pnl_stats,
        "weights": weights if isinstance(weights, list) else weights.tolist(),
        "thresholds": thresholds.tolist(),
    }


@router.post("/curves")
def curves(req: CurvesRequest):
    auction = AuctionModel(sigma_a=req.sigma_a)
    ret_cls = get_return_model(req.mu_model)
    ret_model = ret_cls(**req.mu_params)
    vol_cls = get_volatility_model(req.vol_model)
    vol_model = vol_cls(**req.vol_params)

    tau_grid = np.linspace(req.tau_min, req.tau_max, req.n_points)
    mu_vals = ret_model.mu(tau_grid)
    vol_vals = vol_model.vol(tau_grid)
    pdf_vals = auction.pdf(tau_grid)
    surv_vals = [auction.survival_prob(t) for t in tau_grid]

    return {
        "tau": tau_grid.tolist(),
        "mu": mu_vals.tolist(),
        "vol": vol_vals.tolist(),
        "pdf": pdf_vals.tolist(),
        "survival": surv_vals,
    }


@router.post("/kkt")
def kkt(req: OptimizeRequest):
    auction, ret_model, vol_model = _build_models(req)
    thresholds = _get_thresholds(req, auction)

    mc = MonteCarloEngine(auction, ret_model, vol_model, thresholds, n_sims=req.n_sims)
    mc_out = mc.run()
    sol = solve(mc_out["mean_vector"], mc_out["cov_matrix"])

    m = mc_out["mean_vector"]
    w = np.array(sol["weights"])
    Sigma = mc_out["cov_matrix"]
    Sigma_w = Sigma @ w

    return {
        "thresholds": thresholds.tolist(),
        "weights": sol["weights"],
        "mean_vector": m.tolist(),
        "marginal_risk": Sigma_w.tolist(),
        "kkt": sol["kkt"],
        "sharpe": sol["sharpe"],
    }


@router.post("/optimize_custom")
def optimize_custom(req: CustomOptimizeRequest):
    scenarios = [s.model_dump() for s in req.scenarios]

    if req.thresholds is not None:
        thresholds = np.array(sorted(req.thresholds))
    else:
        thresholds = auto_thresholds_from_scenarios(scenarios, n_rungs=req.n_rungs)

    moments = compute_moments_from_scenarios(scenarios, thresholds)
    m = moments["mean_vector"]
    Sigma = moments["cov_matrix"]

    sol = solve(m, Sigma)
    w = np.array(sol["weights"])

    sim = simulate_from_scenarios(scenarios, thresholds, w, n_sims=req.n_sims)
    pnl_stats = compute_pnl_stats(sim["pnl"])

    Sigma_w = Sigma @ w
    lam = sol["kkt"]["lambda_"]

    return {
        "weights": sol["weights"],
        "thresholds": thresholds.tolist(),
        "sharpe": sol["sharpe"],
        "expected_return": sol["expected_return"],
        "std_dev": sol["std_dev"],
        "mean_vector": m.tolist(),
        "cov_matrix": Sigma.tolist(),
        "kkt": sol["kkt"],
        "pnl_stats": pnl_stats,
        "scenarios": scenarios,
        "marginal_risk": Sigma_w.tolist(),
        "pnl_all": sim["pnl"].tolist(),
    }

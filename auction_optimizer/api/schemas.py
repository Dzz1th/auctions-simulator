from __future__ import annotations

from pydantic import BaseModel, Field


class OptimizeRequest(BaseModel):
    sigma_a: float = Field(2.0, ge=0.1, le=10.0)
    mu_model: str = "linear"
    mu_params: dict = Field(default_factory=lambda: {"alpha": 1.5})
    vol_model: str = "constant"
    vol_params: dict = Field(default_factory=lambda: {"sigma_r": 3.0})
    n_rungs: int = Field(6, ge=2, le=15)
    thresholds: list[float] | None = None
    n_sims: int = Field(50000, ge=1000, le=200000)


class KKTInfo(BaseModel):
    lambda_: float = Field(alias="lambda_")
    nu: list[float]
    active_set: list[bool]
    residuals: list[float]

    model_config = {"populate_by_name": True}


class PnLStats(BaseModel):
    mean: float
    std: float
    skewness: float
    kurtosis: float
    win_rate: float
    var_5: float
    cvar_5: float
    percentiles: dict[str, float]


class OptimizeResponse(BaseModel):
    weights: list[float]
    thresholds: list[float]
    sharpe: float
    expected_return: float
    std_dev: float
    mean_vector: list[float]
    cov_matrix: list[list[float]]
    kkt: KKTInfo
    pnl_stats: PnLStats


class SensitivityRequest(BaseModel):
    sigma_a: float = 2.0
    mu_model: str = "linear"
    mu_params: dict = Field(default_factory=lambda: {"alpha": 1.5})
    vol_model: str = "constant"
    vol_params: dict = Field(default_factory=lambda: {"sigma_r": 3.0})
    n_rungs: int = 6
    thresholds: list[float] | None = None
    n_sims: int = 50000
    sweep_param: str = "sigma_a"
    sweep_values: list[float] = Field(default_factory=list)


class SensitivityItem(BaseModel):
    param_value: float
    sharpe: float | None = None
    expected_return: float | None = None
    std_dev: float | None = None
    weights: list[float] | None = None
    error: str | None = None


class SimulateRequest(BaseModel):
    sigma_a: float = 2.0
    mu_model: str = "linear"
    mu_params: dict = Field(default_factory=lambda: {"alpha": 1.5})
    vol_model: str = "constant"
    vol_params: dict = Field(default_factory=lambda: {"sigma_r": 3.0})
    n_rungs: int = 6
    thresholds: list[float] | None = None
    n_sims: int = 50000
    weights: list[float] | None = None


class CurvesRequest(BaseModel):
    sigma_a: float = 2.0
    mu_model: str = "linear"
    mu_params: dict = Field(default_factory=lambda: {"alpha": 1.5})
    vol_model: str = "constant"
    vol_params: dict = Field(default_factory=lambda: {"sigma_r": 3.0})
    tau_min: float = -1.0
    tau_max: float = 8.0
    n_points: int = 200


class ScenarioBin(BaseModel):
    tau: float = Field(description="Tail value (bps) — representative point for this bin")
    probability: float = Field(gt=0, description="Probability of this scenario")
    mu: float = Field(description="Conditional expected return (bps)")
    vol: float = Field(ge=0, description="Conditional return volatility (bps)")


class CustomOptimizeRequest(BaseModel):
    scenarios: list[ScenarioBin] = Field(min_length=2)
    thresholds: list[float] | None = Field(
        None, description="Custom thresholds. If null, auto-derived from scenario taus."
    )
    n_rungs: int | None = Field(
        None, ge=2, le=15,
        description="Max rungs when auto-deriving thresholds. Ignored if thresholds given.",
    )
    n_sims: int = Field(50000, ge=1000, le=200000, description="MC paths for PnL simulation")

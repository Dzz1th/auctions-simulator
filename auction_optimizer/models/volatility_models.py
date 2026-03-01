from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

_REGISTRY: dict[str, type["VolatilityModel"]] = {}


def get_volatility_model(name: str) -> type["VolatilityModel"]:
    if name not in _REGISTRY:
        raise ValueError(f"Unknown vol model '{name}'. Available: {list(_REGISTRY)}")
    return _REGISTRY[name]


class VolatilityModel:
    name: str = ""

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if cls.name:
            _REGISTRY[cls.name] = cls

    def vol(self, tau: NDArray[np.floating]) -> NDArray[np.floating]:
        raise NotImplementedError


class ConstantVol(VolatilityModel):
    name = "constant"

    def __init__(self, sigma_r: float = 3.0, **_kw: object) -> None:
        self.sigma_r = sigma_r

    def vol(self, tau: NDArray[np.floating]) -> NDArray[np.floating]:
        return np.full_like(tau, self.sigma_r, dtype=float)


class LinearVol(VolatilityModel):
    name = "linear"

    def __init__(self, sigma_r: float = 3.0, delta: float = 0.5, **_kw: object) -> None:
        self.sigma_r = sigma_r
        self.delta = delta

    def vol(self, tau: NDArray[np.floating]) -> NDArray[np.floating]:
        return self.sigma_r + self.delta * np.abs(tau)


class SqrtVol(VolatilityModel):
    name = "sqrt"

    def __init__(self, sigma_r: float = 3.0, delta: float = 0.5, **_kw: object) -> None:
        self.sigma_r = sigma_r
        self.delta = delta

    def vol(self, tau: NDArray[np.floating]) -> NDArray[np.floating]:
        return self.sigma_r * np.sqrt(1.0 + self.delta * np.abs(tau))

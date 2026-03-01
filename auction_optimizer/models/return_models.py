from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

_REGISTRY: dict[str, type["ReturnModel"]] = {}


def get_return_model(name: str) -> type["ReturnModel"]:
    if name not in _REGISTRY:
        raise ValueError(f"Unknown return model '{name}'. Available: {list(_REGISTRY)}")
    return _REGISTRY[name]


class ReturnModel:
    name: str = ""

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if cls.name:
            _REGISTRY[cls.name] = cls

    def mu(self, tau: NDArray[np.floating]) -> NDArray[np.floating]:
        raise NotImplementedError

    def vol(self, tau: NDArray[np.floating]) -> NDArray[np.floating]:
        raise NotImplementedError


class LinearReturn(ReturnModel):
    name = "linear"

    def __init__(self, alpha: float = 1.5, **_kw: object) -> None:
        self.alpha = alpha

    def mu(self, tau: NDArray[np.floating]) -> NDArray[np.floating]:
        return self.alpha * tau


class SaturatingReturn(ReturnModel):
    name = "saturating"

    def __init__(self, alpha: float = 1.5, beta: float = 0.3, **_kw: object) -> None:
        self.alpha = alpha
        self.beta = beta

    def mu(self, tau: NDArray[np.floating]) -> NDArray[np.floating]:
        return self.alpha * tau / (1.0 + self.beta * tau)


class ThresholdReturn(ReturnModel):
    name = "threshold"

    def __init__(self, alpha: float = 1.5, thresh: float = 0.5, **_kw: object) -> None:
        self.alpha = alpha
        self.thresh = thresh

    def mu(self, tau: NDArray[np.floating]) -> NDArray[np.floating]:
        return self.alpha * np.maximum(tau - self.thresh, 0.0)


class QuadraticReturn(ReturnModel):
    name = "quadratic"

    def __init__(self, alpha: float = 1.5, gamma: float = -0.1, **_kw: object) -> None:
        self.alpha = alpha
        self.gamma = gamma

    def mu(self, tau: NDArray[np.floating]) -> NDArray[np.floating]:
        return self.alpha * tau + self.gamma * tau**2

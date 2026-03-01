from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

RIDGE_EPS = 1e-8
WEIGHT_CLIP = 1e-6


def _ensure_psd(Sigma: NDArray[np.floating]) -> NDArray[np.floating]:
    eigvals = np.linalg.eigvalsh(Sigma)
    if eigvals.min() < -RIDGE_EPS:
        raise ValueError("Covariance matrix has large negative eigenvalues — check MC output")
    if eigvals.min() < RIDGE_EPS:
        Sigma = Sigma + RIDGE_EPS * np.eye(Sigma.shape[0])
    return Sigma


def solve_cvxpy(
    m: NDArray[np.floating], Sigma: NDArray[np.floating]
) -> dict:
    import cvxpy as cp

    Sigma = _ensure_psd(Sigma)
    K = len(m)
    w = cp.Variable(K, nonneg=True)
    objective = cp.Maximize(m @ w)
    constraints = [cp.quad_form(w, Sigma) <= 1.0]
    prob = cp.Problem(objective, constraints)
    prob.solve(solver=cp.ECOS, warm_start=True)

    if prob.status not in ("optimal", "optimal_inaccurate"):
        raise RuntimeError(f"CVXPY solve failed: {prob.status}")

    w_raw = np.array(w.value).flatten()
    lam = float(constraints[0].dual_value)

    return _post_process(w_raw, m, Sigma, lam)


def solve_projected_gradient(
    m: NDArray[np.floating],
    Sigma: NDArray[np.floating],
    max_iter: int = 2000,
    lr0: float = 0.01,
    tol: float = 1e-8,
) -> dict:
    Sigma = _ensure_psd(Sigma)
    K = len(m)
    w = np.ones(K) / K

    for it in range(max_iter):
        lr = lr0 / (1 + 0.001 * it)
        quad = float(w @ Sigma @ w)
        if quad < 1e-15:
            quad = 1e-15
        lam = float(m @ w) / (2.0 * quad)

        grad = m - 2.0 * lam * (Sigma @ w)
        w_new = w + lr * grad
        w_new = np.maximum(w_new, 0.0)

        q = float(w_new @ Sigma @ w_new)
        if q > 1.0:
            w_new = w_new / np.sqrt(q)

        if np.linalg.norm(w_new - w) < tol:
            w = w_new
            break
        w = w_new

    lam = float(m @ w) / (2.0 * max(float(w @ Sigma @ w), 1e-15))
    return _post_process(w, m, Sigma, lam)


def _post_process(
    w_raw: NDArray[np.floating],
    m: NDArray[np.floating],
    Sigma: NDArray[np.floating],
    lam: float,
) -> dict:
    w = np.maximum(w_raw, 0.0)
    w[w < WEIGHT_CLIP] = 0.0
    w_sum = w.sum()
    if w_sum < 1e-12:
        w = np.ones_like(w) / len(w)
    else:
        w = w / w_sum

    exp_ret = float(m @ w)
    var_p = float(w @ Sigma @ w)
    std_p = np.sqrt(max(var_p, 0.0))
    sharpe = exp_ret / std_p if std_p > 1e-12 else 0.0

    Sigma_w = Sigma @ w
    nu = m - 2.0 * lam * Sigma_w
    nu = np.maximum(nu, 0.0)
    active_set = (w > 0).tolist()
    residuals = np.abs(m - 2.0 * lam * Sigma_w - nu)

    return {
        "weights": w.tolist(),
        "sharpe": sharpe,
        "expected_return": exp_ret,
        "std_dev": std_p,
        "kkt": {
            "lambda_": lam,
            "nu": nu.tolist(),
            "active_set": active_set,
            "residuals": residuals.tolist(),
        },
    }


def solve(m: NDArray[np.floating], Sigma: NDArray[np.floating]) -> dict:
    try:
        return solve_cvxpy(m, Sigma)
    except Exception:
        return solve_projected_gradient(m, Sigma)

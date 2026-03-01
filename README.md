# Treasury Auction Ladder Optimizer

Sharpe-maximizing competitive bidding strategy optimizer for US Treasury auctions. This application determines optimal bid placement across multiple yield levels by recasting the ladder bidding problem as a mean-variance portfolio optimization (QCQP).

## Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **[uv](https://docs.astral.sh/uv/)** — Python package manager

## Quick Start

### 1. Install Python Dependencies

```bash
uv sync
```

### 2. Build the Frontend

```bash
cd frontend
npm install
npm run build
cd ..
```

### 3. Run the Application

```bash
uv run uvicorn auction_optimizer.api.main:app --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000** in your browser. The built frontend is served from the same port.

## Development Mode

For development with hot-reload on the frontend:

**Terminal 1 — Backend:**
```bash
uv run uvicorn auction_optimizer.api.main:app --reload --port 8000
```

**Terminal 2 — Frontend dev server:**
```bash
cd frontend
npm run dev
```

The Vite dev server (port 5173) proxies API requests to the backend on port 8000.

## How to Use

1. **Configure parameters** in the left sidebar:
   - **σₐ** — Auction dispersion in basis points (how much auctions typically tail)
   - **# Rungs** — Number of ladder levels (3–10)
   - **μ(τ) model** — Expected return model: linear, saturating, threshold, or quadratic
   - **α** — Return sensitivity (bps of rally per bps of tail)
   - **v(τ) model** — Return volatility model: constant, linear, or sqrt
   - **σᵣ** — Post-auction return volatility
   - **MC Paths** — Monte Carlo sample size

2. **Click "Run Optimizer"** to compute the optimal bid ladder.

3. **Explore the tabs:**

   | Tab | What It Shows |
   |-----|---------------|
   | **Optimal Weights** | Bar chart of optimal weight allocation per rung, summary stats (Sharpe, E[PnL], σ) |
   | **μ(τ) & v(τ) Curves** | Return and volatility functions overlaid with auction tail density |
   | **Exposure Profile** | Step function showing cumulative filled exposure as tail grows |
   | **PnL Distribution** | Histogram of strategy PnL with risk stats (VaR, CVaR, win rate) |
   | **Sensitivity** | How Sharpe changes with σₐ, α, and σᵣ; weight allocation heatmap |
   | **Covariance** | Covariance and correlation matrices showing nested fill structure |
   | **KKT Diagnostics** | Per-rung optimality analysis — why rungs are active or inactive |
   | **Two-Rung Analytic** | K=2 closed-form solution with interactive exploration |
   | **Custom Scenario** | Define your own discrete distribution — see below |

## Custom Scenario Mode

The **Custom Scenario** tab lets you bypass parametric models and define your own discrete auction tail distribution directly. This is useful when you have proprietary estimates for specific outcomes.

Each row specifies a scenario:

| Field | Description |
|-------|-------------|
| **τ (bps)** | Tail value — where the auction might print |
| **Probability** | Your estimated likelihood (auto-normalized) |
| **μ (bps)** | Conditional expected return if this tail occurs |
| **v (bps)** | Conditional return volatility |

The engine computes E[Xᵢ] and Cov(Xᵢ,Xⱼ) analytically from these scenarios (no Monte Carlo needed for moments), then solves the same QCQP. MC is only used for PnL distribution simulation.

**Thresholds** are auto-derived from your τ values (midpoints between consecutive positive taus), or you can specify them manually.

Three built-in presets are provided: **Tight Auction**, **Fat Tail**, and **Bimodal**.

### Custom Scenario API

```bash
curl -X POST http://localhost:8000/api/optimize_custom \
  -H 'Content-Type: application/json' \
  -d '{
    "scenarios": [
      {"tau": 0.5, "probability": 0.30, "mu": 0.8, "vol": 2.5},
      {"tau": 1.5, "probability": 0.25, "mu": 2.0, "vol": 3.0},
      {"tau": 3.0, "probability": 0.10, "mu": 4.0, "vol": 4.0},
      {"tau": 5.0, "probability": 0.03, "mu": 6.0, "vol": 5.0}
    ],
    "n_sims": 50000
  }'
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/optimize` | POST | Full optimization: weights, Sharpe, moments, KKT |
| `/api/sensitivity` | POST | Parameter sweep over any model parameter |
| `/api/simulate` | POST | MC samples for PnL histograms |
| `/api/curves` | POST | Evaluate μ(τ), v(τ), f(τ) over a grid |
| `/api/kkt` | POST | KKT diagnostics with marginal risk contributions |
| `/api/optimize_custom` | POST | Optimize from user-defined discrete scenarios |

Interactive API docs at **http://localhost:8000/docs**.

## Project Structure

```
auctions/
├── auction_optimizer/
│   ├── models/
│   │   ├── return_models.py       # μ(τ): linear, saturating, threshold, quadratic
│   │   ├── volatility_models.py   # v(τ): constant, linear, sqrt
│   │   └── auction_model.py       # τ ~ N(0, σ²) distribution
│   ├── engine/
│   │   ├── monte_carlo.py         # MC sampling with antithetic variates
│   │   ├── solver.py              # CVXPY QCQP + projected gradient fallback
│   │   ├── sensitivity.py         # Parameter sweep engine
│   │   ├── analytics.py           # PnL statistics and risk metrics
│   │   └── custom_scenario.py     # Analytical moments from discrete scenarios
│   ├── api/
│   │   ├── main.py                # FastAPI application
│   │   ├── schemas.py             # Pydantic request/response models
│   │   └── routes.py              # API endpoint definitions
│   └── config.py                  # Default parameters
├── frontend/                      # Vue.js SPA
│   └── src/
│       ├── views/                 # Tab view components
│       ├── api/client.js          # API client
│       └── App.vue                # Main layout with controls
├── pyproject.toml                 # Python dependencies (managed by uv)
└── README.md
```

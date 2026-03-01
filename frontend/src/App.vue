<template>
  <div class="sidebar">
    <h1>Auction Ladder Optimizer</h1>
    <p class="subtitle">Sharpe-Maximizing Bidding Strategy</p>

    <div class="control-group">
      <label>σₐ — Auction Dispersion (bps) <span class="value-display">{{ params.sigma_a.toFixed(2) }}</span></label>
      <input type="range" v-model.number="params.sigma_a" min="0.5" max="5.0" step="0.25" />
    </div>

    <div class="control-group">
      <label># Rungs <span class="value-display">{{ params.n_rungs }}</span></label>
      <input type="range" v-model.number="params.n_rungs" min="3" max="10" step="1" />
    </div>

    <div class="control-group">
      <label>μ(τ) Return Model</label>
      <select v-model="params.mu_model">
        <option value="linear">Linear — α·τ</option>
        <option value="saturating">Saturating — α·τ/(1+β·τ)</option>
        <option value="threshold">Threshold — α·max(τ−θ, 0)</option>
        <option value="quadratic">Quadratic — α·τ+γ·τ²</option>
      </select>
    </div>

    <div class="control-group">
      <label>α — Return Sensitivity <span class="value-display">{{ params.mu_params.alpha.toFixed(1) }}</span></label>
      <input type="range" v-model.number="params.mu_params.alpha" min="0.1" max="4.0" step="0.1" />
    </div>

    <div class="control-group" v-if="params.mu_model === 'saturating'">
      <label>β — Saturation Rate <span class="value-display">{{ (params.mu_params.beta ?? 0.3).toFixed(2) }}</span></label>
      <input type="range" v-model.number="params.mu_params.beta" min="0.05" max="1.0" step="0.05" />
    </div>

    <div class="control-group" v-if="params.mu_model === 'threshold'">
      <label>θ — Threshold <span class="value-display">{{ (params.mu_params.thresh ?? 0.5).toFixed(2) }}</span></label>
      <input type="range" v-model.number="params.mu_params.thresh" min="0.1" max="3.0" step="0.1" />
    </div>

    <div class="control-group" v-if="params.mu_model === 'quadratic'">
      <label>γ — Quadratic Coeff <span class="value-display">{{ (params.mu_params.gamma ?? -0.1).toFixed(2) }}</span></label>
      <input type="range" v-model.number="params.mu_params.gamma" min="-0.5" max="0.5" step="0.05" />
    </div>

    <div class="divider"></div>

    <div class="control-group">
      <label>v(τ) Volatility Model</label>
      <select v-model="params.vol_model">
        <option value="constant">Constant — σᵣ</option>
        <option value="linear">Linear — σᵣ + δ·|τ|</option>
        <option value="sqrt">Square Root — σᵣ·√(1+δ·|τ|)</option>
      </select>
    </div>

    <div class="control-group">
      <label>σᵣ — Return Volatility (bps) <span class="value-display">{{ params.vol_params.sigma_r.toFixed(2) }}</span></label>
      <input type="range" v-model.number="params.vol_params.sigma_r" min="0.5" max="8.0" step="0.25" />
    </div>

    <div class="control-group" v-if="params.vol_model !== 'constant'">
      <label>δ — Vol Scaling <span class="value-display">{{ (params.vol_params.delta ?? 0.5).toFixed(2) }}</span></label>
      <input type="range" v-model.number="params.vol_params.delta" min="0.1" max="2.0" step="0.1" />
    </div>

    <div class="divider"></div>

    <div class="control-group">
      <label>MC Paths</label>
      <select v-model.number="params.n_sims">
        <option :value="10000">10,000</option>
        <option :value="25000">25,000</option>
        <option :value="50000">50,000</option>
        <option :value="100000">100,000</option>
      </select>
    </div>

    <button class="run-btn" @click="runOptimize" :disabled="loading">
      <span v-if="loading"><span class="spinner"></span> Computing...</span>
      <span v-else>Run Optimizer</span>
    </button>
  </div>

  <div class="main-content">
    <div class="tabs">
      <button class="tab-btn" :class="{ active: tab === 'weights' }" @click="tab = 'weights'">Optimal Weights</button>
      <button class="tab-btn" :class="{ active: tab === 'curves' }" @click="tab = 'curves'">μ(τ) & v(τ) Curves</button>
      <button class="tab-btn" :class="{ active: tab === 'exposure' }" @click="tab = 'exposure'">Exposure Profile</button>
      <button class="tab-btn" :class="{ active: tab === 'pnl' }" @click="tab = 'pnl'">PnL Distribution</button>
      <button class="tab-btn" :class="{ active: tab === 'sensitivity' }" @click="tab = 'sensitivity'">Sensitivity</button>
      <button class="tab-btn" :class="{ active: tab === 'covariance' }" @click="tab = 'covariance'">Covariance</button>
      <button class="tab-btn" :class="{ active: tab === 'kkt' }" @click="tab = 'kkt'">KKT Diagnostics</button>
      <button class="tab-btn" :class="{ active: tab === 'tworung' }" @click="tab = 'tworung'">Two-Rung Analytic</button>
      <button class="tab-btn custom-tab" :class="{ active: tab === 'custom' }" @click="tab = 'custom'">Custom Scenario</button>
    </div>

    <CustomScenarioView v-if="tab === 'custom'" />

    <template v-if="tab !== 'custom'">
      <div v-if="!result && !loading" class="loading-overlay">
        Configure parameters and click <strong>&nbsp;Run Optimizer&nbsp;</strong> to begin.
      </div>
      <div v-if="loading" class="loading-overlay">
        <span class="spinner"></span> Running optimization...
      </div>

      <template v-if="result && !loading">
        <WeightsView v-if="tab === 'weights'" :result="result" />
        <CurvesView v-if="tab === 'curves'" :params="params" />
        <ExposureView v-if="tab === 'exposure'" :result="result" />
        <PnlView v-if="tab === 'pnl'" :result="result" :params="params" />
        <SensitivityView v-if="tab === 'sensitivity'" :params="params" />
        <CovarianceView v-if="tab === 'covariance'" :result="result" />
        <KktView v-if="tab === 'kkt'" :params="params" />
        <TwoRungView v-if="tab === 'tworung'" />
      </template>
    </template>
  </div>
</template>

<script setup>
import { ref, reactive, watch } from 'vue'
import { optimize } from './api/client.js'
import WeightsView from './views/WeightsView.vue'
import CurvesView from './views/CurvesView.vue'
import ExposureView from './views/ExposureView.vue'
import PnlView from './views/PnlView.vue'
import SensitivityView from './views/SensitivityView.vue'
import CovarianceView from './views/CovarianceView.vue'
import KktView from './views/KktView.vue'
import TwoRungView from './views/TwoRungView.vue'
import CustomScenarioView from './views/CustomScenarioView.vue'

const tab = ref('weights')
const loading = ref(false)
const result = ref(null)

const params = reactive({
  sigma_a: 2.0,
  mu_model: 'linear',
  mu_params: { alpha: 1.5, beta: 0.3, thresh: 0.5, gamma: -0.1 },
  vol_model: 'constant',
  vol_params: { sigma_r: 3.0, delta: 0.5 },
  n_rungs: 6,
  n_sims: 50000,
})

function buildRequest() {
  const mp = { alpha: params.mu_params.alpha }
  if (params.mu_model === 'saturating') mp.beta = params.mu_params.beta
  if (params.mu_model === 'threshold') mp.thresh = params.mu_params.thresh
  if (params.mu_model === 'quadratic') mp.gamma = params.mu_params.gamma

  const vp = { sigma_r: params.vol_params.sigma_r }
  if (params.vol_model !== 'constant') vp.delta = params.vol_params.delta

  return {
    sigma_a: params.sigma_a,
    mu_model: params.mu_model,
    mu_params: mp,
    vol_model: params.vol_model,
    vol_params: vp,
    n_rungs: params.n_rungs,
    n_sims: params.n_sims,
  }
}

async function runOptimize() {
  loading.value = true
  try {
    const resp = await optimize(buildRequest())
    result.value = resp.data
  } catch (e) {
    console.error(e)
    alert('Optimization failed: ' + (e.response?.data?.detail || e.message))
  } finally {
    loading.value = false
  }
}
</script>

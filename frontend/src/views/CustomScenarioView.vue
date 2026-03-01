<template>
  <div>
    <div class="annotation">
      <strong>Custom Scenario Optimizer.</strong> Define your own discrete auction tail distribution by specifying
      scenario bins. Each bin has a tail value τ (bps), its estimated probability, the conditional expected return μ,
      and the conditional return volatility v. The optimizer computes E[Xᵢ] and Cov(Xᵢ,Xⱼ) analytically from your
      scenarios — no parametric model assumptions needed — then solves the same QCQP to find optimal weights.
      Thresholds are auto-derived from your τ values or can be set manually.
    </div>

    <div class="card">
      <h3>Scenario Definitions</h3>
      <p style="font-size: 12px; color: var(--text-muted); margin-bottom: 12px">
        Each row defines a state of the world: where the auction might tail, how likely it is,
        and the return distribution conditional on that outcome. Probabilities are auto-normalized.
      </p>
      <table class="rung-table">
        <thead>
          <tr>
            <th>τ (bps)</th>
            <th>Probability</th>
            <th>μ — E[R|τ] (bps)</th>
            <th>v — Vol[R|τ] (bps)</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(s, i) in scenarios" :key="i">
            <td><input type="number" v-model.number="s.tau" step="0.1" class="scenario-input" /></td>
            <td><input type="number" v-model.number="s.probability" step="0.01" min="0.001" class="scenario-input" /></td>
            <td><input type="number" v-model.number="s.mu" step="0.1" class="scenario-input" /></td>
            <td><input type="number" v-model.number="s.vol" step="0.1" min="0" class="scenario-input" /></td>
            <td>
              <button class="remove-btn" @click="removeScenario(i)" v-if="scenarios.length > 2" title="Remove">✕</button>
            </td>
          </tr>
        </tbody>
      </table>
      <div style="display: flex; gap: 8px; margin-top: 12px">
        <button class="add-btn" @click="addScenario">+ Add Scenario</button>
        <button class="add-btn" @click="loadPreset('tight')">Preset: Tight Auction</button>
        <button class="add-btn" @click="loadPreset('fat_tail')">Preset: Fat Tail</button>
        <button class="add-btn" @click="loadPreset('bimodal')">Preset: Bimodal</button>
      </div>
    </div>

    <div class="card">
      <h3>Threshold Settings</h3>
      <div class="control-group" style="margin-bottom: 12px">
        <label style="display: flex; align-items: center; gap: 8px; text-transform: none; font-size: 13px">
          <input type="checkbox" v-model="useCustomThresholds" />
          Manually specify thresholds (otherwise auto-derived from scenario τ values)
        </label>
      </div>
      <div v-if="useCustomThresholds" style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap">
        <span v-for="(t, i) in customThresholds" :key="i" style="display: flex; align-items: center; gap: 2px">
          <input type="number" v-model.number="customThresholds[i]" step="0.1" class="scenario-input" style="width: 70px" />
          <button class="remove-btn" v-if="customThresholds.length > 1" @click="customThresholds.splice(i, 1)">✕</button>
        </span>
        <button class="add-btn" @click="customThresholds.push(customThresholds[customThresholds.length - 1] + 1)">+</button>
      </div>
      <div v-else class="control-group" style="margin-top: 8px">
        <label>Max Rungs <span class="value-display">{{ maxRungs }}</span></label>
        <input type="range" v-model.number="maxRungs" min="2" max="10" step="1" />
      </div>
    </div>

    <div class="control-group" style="margin-bottom: 20px">
      <label>MC Paths for PnL Simulation</label>
      <select v-model.number="nSims" style="width: 160px">
        <option :value="10000">10,000</option>
        <option :value="25000">25,000</option>
        <option :value="50000">50,000</option>
        <option :value="100000">100,000</option>
      </select>
    </div>

    <button class="run-btn" @click="runCustom" :disabled="loading" style="max-width: 300px; margin-bottom: 24px">
      <span v-if="loading"><span class="spinner"></span> Computing...</span>
      <span v-else>Optimize Custom Scenario</span>
    </button>

    <template v-if="result && !loading">
      <div class="stat-grid" style="margin-bottom: 20px">
        <div class="stat-card">
          <div class="label">Sharpe Ratio</div>
          <div class="value accent">{{ result.sharpe.toFixed(4) }}</div>
        </div>
        <div class="stat-card">
          <div class="label">E[PnL] (bps)</div>
          <div class="value positive">{{ result.expected_return.toFixed(4) }}</div>
        </div>
        <div class="stat-card">
          <div class="label">σ[PnL] (bps)</div>
          <div class="value">{{ result.std_dev.toFixed(4) }}</div>
        </div>
        <div class="stat-card">
          <div class="label">Active Rungs</div>
          <div class="value accent">{{ activeCount }} / {{ result.weights.length }}</div>
        </div>
        <div class="stat-card">
          <div class="label">Win Rate</div>
          <div class="value positive">{{ (result.pnl_stats.win_rate * 100).toFixed(1) }}%</div>
        </div>
        <div class="stat-card">
          <div class="label">5% CVaR</div>
          <div class="value negative">{{ result.pnl_stats.cvar_5.toFixed(4) }}</div>
        </div>
      </div>

      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px">
        <div class="card">
          <h3>Optimal Weight Allocation</h3>
          <div class="chart-container">
            <Bar :data="weightChartData" :options="barOpts" />
          </div>
        </div>

        <div class="card">
          <h3>PnL Distribution</h3>
          <div class="chart-container">
            <Bar :data="pnlChartData" :options="pnlOpts" />
          </div>
        </div>
      </div>

      <div class="card">
        <h3>Rung Details</h3>
        <table class="rung-table">
          <thead>
            <tr>
              <th>Rung</th>
              <th>Threshold (bps)</th>
              <th>Weight (%)</th>
              <th>E[Xᵢ] (bps)</th>
              <th>Marginal Risk (Σw)ᵢ</th>
              <th>νᵢ</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(w, i) in result.weights" :key="i">
              <td>{{ i + 1 }}</td>
              <td>{{ result.thresholds[i].toFixed(2) }}</td>
              <td>{{ (w * 100).toFixed(2) }}</td>
              <td>{{ result.mean_vector[i].toFixed(4) }}</td>
              <td>{{ result.marginal_risk[i].toFixed(4) }}</td>
              <td>{{ result.kkt.nu[i].toFixed(4) }}</td>
              <td>
                <span class="active-badge" :class="w > 0 ? 'yes' : 'no'">
                  {{ w > 0 ? 'Active' : 'Inactive' }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <h3>Covariance Matrix</h3>
        <div style="overflow-x: auto">
          <table class="rung-table" style="font-size: 12px">
            <thead>
              <tr>
                <th></th>
                <th v-for="(_, j) in result.cov_matrix" :key="j">b{{ j + 1 }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(row, i) in result.cov_matrix" :key="i">
                <td style="font-weight: 600; color: var(--text-muted)">b{{ i + 1 }}</td>
                <td v-for="(val, j) in row" :key="j" :style="{ background: covColor(val), textAlign: 'center' }">
                  {{ val.toFixed(4) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { Bar } from 'vue-chartjs'
import { Chart, BarElement, CategoryScale, LinearScale, Tooltip, Legend } from 'chart.js'
import { optimizeCustom } from '../api/client.js'

Chart.register(BarElement, CategoryScale, LinearScale, Tooltip, Legend)

const loading = ref(false)
const result = ref(null)
const useCustomThresholds = ref(false)
const customThresholds = reactive([0.5, 1.5, 2.5])
const maxRungs = ref(6)
const nSims = ref(50000)

const scenarios = reactive([
  { tau: 0.5, probability: 0.30, mu: 0.8, vol: 2.5 },
  { tau: 1.5, probability: 0.25, mu: 2.0, vol: 3.0 },
  { tau: 3.0, probability: 0.10, mu: 4.0, vol: 4.0 },
  { tau: 5.0, probability: 0.03, mu: 6.0, vol: 5.0 },
])

function addScenario() {
  const last = scenarios[scenarios.length - 1]
  scenarios.push({ tau: last.tau + 1, probability: 0.05, mu: last.mu + 1, vol: last.vol })
}

function removeScenario(i) {
  scenarios.splice(i, 1)
}

function loadPreset(name) {
  scenarios.length = 0
  if (name === 'tight') {
    scenarios.push(
      { tau: 0.25, probability: 0.40, mu: 0.3, vol: 2.0 },
      { tau: 0.75, probability: 0.30, mu: 1.0, vol: 2.5 },
      { tau: 1.5,  probability: 0.10, mu: 2.0, vol: 3.0 },
      { tau: 2.5,  probability: 0.02, mu: 3.5, vol: 3.5 },
    )
  } else if (name === 'fat_tail') {
    scenarios.push(
      { tau: 0.5,  probability: 0.20, mu: 0.5, vol: 3.0 },
      { tau: 1.5,  probability: 0.20, mu: 2.0, vol: 3.5 },
      { tau: 3.0,  probability: 0.15, mu: 4.5, vol: 4.0 },
      { tau: 5.0,  probability: 0.10, mu: 7.0, vol: 5.0 },
      { tau: 8.0,  probability: 0.05, mu: 10.0, vol: 7.0 },
    )
  } else if (name === 'bimodal') {
    scenarios.push(
      { tau: 0.5,  probability: 0.35, mu: 0.5, vol: 2.0 },
      { tau: 1.0,  probability: 0.05, mu: 1.2, vol: 3.0 },
      { tau: 3.0,  probability: 0.25, mu: 5.0, vol: 3.5 },
      { tau: 4.0,  probability: 0.10, mu: 6.5, vol: 4.0 },
    )
  }
}

async function runCustom() {
  loading.value = true
  try {
    const req = {
      scenarios: scenarios.map(s => ({ ...s })),
      n_sims: nSims.value,
    }
    if (useCustomThresholds.value) {
      req.thresholds = [...customThresholds].sort((a, b) => a - b)
    } else {
      req.n_rungs = maxRungs.value
    }
    const resp = await optimizeCustom(req)
    result.value = resp.data
  } catch (e) {
    console.error(e)
    alert('Custom optimization failed: ' + (e.response?.data?.detail || e.message))
  } finally {
    loading.value = false
  }
}

const activeCount = computed(() => result.value ? result.value.weights.filter(w => w > 0).length : 0)

const rungColors = [
  '#6c8cff', '#4ade80', '#fbbf24', '#f87171',
  '#a78bfa', '#fb923c', '#22d3ee', '#e879f9', '#34d399', '#f472b6',
]

const weightChartData = computed(() => {
  if (!result.value) return { labels: [], datasets: [] }
  return {
    labels: result.value.thresholds.map((t, i) => `b${i + 1}=${t.toFixed(1)}`),
    datasets: [{
      label: 'Weight (%)',
      data: result.value.weights.map(w => w * 100),
      backgroundColor: result.value.weights.map((_, i) => rungColors[i % rungColors.length]),
      borderRadius: 4,
      maxBarThickness: 60,
    }],
  }
})

const pnlChartData = computed(() => {
  if (!result.value?.pnl_all) return { labels: [], datasets: [] }
  const data = result.value.pnl_all
  const nBins = 50
  const min = Math.min(...data)
  const max = Math.max(...data)
  const range = max - min || 1
  const binWidth = range / nBins
  const counts = new Array(nBins).fill(0)
  const binCenters = []
  for (let i = 0; i < nBins; i++) binCenters.push(min + (i + 0.5) * binWidth)
  for (const v of data) {
    const idx = Math.min(Math.floor((v - min) / binWidth), nBins - 1)
    counts[idx]++
  }
  return {
    labels: binCenters.map(c => c.toFixed(2)),
    datasets: [{
      label: 'Frequency',
      data: counts,
      backgroundColor: binCenters.map(c => c >= 0 ? 'rgba(74, 222, 128, 0.7)' : 'rgba(248, 113, 113, 0.7)'),
      borderWidth: 0,
      barPercentage: 1.0,
      categoryPercentage: 1.0,
    }],
  }
})

const barOpts = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { display: false } },
  scales: {
    y: { beginAtZero: true, title: { display: true, text: 'Weight (%)', color: '#8b8fa3' }, grid: { color: '#2a2e3d' }, ticks: { color: '#8b8fa3' } },
    x: { grid: { display: false }, ticks: { color: '#8b8fa3' } },
  },
}

const pnlOpts = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { display: false } },
  scales: {
    x: { title: { display: true, text: 'PnL (bps)', color: '#8b8fa3' }, grid: { color: '#2a2e3d' }, ticks: { color: '#8b8fa3', maxTicksLimit: 10 } },
    y: { title: { display: true, text: 'Freq', color: '#8b8fa3' }, grid: { color: '#2a2e3d' }, ticks: { color: '#8b8fa3' } },
  },
}

function covColor(val) {
  if (!result.value) return 'transparent'
  const maxVal = Math.max(...result.value.cov_matrix.flat().map(Math.abs))
  const intensity = Math.min(Math.abs(val) / (maxVal || 1), 1)
  return `rgba(108, 140, 255, ${intensity * 0.4})`
}
</script>

<style scoped>
.scenario-input {
  width: 90px;
  padding: 6px 8px;
  background: var(--surface2);
  border: 1px solid var(--border);
  color: var(--text);
  border-radius: var(--radius);
  font-family: var(--font-mono);
  font-size: 13px;
  text-align: right;
  outline: none;
}
.scenario-input:focus {
  border-color: var(--accent);
}
.remove-btn {
  background: none;
  border: none;
  color: var(--red);
  cursor: pointer;
  font-size: 14px;
  padding: 4px 6px;
  border-radius: 4px;
}
.remove-btn:hover {
  background: rgba(248, 113, 113, 0.15);
}
.add-btn {
  padding: 6px 14px;
  background: var(--surface2);
  border: 1px solid var(--border);
  color: var(--text-muted);
  border-radius: var(--radius);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.15s;
}
.add-btn:hover {
  border-color: var(--accent);
  color: var(--text);
}
</style>

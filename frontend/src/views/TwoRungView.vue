<template>
  <div>
    <div class="annotation">
      <strong>Two-Rung Analytic Solution.</strong> With K=2 rungs, the optimization has a closed-form solution that
      builds intuition for the general case. The optimal weight split between rungs 1 and 2 depends on the ratio of
      their expected edges and the covariance structure. This view lets you explore the K=2 case with sliders and
      compare the analytical formula with the numerical solver output.
    </div>

    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 20px">
      <div class="card">
        <h3>Two-Rung Parameters</h3>
        <div class="control-group">
          <label>σₐ (bps) <span class="value-display">{{ sigma_a.toFixed(1) }}</span></label>
          <input type="range" v-model.number="sigma_a" min="0.5" max="5.0" step="0.25" />
        </div>
        <div class="control-group">
          <label>α <span class="value-display">{{ alpha.toFixed(1) }}</span></label>
          <input type="range" v-model.number="alpha" min="0.5" max="4.0" step="0.1" />
        </div>
        <div class="control-group">
          <label>σᵣ (bps) <span class="value-display">{{ sigma_r.toFixed(1) }}</span></label>
          <input type="range" v-model.number="sigma_r" min="1.0" max="8.0" step="0.5" />
        </div>
        <button class="run-btn" @click="compute" :disabled="loading" style="margin-top: 8px">
          {{ loading ? 'Computing...' : 'Compute K=2' }}
        </button>
      </div>

      <div class="card" v-if="result">
        <h3>Results Comparison</h3>
        <table class="rung-table">
          <thead>
            <tr><th></th><th>Rung 1</th><th>Rung 2</th></tr>
          </thead>
          <tbody>
            <tr><td>Threshold</td><td>{{ result.thresholds[0].toFixed(2) }}</td><td>{{ result.thresholds[1].toFixed(2) }}</td></tr>
            <tr><td>Weight (%)</td><td>{{ (result.weights[0] * 100).toFixed(2) }}</td><td>{{ (result.weights[1] * 100).toFixed(2) }}</td></tr>
            <tr><td>E[Xᵢ]</td><td>{{ result.mean_vector[0].toFixed(4) }}</td><td>{{ result.mean_vector[1].toFixed(4) }}</td></tr>
          </tbody>
        </table>
        <div class="stat-grid" style="margin-top: 16px">
          <div class="stat-card">
            <div class="label">Sharpe</div>
            <div class="value accent">{{ result.sharpe.toFixed(4) }}</div>
          </div>
          <div class="stat-card">
            <div class="label">E[PnL]</div>
            <div class="value positive">{{ result.expected_return.toFixed(4) }}</div>
          </div>
        </div>
      </div>
    </div>

    <div class="card" v-if="result">
      <h3>Weight Sensitivity to σₐ (K=2)</h3>
      <div class="chart-container">
        <Line :data="sweepChart" :options="sweepOpts" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { Line } from 'vue-chartjs'
import { Chart, LineElement, PointElement, CategoryScale, LinearScale, Tooltip, Legend, Filler } from 'chart.js'
import { optimize, sensitivity } from '../api/client.js'

Chart.register(LineElement, PointElement, CategoryScale, LinearScale, Tooltip, Legend, Filler)

const sigma_a = ref(2.0)
const alpha = ref(1.5)
const sigma_r = ref(3.0)
const loading = ref(false)
const result = ref(null)
const sweepResults = ref([])

const sweepChart = ref({ labels: [], datasets: [] })

async function compute() {
  loading.value = true
  try {
    const resp = await optimize({
      sigma_a: sigma_a.value,
      mu_model: 'linear',
      mu_params: { alpha: alpha.value },
      vol_model: 'constant',
      vol_params: { sigma_r: sigma_r.value },
      n_rungs: 2,
      n_sims: 50000,
    })
    result.value = resp.data

    const sweepResp = await sensitivity({
      sigma_a: sigma_a.value,
      mu_model: 'linear',
      mu_params: { alpha: alpha.value },
      vol_model: 'constant',
      vol_params: { sigma_r: sigma_r.value },
      n_rungs: 2,
      n_sims: 25000,
      sweep_param: 'sigma_a',
      sweep_values: [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0],
    })
    sweepResults.value = sweepResp.data

    const ok = sweepResp.data.filter(r => r.weights)
    sweepChart.value = {
      labels: ok.map(r => r.param_value.toFixed(1)),
      datasets: [
        {
          label: 'w₁ (%)',
          data: ok.map(r => r.weights[0] * 100),
          borderColor: '#6c8cff',
          backgroundColor: 'rgba(108, 140, 255, 0.1)',
          borderWidth: 2,
          fill: true,
        },
        {
          label: 'w₂ (%)',
          data: ok.map(r => r.weights[1] * 100),
          borderColor: '#4ade80',
          backgroundColor: 'rgba(74, 222, 128, 0.1)',
          borderWidth: 2,
          fill: true,
        },
      ],
    }
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

onMounted(compute)

const sweepOpts = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { labels: { color: '#8b8fa3' } } },
  scales: {
    x: { grid: { color: '#2a2e3d' }, ticks: { color: '#8b8fa3' }, title: { display: true, text: 'σₐ (bps)', color: '#8b8fa3' } },
    y: { grid: { color: '#2a2e3d' }, ticks: { color: '#8b8fa3' }, title: { display: true, text: 'Weight (%)', color: '#8b8fa3' }, min: 0, max: 100 },
  },
}
</script>

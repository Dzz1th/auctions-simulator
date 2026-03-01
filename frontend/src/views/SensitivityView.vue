<template>
  <div>
    <div class="annotation">
      <strong>Sensitivity Analysis.</strong> These charts show how the optimized Sharpe ratio responds to changes in
      key parameters. Sharpe vs σₐ reveals the signal-to-noise tradeoff: more auction dispersion means more opportunities
      but also more tail risk. Sharpe vs α shows the return of additional edge. Sharpe vs σᵣ captures the penalty from
      post-auction noise. The table below shows how weight allocations shift across parameter values.
    </div>

    <div v-if="loading" class="loading-overlay"><span class="spinner"></span> Running sensitivity sweeps...</div>

    <template v-if="!loading">
      <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 16px; margin-bottom: 20px">
        <div class="card">
          <h3>Sharpe vs σₐ</h3>
          <div class="chart-container" style="height: 240px">
            <Line :data="sigmaAData" :options="lineOpts('σₐ (bps)')" />
          </div>
        </div>
        <div class="card">
          <h3>Sharpe vs α</h3>
          <div class="chart-container" style="height: 240px">
            <Line :data="alphaData" :options="lineOpts('α')" />
          </div>
        </div>
        <div class="card">
          <h3>Sharpe vs σᵣ</h3>
          <div class="chart-container" style="height: 240px">
            <Line :data="sigmaRData" :options="lineOpts('σᵣ (bps)')" />
          </div>
        </div>
      </div>

      <div class="card" v-if="weightTable.length">
        <h3>Weight Allocations (σₐ sweep)</h3>
        <table class="rung-table">
          <thead>
            <tr>
              <th>σₐ</th>
              <th>Sharpe</th>
              <th v-for="i in nRungs" :key="i">w{{ i }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in weightTable" :key="row.param_value">
              <td>{{ row.param_value.toFixed(2) }}</td>
              <td>{{ row.sharpe?.toFixed(4) ?? '—' }}</td>
              <td v-for="(w, j) in row.weights || []" :key="j" :style="{ background: weightColor(w) }">
                {{ (w * 100).toFixed(1) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { Line } from 'vue-chartjs'
import { Chart, LineElement, PointElement, CategoryScale, LinearScale, Tooltip, Legend } from 'chart.js'
import { sensitivity } from '../api/client.js'

Chart.register(LineElement, PointElement, CategoryScale, LinearScale, Tooltip, Legend)

const props = defineProps({ params: Object })
const loading = ref(true)
const sigmaAResults = ref([])
const alphaResults = ref([])
const sigmaRResults = ref([])
const nRungs = computed(() => props.params.n_rungs)

function baseConfig() {
  const mp = { alpha: props.params.mu_params.alpha }
  if (props.params.mu_model === 'saturating') mp.beta = props.params.mu_params.beta
  if (props.params.mu_model === 'threshold') mp.thresh = props.params.mu_params.thresh
  if (props.params.mu_model === 'quadratic') mp.gamma = props.params.mu_params.gamma
  const vp = { sigma_r: props.params.vol_params.sigma_r }
  if (props.params.vol_model !== 'constant') vp.delta = props.params.vol_params.delta
  return {
    sigma_a: props.params.sigma_a,
    mu_model: props.params.mu_model,
    mu_params: mp,
    vol_model: props.params.vol_model,
    vol_params: vp,
    n_rungs: props.params.n_rungs,
    n_sims: Math.min(props.params.n_sims, 25000),
  }
}

function range(start, end, step) {
  const r = []
  for (let v = start; v <= end + step / 2; v += step) r.push(Math.round(v * 100) / 100)
  return r
}

onMounted(async () => {
  try {
    const [r1, r2, r3] = await Promise.all([
      sensitivity({ ...baseConfig(), sweep_param: 'sigma_a', sweep_values: range(0.5, 5.0, 0.5) }),
      sensitivity({ ...baseConfig(), sweep_param: 'alpha', sweep_values: range(0.5, 4.0, 0.5) }),
      sensitivity({ ...baseConfig(), sweep_param: 'sigma_r', sweep_values: range(1.0, 8.0, 1.0) }),
    ])
    sigmaAResults.value = r1.data
    alphaResults.value = r2.data
    sigmaRResults.value = r3.data
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
})

function makeChartData(results) {
  const ok = results.filter(r => r.sharpe != null)
  return {
    labels: ok.map(r => r.param_value.toFixed(1)),
    datasets: [{
      label: 'Sharpe',
      data: ok.map(r => r.sharpe),
      borderColor: '#6c8cff',
      backgroundColor: 'rgba(108, 140, 255, 0.1)',
      borderWidth: 2,
      pointRadius: 4,
      pointBackgroundColor: '#6c8cff',
      fill: true,
    }],
  }
}

const sigmaAData = computed(() => makeChartData(sigmaAResults.value))
const alphaData = computed(() => makeChartData(alphaResults.value))
const sigmaRData = computed(() => makeChartData(sigmaRResults.value))

const weightTable = computed(() => sigmaAResults.value.filter(r => r.weights))

function lineOpts(xlabel) {
  return {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: {
      x: { grid: { color: '#2a2e3d' }, ticks: { color: '#8b8fa3' }, title: { display: true, text: xlabel, color: '#8b8fa3' } },
      y: { grid: { color: '#2a2e3d' }, ticks: { color: '#8b8fa3' }, title: { display: true, text: 'Sharpe', color: '#8b8fa3' } },
    },
  }
}

function weightColor(w) {
  const alpha = Math.min(w * 1.5, 1)
  return `rgba(108, 140, 255, ${alpha * 0.3})`
}
</script>

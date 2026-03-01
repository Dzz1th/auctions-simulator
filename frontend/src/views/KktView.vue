<template>
  <div>
    <div class="annotation">
      <strong>KKT Diagnostics.</strong> The Karush–Kuhn–Tucker conditions reveal <em>why</em> each rung is active or inactive.
      For active rungs (wᵢ &gt; 0), the KKT multiplier νᵢ = 0 and the expected edge mᵢ equals 2λ·(Σw)ᵢ — the marginal
      risk contribution scaled by the shadow price of risk λ. For inactive rungs (wᵢ = 0), νᵢ &gt; 0 means the rung's
      edge is too low relative to its risk cost. The edge-to-risk ratio is equalized across all active rungs.
    </div>

    <div v-if="loading" class="loading-overlay"><span class="spinner"></span> Computing KKT...</div>

    <template v-if="kktData">
      <div class="stat-grid" style="margin-bottom: 20px">
        <div class="stat-card">
          <div class="label">Shadow Price λ</div>
          <div class="value accent">{{ kktData.kkt.lambda_.toFixed(4) }}</div>
        </div>
        <div class="stat-card">
          <div class="label">Sharpe</div>
          <div class="value accent">{{ kktData.sharpe.toFixed(4) }}</div>
        </div>
      </div>

      <div class="card">
        <h3>Per-Rung KKT Analysis</h3>
        <table class="rung-table">
          <thead>
            <tr>
              <th>Rung</th>
              <th>bᵢ (bps)</th>
              <th>wᵢ (%)</th>
              <th>mᵢ = E[Xᵢ]</th>
              <th>(Σw)ᵢ</th>
              <th>2λ·(Σw)ᵢ</th>
              <th>νᵢ</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(_, i) in kktData.weights" :key="i">
              <td>{{ i + 1 }}</td>
              <td>{{ kktData.thresholds[i].toFixed(2) }}</td>
              <td>{{ (kktData.weights[i] * 100).toFixed(2) }}</td>
              <td>{{ kktData.mean_vector[i].toFixed(4) }}</td>
              <td>{{ kktData.marginal_risk[i].toFixed(4) }}</td>
              <td>{{ (2 * kktData.kkt.lambda_ * kktData.marginal_risk[i]).toFixed(4) }}</td>
              <td>{{ kktData.kkt.nu[i].toFixed(4) }}</td>
              <td>
                <span class="active-badge" :class="kktData.kkt.active_set[i] ? 'yes' : 'no'">
                  {{ kktData.kkt.active_set[i] ? 'Active' : 'Inactive' }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <h3>Edge vs Marginal Risk Contribution</h3>
        <div class="chart-container">
          <Bar :data="chartData" :options="chartOptions" />
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { Bar } from 'vue-chartjs'
import { Chart, BarElement, CategoryScale, LinearScale, Tooltip, Legend } from 'chart.js'
import { getKKT } from '../api/client.js'

Chart.register(BarElement, CategoryScale, LinearScale, Tooltip, Legend)

const props = defineProps({ params: Object })
const loading = ref(true)
const kktData = ref(null)

onMounted(async () => {
  try {
    const mp = { alpha: props.params.mu_params.alpha }
    if (props.params.mu_model === 'saturating') mp.beta = props.params.mu_params.beta
    if (props.params.mu_model === 'threshold') mp.thresh = props.params.mu_params.thresh
    if (props.params.mu_model === 'quadratic') mp.gamma = props.params.mu_params.gamma
    const vp = { sigma_r: props.params.vol_params.sigma_r }
    if (props.params.vol_model !== 'constant') vp.delta = props.params.vol_params.delta

    const resp = await getKKT({
      sigma_a: props.params.sigma_a,
      mu_model: props.params.mu_model,
      mu_params: mp,
      vol_model: props.params.vol_model,
      vol_params: vp,
      n_rungs: props.params.n_rungs,
      n_sims: props.params.n_sims,
    })
    kktData.value = resp.data
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
})

const chartData = computed(() => {
  if (!kktData.value) return { labels: [], datasets: [] }
  const labels = kktData.value.thresholds.map((t, i) => `b${i + 1}=${t.toFixed(1)}`)
  const lam2 = 2 * kktData.value.kkt.lambda_
  return {
    labels,
    datasets: [
      {
        label: 'mᵢ (Edge)',
        data: kktData.value.mean_vector,
        backgroundColor: 'rgba(74, 222, 128, 0.7)',
        borderRadius: 4,
      },
      {
        label: '2λ·(Σw)ᵢ (Risk Cost)',
        data: kktData.value.marginal_risk.map(r => r * lam2),
        backgroundColor: 'rgba(108, 140, 255, 0.7)',
        borderRadius: 4,
      },
    ],
  }
})

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { labels: { color: '#8b8fa3' } } },
  scales: {
    x: { grid: { display: false }, ticks: { color: '#8b8fa3' } },
    y: { grid: { color: '#2a2e3d' }, ticks: { color: '#8b8fa3' }, title: { display: true, text: 'bps', color: '#8b8fa3' } },
  },
}
</script>

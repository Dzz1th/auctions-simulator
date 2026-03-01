<template>
  <div>
    <div class="annotation">
      <strong>PnL Distribution.</strong> This histogram shows the full distribution of strategy PnL across Monte Carlo
      scenarios. Green bars are profitable outcomes; red bars are losses. The zero-mass bar (leftmost) corresponds to
      auctions where τ &lt; b₁ — none of the bids fill, resulting in zero PnL. The stats below summarize tail risk
      (VaR, CVaR) and overall performance.
    </div>

    <div class="stat-grid" style="margin-bottom: 20px">
      <div class="stat-card">
        <div class="label">E[PnL]</div>
        <div class="value" :class="stats.mean >= 0 ? 'positive' : 'negative'">{{ stats.mean?.toFixed(4) }}</div>
      </div>
      <div class="stat-card">
        <div class="label">σ[PnL]</div>
        <div class="value">{{ stats.std?.toFixed(4) }}</div>
      </div>
      <div class="stat-card">
        <div class="label">Skewness</div>
        <div class="value">{{ stats.skewness?.toFixed(3) }}</div>
      </div>
      <div class="stat-card">
        <div class="label">Win Rate</div>
        <div class="value positive">{{ (stats.win_rate * 100)?.toFixed(1) }}%</div>
      </div>
      <div class="stat-card">
        <div class="label">5% VaR</div>
        <div class="value negative">{{ stats.var_5?.toFixed(4) }}</div>
      </div>
      <div class="stat-card">
        <div class="label">5% CVaR</div>
        <div class="value negative">{{ stats.cvar_5?.toFixed(4) }}</div>
      </div>
    </div>

    <div class="card">
      <h3>PnL Histogram</h3>
      <div class="chart-container" style="height: 380px">
        <Bar :data="chartData" :options="chartOptions" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, onMounted } from 'vue'
import { Bar } from 'vue-chartjs'
import { Chart, BarElement, CategoryScale, LinearScale, Tooltip, Legend } from 'chart.js'
import { simulate } from '../api/client.js'

Chart.register(BarElement, CategoryScale, LinearScale, Tooltip, Legend)

const props = defineProps({ result: Object, params: Object })

const pnlData = ref([])
const stats = computed(() => props.result.pnl_stats || {})

onMounted(async () => {
  try {
    const mp = { alpha: props.params.mu_params.alpha }
    if (props.params.mu_model === 'saturating') mp.beta = props.params.mu_params.beta
    if (props.params.mu_model === 'threshold') mp.thresh = props.params.mu_params.thresh
    if (props.params.mu_model === 'quadratic') mp.gamma = props.params.mu_params.gamma
    const vp = { sigma_r: props.params.vol_params.sigma_r }
    if (props.params.vol_model !== 'constant') vp.delta = props.params.vol_params.delta

    const resp = await simulate({
      sigma_a: props.params.sigma_a,
      mu_model: props.params.mu_model,
      mu_params: mp,
      vol_model: props.params.vol_model,
      vol_params: vp,
      n_rungs: props.params.n_rungs,
      n_sims: props.params.n_sims,
      weights: props.result.weights,
    })
    pnlData.value = resp.data.pnl_all || resp.data.pnl
  } catch (e) {
    console.error(e)
  }
})

const chartData = computed(() => {
  const data = pnlData.value
  if (!data.length) return { labels: [], datasets: [] }

  const nBins = 60
  const min = Math.min(...data)
  const max = Math.max(...data)
  const range = max - min || 1
  const binWidth = range / nBins
  const counts = new Array(nBins).fill(0)
  const binCenters = []

  for (let i = 0; i < nBins; i++) {
    binCenters.push(min + (i + 0.5) * binWidth)
  }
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

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { display: false },
    tooltip: {
      callbacks: {
        title: (items) => `PnL ≈ ${items[0].label} bps`,
        label: (ctx) => `Count: ${ctx.parsed.y}`,
      },
    },
  },
  scales: {
    x: {
      title: { display: true, text: 'PnL (bps)', color: '#8b8fa3' },
      grid: { color: '#2a2e3d' },
      ticks: { color: '#8b8fa3', maxTicksLimit: 12 },
    },
    y: {
      title: { display: true, text: 'Frequency', color: '#8b8fa3' },
      grid: { color: '#2a2e3d' },
      ticks: { color: '#8b8fa3' },
    },
  },
}
</script>

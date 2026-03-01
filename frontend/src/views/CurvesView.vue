<template>
  <div>
    <div class="annotation">
      <strong>Model Functions.</strong> The top chart overlays the expected return μ(τ) and volatility v(τ) with the
      auction tail density f(τ). The shaded region shows where most auction outcomes concentrate. The bottom chart
      shows the survival probability P(τ ≥ b) — the likelihood a bid at threshold b gets filled.
    </div>

    <div v-if="loading" class="loading-overlay"><span class="spinner"></span> Loading curves...</div>

    <template v-if="curves">
      <div class="card">
        <h3>μ(τ), v(τ), and Auction Density f(τ)</h3>
        <div class="chart-container">
          <Line :data="mainChartData" :options="mainChartOptions" />
        </div>
      </div>

      <div class="card">
        <h3>Survival Probability P(τ ≥ b)</h3>
        <div class="chart-container">
          <Line :data="survChartData" :options="survChartOptions" />
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { Line } from 'vue-chartjs'
import { Chart, LineElement, PointElement, CategoryScale, LinearScale, Filler, Tooltip, Legend } from 'chart.js'
import { getCurves } from '../api/client.js'

Chart.register(LineElement, PointElement, CategoryScale, LinearScale, Filler, Tooltip, Legend)

const props = defineProps({ params: Object })
const curves = ref(null)
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    const mp = { alpha: props.params.mu_params.alpha }
    if (props.params.mu_model === 'saturating') mp.beta = props.params.mu_params.beta
    if (props.params.mu_model === 'threshold') mp.thresh = props.params.mu_params.thresh
    if (props.params.mu_model === 'quadratic') mp.gamma = props.params.mu_params.gamma
    const vp = { sigma_r: props.params.vol_params.sigma_r }
    if (props.params.vol_model !== 'constant') vp.delta = props.params.vol_params.delta

    const resp = await getCurves({
      sigma_a: props.params.sigma_a,
      mu_model: props.params.mu_model,
      mu_params: mp,
      vol_model: props.params.vol_model,
      vol_params: vp,
      tau_min: -1,
      tau_max: 4 * props.params.sigma_a,
    })
    curves.value = resp.data
  } finally {
    loading.value = false
  }
}

onMounted(load)

const mainChartData = ref({ labels: [], datasets: [] })
const survChartData = ref({ labels: [], datasets: [] })

watch(curves, (c) => {
  if (!c) return
  const step = Math.max(1, Math.floor(c.tau.length / 100))
  const labels = c.tau.filter((_, i) => i % step === 0).map(t => t.toFixed(1))
  const muData = c.mu.filter((_, i) => i % step === 0)
  const volData = c.vol.filter((_, i) => i % step === 0)
  const pdfData = c.pdf.filter((_, i) => i % step === 0)
  const survData = c.survival.filter((_, i) => i % step === 0)

  mainChartData.value = {
    labels,
    datasets: [
      {
        label: 'μ(τ) Expected Return',
        data: muData,
        borderColor: '#4ade80',
        backgroundColor: 'transparent',
        borderWidth: 2,
        pointRadius: 0,
        yAxisID: 'y',
      },
      {
        label: 'v(τ) Return Volatility',
        data: volData,
        borderColor: '#fbbf24',
        backgroundColor: 'transparent',
        borderWidth: 2,
        borderDash: [5, 3],
        pointRadius: 0,
        yAxisID: 'y',
      },
      {
        label: 'f(τ) Auction Density',
        data: pdfData,
        borderColor: 'rgba(108, 140, 255, 0.5)',
        backgroundColor: 'rgba(108, 140, 255, 0.1)',
        borderWidth: 1,
        pointRadius: 0,
        fill: true,
        yAxisID: 'y1',
      },
    ],
  }

  survChartData.value = {
    labels,
    datasets: [{
      label: 'P(τ ≥ b)',
      data: survData,
      borderColor: '#a78bfa',
      backgroundColor: 'rgba(167, 139, 250, 0.1)',
      borderWidth: 2,
      pointRadius: 0,
      fill: true,
    }],
  }
}, { immediate: true })

const baseScaleOpts = {
  grid: { color: '#2a2e3d' },
  ticks: { color: '#8b8fa3' },
}

const mainChartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  interaction: { mode: 'index', intersect: false },
  plugins: {
    legend: { labels: { color: '#8b8fa3' } },
  },
  scales: {
    x: { ...baseScaleOpts, title: { display: true, text: 'τ (bps)', color: '#8b8fa3' } },
    y: { ...baseScaleOpts, position: 'left', title: { display: true, text: 'bps', color: '#8b8fa3' } },
    y1: { ...baseScaleOpts, position: 'right', title: { display: true, text: 'density', color: '#8b8fa3' }, grid: { drawOnChartArea: false } },
  },
}

const survChartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { labels: { color: '#8b8fa3' } } },
  scales: {
    x: { ...baseScaleOpts, title: { display: true, text: 'τ (bps)', color: '#8b8fa3' } },
    y: { ...baseScaleOpts, min: 0, max: 1, title: { display: true, text: 'Probability', color: '#8b8fa3' } },
  },
}
</script>

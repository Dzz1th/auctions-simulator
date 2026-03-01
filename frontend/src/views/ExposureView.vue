<template>
  <div>
    <div class="annotation">
      <strong>Exposure Profile g(τ).</strong> This step function shows cumulative filled fraction as the auction tail grows.
      At each threshold bᵢ, the exposure jumps by wᵢ. A concentrated ladder (weight in first 1–2 rungs) fills quickly;
      a dispersed ladder fills gradually over a wider range of tail outcomes. The shape of g(τ) determines how the
      strategy's PnL depends on the auction tail realization.
    </div>

    <div class="card">
      <h3>Cumulative Exposure g(τ) = Σ wᵢ · 𝟙{τ ≥ bᵢ}</h3>
      <div class="chart-container">
        <Line :data="chartData" :options="chartOptions" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Line } from 'vue-chartjs'
import { Chart, LineElement, PointElement, CategoryScale, LinearScale, Filler, Tooltip, Legend } from 'chart.js'

Chart.register(LineElement, PointElement, CategoryScale, LinearScale, Filler, Tooltip, Legend)

const props = defineProps({ result: Object })

const chartData = computed(() => {
  const thresholds = props.result.thresholds
  const weights = props.result.weights
  const maxTau = thresholds[thresholds.length - 1] * 1.3

  const points = [{ x: 0, y: 0 }]
  let cumulative = 0
  for (let i = 0; i < thresholds.length; i++) {
    points.push({ x: thresholds[i], y: cumulative })
    cumulative += weights[i]
    points.push({ x: thresholds[i], y: cumulative })
  }
  points.push({ x: maxTau, y: cumulative })

  return {
    datasets: [{
      label: 'g(τ)',
      data: points,
      borderColor: '#6c8cff',
      backgroundColor: 'rgba(108, 140, 255, 0.1)',
      borderWidth: 2.5,
      pointRadius: 0,
      fill: true,
      stepped: false,
    }],
  }
})

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  parsing: false,
  plugins: {
    legend: { display: false },
    tooltip: {
      callbacks: {
        title: (items) => `τ = ${items[0].parsed.x.toFixed(2)} bps`,
        label: (ctx) => `g(τ) = ${(ctx.parsed.y * 100).toFixed(1)}%`,
      },
    },
  },
  scales: {
    x: {
      type: 'linear',
      title: { display: true, text: 'τ (bps)', color: '#8b8fa3' },
      grid: { color: '#2a2e3d' },
      ticks: { color: '#8b8fa3' },
    },
    y: {
      min: 0,
      max: 1.05,
      title: { display: true, text: 'Filled Fraction', color: '#8b8fa3' },
      grid: { color: '#2a2e3d' },
      ticks: { color: '#8b8fa3', callback: (v) => `${(v * 100).toFixed(0)}%` },
    },
  },
}
</script>

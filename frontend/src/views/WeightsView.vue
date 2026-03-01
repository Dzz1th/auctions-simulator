<template>
  <div>
    <div class="annotation">
      <strong>Optimal Weights.</strong> The bar chart shows the fraction of total DV01 risk allocated to each ladder rung.
      Rungs that receive zero weight fail the marginal Sharpe tradeoff — their expected edge is insufficient relative to the
      covariance cost they would add. Active rungs all share the same edge-per-unit-risk ratio (equalized by the KKT conditions).
    </div>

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
    </div>

    <div class="card">
      <h3>Weight Allocation</h3>
      <div class="chart-container">
        <Bar :data="chartData" :options="chartOptions" />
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
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(w, i) in result.weights" :key="i">
            <td>{{ i + 1 }}</td>
            <td>{{ result.thresholds[i].toFixed(2) }}</td>
            <td>{{ (w * 100).toFixed(2) }}</td>
            <td>{{ result.mean_vector[i].toFixed(4) }}</td>
            <td>
              <span class="active-badge" :class="w > 0 ? 'yes' : 'no'">
                {{ w > 0 ? 'Active' : 'Inactive' }}
              </span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Bar } from 'vue-chartjs'
import { Chart, BarElement, CategoryScale, LinearScale, Tooltip, Legend } from 'chart.js'

Chart.register(BarElement, CategoryScale, LinearScale, Tooltip, Legend)

const props = defineProps({ result: Object })

const activeCount = computed(() => props.result.weights.filter(w => w > 0).length)

const rungColors = [
  '#6c8cff', '#4ade80', '#fbbf24', '#f87171',
  '#a78bfa', '#fb923c', '#22d3ee', '#e879f9', '#34d399', '#f472b6',
]

const chartData = computed(() => ({
  labels: props.result.thresholds.map((t, i) => `b${i + 1}=${t.toFixed(1)}`),
  datasets: [{
    label: 'Weight (%)',
    data: props.result.weights.map(w => w * 100),
    backgroundColor: props.result.weights.map((_, i) => rungColors[i % rungColors.length]),
    borderRadius: 4,
    maxBarThickness: 60,
  }],
}))

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { display: false },
    tooltip: {
      callbacks: {
        label: (ctx) => `${ctx.parsed.y.toFixed(2)}%`,
      },
    },
  },
  scales: {
    y: {
      beginAtZero: true,
      title: { display: true, text: 'Weight (%)', color: '#8b8fa3' },
      grid: { color: '#2a2e3d' },
      ticks: { color: '#8b8fa3' },
    },
    x: {
      grid: { display: false },
      ticks: { color: '#8b8fa3' },
    },
  },
}
</script>

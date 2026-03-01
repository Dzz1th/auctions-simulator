<template>
  <div>
    <div class="annotation">
      <strong>Covariance Structure.</strong> The matrix shows Cov(Xᵢ, Xⱼ) — the covariance between rung payoffs.
      Because fill events are nested (τ ≥ bⱼ implies τ ≥ bᵢ when j &gt; i), the matrix has a characteristic "staircase"
      pattern: adjacent low-threshold rungs are highly correlated, while distant rungs share less common fill mass.
      This structure is why the optimizer typically concentrates weight in the first few rungs — they provide the most
      diversification benefit per unit of expected edge.
    </div>

    <div class="card">
      <h3>Expected Payoff Vector E[Xᵢ]</h3>
      <div style="display: flex; gap: 8px; flex-wrap: wrap">
        <div v-for="(m, i) in result.mean_vector" :key="i" class="stat-card" style="min-width: 100px; flex: 1">
          <div class="label">b{{ i + 1 }} = {{ result.thresholds[i].toFixed(1) }}</div>
          <div class="value accent" style="font-size: 16px">{{ m.toFixed(4) }}</div>
        </div>
      </div>
    </div>

    <div class="card">
      <h3>Covariance Matrix Σ</h3>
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
              <td style="font-weight: 600; color: #8b8fa3">b{{ i + 1 }}</td>
              <td v-for="(val, j) in row" :key="j"
                  :style="{ background: covColor(val), textAlign: 'center' }">
                {{ val.toFixed(4) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h3>Correlation Matrix</h3>
      <div style="overflow-x: auto">
        <table class="rung-table" style="font-size: 12px">
          <thead>
            <tr>
              <th></th>
              <th v-for="(_, j) in corrMatrix" :key="j">b{{ j + 1 }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(row, i) in corrMatrix" :key="i">
              <td style="font-weight: 600; color: #8b8fa3">b{{ i + 1 }}</td>
              <td v-for="(val, j) in row" :key="j"
                  :style="{ background: corrColor(val), textAlign: 'center' }">
                {{ val.toFixed(3) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ result: Object })

const corrMatrix = computed(() => {
  const cov = props.result.cov_matrix
  const K = cov.length
  const stds = cov.map((row, i) => Math.sqrt(Math.max(row[i], 1e-15)))
  return cov.map((row, i) => row.map((val, j) => {
    const d = stds[i] * stds[j]
    return d > 1e-15 ? val / d : 0
  }))
})

function covColor(val) {
  const maxVal = Math.max(...props.result.cov_matrix.flat().map(Math.abs))
  const intensity = Math.min(Math.abs(val) / (maxVal || 1), 1)
  return `rgba(108, 140, 255, ${intensity * 0.4})`
}

function corrColor(val) {
  const intensity = Math.abs(val)
  return `rgba(108, 140, 255, ${intensity * 0.4})`
}
</script>

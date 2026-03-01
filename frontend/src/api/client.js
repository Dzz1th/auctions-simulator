import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.DEV ? 'http://localhost:8000/api' : '/api',
  timeout: 120000,
})

export function optimize(params) {
  return api.post('/optimize', params)
}

export function sensitivity(params) {
  return api.post('/sensitivity', params)
}

export function simulate(params) {
  return api.post('/simulate', params)
}

export function getCurves(params) {
  return api.post('/curves', params)
}

export function getKKT(params) {
  return api.post('/kkt', params)
}

export function optimizeCustom(params) {
  return api.post('/optimize_custom', params)
}

// API client for the ClawHunt 1724 MVP slice backend.
// Contract: base URL from VITE_API_BASE_URL (default http://localhost:8000),
// every request sends `Authorization: Bearer <VITE_STAFF_TOKEN>`.
// Error body: {"code": "...", "message": "..."} — surfaced to the UI, never thrown raw.

const BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '')
const TOKEN = import.meta.env.VITE_STAFF_TOKEN || 'demo-staff-token'

export const API_BASE_URL = BASE_URL

function buildQuery(params) {
  const q = new URLSearchParams()
  for (const [k, v] of Object.entries(params || {})) {
    if (v !== undefined && v !== null && v !== '') q.set(k, v)
  }
  const s = q.toString()
  return s ? `?${s}` : ''
}

async function request(path, { method = 'GET', params, body } = {}) {
  const url = `${BASE_URL}${path}${buildQuery(params)}`
  let res
  try {
    res = await fetch(url, {
      method,
      headers: {
        Authorization: `Bearer ${TOKEN}`,
        ...(body ? { 'Content-Type': 'application/json' } : {}),
      },
      ...(body ? { body: JSON.stringify(body) } : {}),
    })
  } catch (e) {
    throw new Error(`请求失败：无法连接后端 ${BASE_URL}（${e.message}）`)
  }
  let data = null
  try {
    data = await res.json()
  } catch {
    data = null
  }
  if (!res.ok) {
    const msg = (data && data.message) || `请求失败（HTTP ${res.status}）`
    const err = new Error(msg)
    err.code = data && data.code
    err.status = res.status
    throw err
  }
  return data
}

export const api = {
  patterns: (filters) => request('/api/v1/patterns', { params: filters }),
  createPattern: (body) => request('/api/v1/patterns', { method: 'POST', body }),
  rules: (filters) => request('/api/v1/rules', { params: filters }),
  assess: (body) => request('/api/v1/assess', { method: 'POST', body }),
  assessCases: () => request('/api/v1/assess/cases'),
  assessEval: () => request('/api/v1/assess/eval', { method: 'POST' }),
}
